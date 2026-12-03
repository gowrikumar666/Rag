import logging
import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import HTTPException, status
from groq import Groq
from pinecone import Pinecone
from pinecone.exceptions import NotFoundException

from app.config import Settings
from app.schemas import SourceCitation
from app.services.chunking import PageText, split_pages
from app.services.registry import DocumentRegistry

logger = logging.getLogger(__name__)
class RagService:
    def __init__(self, settings: Settings, registry: DocumentRegistry):
        self.settings = settings
        self.registry = registry
        self._groq: Groq | None = None
        self._pinecone: Pinecone | None = None
        self._index: Any = None

    def _chat_client(self) -> Groq:
        if not self.settings.groq_api_key:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Configure GROQ_API_KEY in backend/.env to enable chat.")
        if self._groq is None:
            self._groq = Groq(api_key=self.settings.groq_api_key)
        return self._groq

    def _index_client(self) -> Any:
        if not self.settings.pinecone_api_key:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Configure PINECONE_API_KEY in backend/.env.")
        if self._index is None:
            self._pinecone = Pinecone(api_key=self.settings.pinecone_api_key)
            try:
                description = self._pinecone.describe_index(self.settings.pinecone_index_name)
                index_dimension = getattr(description, "dimension", None)
                if index_dimension != self.settings.embedding_dimension:
                    raise HTTPException(status_code=503, detail=f"Pinecone index dimension is {index_dimension}; the configured embedding dimension is {self.settings.embedding_dimension}. Create a matching index and re-upload documents.")
                self._index = self._pinecone.Index(self.settings.pinecone_index_name)
            except HTTPException:
                raise
            except NotFoundException as exc:
                logger.warning("Configured Pinecone index was not found: %s", self.settings.pinecone_index_name)
                raise HTTPException(status_code=503, detail=f"Pinecone index '{self.settings.pinecone_index_name}' does not exist. Create it with dimension {self.settings.embedding_dimension} and cosine similarity, then retry the upload.") from exc
            except Exception as exc:
                logger.exception("Could not connect to Pinecone index")
                raise HTTPException(status_code=503, detail=f"Pinecone index '{self.settings.pinecone_index_name}' is unavailable. Verify its name, key, and {self.settings.embedding_dimension} dimensions.") from exc
        return self._index

    def ingest(self, document_id: str, filename: str, pages: list[PageText], page_count: int) -> dict[str, str | int]:
        chunks = split_pages(pages, self.settings.chunk_size, self.settings.chunk_overlap)
        if not chunks:
            raise HTTPException(status_code=422, detail="No text chunks could be created from this PDF.")

        index = self._index_client()
        try:
            for start in range(0, len(chunks), 96):
                batch = chunks[start : start + 96]
                documents = [
                    {
                        "_id": f"{document_id}-{start + offset}",
                        "chunk_text": chunk.text,
                        "title": filename,
                        "document_id": document_id,
                        "filename": filename,
                        "page": chunk.page,
                    }
                    for offset, chunk in enumerate(batch)
                ]
                index.documents.upsert(namespace=self.settings.pinecone_namespace, documents=documents)
        except Exception as exc:
            logger.exception("Pinecone document upsert failed")
            raise HTTPException(status_code=502, detail="Could not store document chunks in Pinecone. Verify the index schema has chunk_text and title fields and its embedding service is available.") from exc

        document = {
            "id": document_id,
            "filename": filename,
            "page_count": page_count,
            "chunk_count": len(chunks),
            "uploaded_at": datetime.now(timezone.utc).isoformat(),
        }
        try:
            self.registry.add(document)
        except Exception as exc:
            logger.exception("Could not record document after vector upsert; cleaning up its vectors")
            try:
                index.documents.delete(filter={"document_id": {"$eq": document_id}}, namespace=self.settings.pinecone_namespace)
            except Exception:
                logger.exception("Could not clean up vectors for failed document registration")
            raise HTTPException(status_code=500, detail="The document was indexed but could not be registered. Please retry.") from exc
        return document

    def answer(self, question: str, document_ids: list[str] | None = None) -> tuple[str, list[SourceCitation]]:
        client = self._chat_client()
        index = self._index_client()
        candidate_top_k = min(self.settings.retrieval_top_k * 3, 60)
        search_fields = ["chunk_text", "title", "document_id", "filename", "page"]
        document_filter = {"document_id": {"$in": document_ids}} if document_ids is not None else None
        try:
            semantic_result = index.documents.search(
                top_k=candidate_top_k,
                namespace=self.settings.pinecone_namespace,
                score_by=[{"type": "embed", "field": "chunk_text", "query": question}],
                include_fields=search_fields,
                filter=document_filter,
            )
            keyword_result = index.documents.search(
                top_k=candidate_top_k,
                namespace=self.settings.pinecone_namespace,
                score_by=[{"type": "text", "field": "chunk_text", "query": question}],
                include_fields=search_fields,
                filter=document_filter,
            )
        except Exception as exc:
            logger.exception("Pinecone hybrid document search failed")
            raise HTTPException(status_code=502, detail="Document search failed. Verify the Pinecone document schema and embedding configuration.") from exc

        ranked: dict[str, dict[str, Any]] = {}
        for result, is_semantic in ((semantic_result, True), (keyword_result, False)):
            for rank, match in enumerate(result.matches, start=1):
                if is_semantic and (match.score is None or match.score < self.settings.minimum_similarity):
                    continue
                document_id = str(getattr(match, "document_id", ""))
                page = int(getattr(match, "page", 1))
                text = str(getattr(match, "chunk_text", ""))
                match_id = getattr(match, "id", None) or getattr(match, "_id", None)
                key = str(match_id or f"{document_id}:{page}:{text}")
                entry = ranked.setdefault(key, {"match": match, "rrf_score": 0.0})
                entry["rrf_score"] += 1 / (60 + rank)

        matches = sorted(ranked.values(), key=lambda item: item["rrf_score"], reverse=True)[: self.settings.retrieval_top_k]
        if not matches:
            return "I couldn't find that information in the uploaded documents.", []

        citations: list[SourceCitation] = []
        context_parts: list[str] = []
        for item in matches:
            match = item["match"]
            filename = str(getattr(match, "filename", "Unknown document"))
            page = int(getattr(match, "page", 1))
            text = str(getattr(match, "chunk_text", ""))
            document_id = str(getattr(match, "document_id", ""))
            score = min(1.0, float(item["rrf_score"]) * 30.5)
            citations.append(SourceCitation(document_id=document_id, filename=filename, page=page, excerpt=text[:320], score=score))
            context_parts.append(f"[Source: {filename}, page {page}]\n{text}")

        try:
            response = client.chat.completions.create(
                model=self.settings.groq_chat_model,
                messages=[
                    {"role": "system", "content": "Answer the user's question using only the supplied document excerpts. If the excerpts do not contain enough evidence, say exactly that you could not find the answer in the uploaded documents. Do not use outside knowledge or invent details. Refer to supporting sources by filename and page."},
                    {"role": "user", "content": "Document excerpts:\n\n" + "\n\n".join(context_parts) + f"\n\nQuestion: {question}"},
                ],
                temperature=0.1,
            )
        except Exception as exc:
            logger.exception("Groq answer generation failed")
            raise HTTPException(status_code=502, detail=f"Groq could not generate an answer. Check GROQ_API_KEY and the '{self.settings.groq_chat_model}' model name.") from exc
        answer = response.choices[0].message.content or "I couldn't find that information in the uploaded documents."
        return answer, citations

    def delete(self, document_id: str) -> bool:
        document = self.registry.get(document_id)
        if document is None:
            return False
        index = self._index_client()
        try:
            index.documents.delete(filter={"document_id": {"$eq": document_id}}, namespace=self.settings.pinecone_namespace)
        except Exception as exc:
            logger.exception("Pinecone document deletion failed")
            raise HTTPException(status_code=502, detail="Could not remove document vectors from Pinecone.") from exc
        return self.registry.delete(document_id)


def new_document_id() -> str:
    return str(uuid.uuid4())