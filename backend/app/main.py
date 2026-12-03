import logging

from fastapi import FastAPI, File, HTTPException, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.schemas import ChatRequest, ChatResponse, DocumentListResponse, DocumentResponse, HealthResponse, UploadResponse
from app.services.pdf_service import extract_pdf
from app.services.rag_service import RagService, new_document_id
from app.services.registry import DocumentRegistry

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger(__name__)
settings = get_settings()
registry = DocumentRegistry(settings.database_path)
rag_service = RagService(settings, registry)

app = FastAPI(title="Company RAG Chatbot API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.frontend_origin.split(",") if origin.strip()],
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type"],
)


@app.get("/api/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok")


@app.post("/api/documents", response_model=UploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(file: UploadFile = File(...)) -> UploadResponse:
    pages, page_count, _ = await extract_pdf(file, settings.max_upload_bytes)
    document = rag_service.ingest(new_document_id(), file.filename or "document.pdf", pages, page_count)
    return UploadResponse(**document, message="PDF indexed successfully.")


@app.get("/api/documents", response_model=DocumentListResponse)
def list_documents() -> DocumentListResponse:
    return DocumentListResponse(documents=[DocumentResponse(**document) for document in registry.list()])


@app.delete("/api/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(document_id: str) -> None:
    if not rag_service.delete(document_id):
        raise HTTPException(status_code=404, detail="Document not found.")


@app.post("/api/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=422, detail="Question cannot be blank.")
    answer, sources = rag_service.answer(question, document_ids=request.document_ids)
    return ChatResponse(answer=answer, sources=sources)