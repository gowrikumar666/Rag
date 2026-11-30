from types import SimpleNamespace

from app.config import Settings
from app.services.rag_service import RagService


class FakeOllama:
    def __init__(self):
        self.chat_call = None

    def chat(self, **kwargs):
        self.chat_call = kwargs
        return SimpleNamespace(message=SimpleNamespace(content="Found in the policy."))


class FakeIndex:
    class Documents:
        def __init__(self):
            self.search_calls = []

        def search(self, **kwargs):
            self.search_calls.append(kwargs)
            match = SimpleNamespace(
                id="chunk-1",
                score=0.9,
                document_id="doc-1",
                filename="policy.pdf",
                page=2,
                chunk_text="The policy requires approval.",
            )
            return SimpleNamespace(matches=[match])

        def upsert(self, **kwargs):
            self.upsert_call = kwargs

        def delete(self, **kwargs):
            self.delete_call = kwargs

    def __init__(self):
        self.documents = self.Documents()


def test_ingest_uses_document_schema_fields(monkeypatch) -> None:
    class FakeRegistry:
        def add(self, document):
            self.document = document

    service = RagService(Settings(pinecone_api_key="test"), registry=FakeRegistry())
    ollama = FakeOllama()
    index = FakeIndex()
    monkeypatch.setattr(service, "_clients", lambda: (ollama, index))

    result = service.ingest("doc-1", "policy.pdf", [SimpleNamespace(page=2, text="The policy requires approval.")], 3)

    assert result["id"] == "doc-1"
    assert index.documents.upsert_call["documents"] == [{
        "_id": "doc-1-0",
        "chunk_text": "The policy requires approval.",
        "title": "policy.pdf",
        "document_id": "doc-1",
        "filename": "policy.pdf",
        "page": 2,
    }]
    assert index.documents.upsert_call["namespace"] == "company-workspace"


def test_answer_uses_configured_gemma_model_and_returns_sources(monkeypatch) -> None:
    service = RagService(Settings(pinecone_api_key="test"), registry=None)
    ollama = FakeOllama()
    index = FakeIndex()
    monkeypatch.setattr(service, "_clients", lambda: (ollama, index))

    answer, sources = service.answer("What does the policy require?")

    assert answer == "Found in the policy."
    assert sources[0].filename == "policy.pdf"
    assert sources[0].page == 2
    assert ollama.chat_call["model"] == "gemma4:31b-cloud"
    assert ollama.chat_call["options"] == {"temperature": 0.1}
    assert [call["score_by"][0]["type"] for call in index.documents.search_calls] == ["embed", "text"]
    assert all(call["top_k"] == 24 for call in index.documents.search_calls)