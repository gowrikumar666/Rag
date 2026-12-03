from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str


class SourceCitation(BaseModel):
    document_id: str
    filename: str
    page: int = Field(ge=1)
    excerpt: str
    score: float = Field(ge=0.0, le=1.0)


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    document_ids: list[str] | None = Field(default=None, min_length=1, max_length=100)


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceCitation]


class DocumentResponse(BaseModel):
    id: str
    filename: str
    page_count: int
    chunk_count: int
    uploaded_at: str


class DocumentListResponse(BaseModel):
    documents: list[DocumentResponse]


class UploadResponse(DocumentResponse):
    message: str