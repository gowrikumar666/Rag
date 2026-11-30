# Fieldnote: Company Knowledge

A local full-stack RAG chatbot for company PDFs. The FastAPI backend extracts page text with PyPDF, writes chunks to Pinecone's document API, and combines integrated semantic search with full-text keyword search before generating an answer with Ollama Cloud `gemma4:31b-cloud`. The React/Vite frontend supports PDF uploads, document management, chat history, and expandable filename/page citations.

## Requirements

- Python 3.10 or newer
- Node.js 20.19+ or 22.12+
- Ollama installed and signed in for Ollama Cloud model access
- A Pinecone project and API key

## Configure Pinecone and API keys

1. Install Ollama and sign in to Ollama Cloud with `ollama signin`. Gemma Cloud inference sends prompts to Ollama's cloud service; it is not run locally.
2. In Pinecone, use the existing `ragone1` document index. Its schema must contain the `chunk_text` string field with integrated embedding enabled at **1024 dimensions** and cosine similarity, plus a `title` string field. The application writes and searches this schema through Pinecone's Documents API.
3. If creating a replacement index, create a **document index**, not a legacy vector index, and configure those same `chunk_text` and `title` fields. The default index embedding model is Pinecone's `llama-text-embed-v2`.
4. Copy `.env.example` to `backend/.env` and replace `PINECONE_API_KEY`. Keep this file private; it is ignored by Git. Never put the Pinecone key in a `VITE_` variable.

PowerShell, from the project root:

```powershell
Copy-Item .env.example backend/.env
notepad backend/.env
```

The defaults are `gemma4:31b-cloud` for generation, `ragone1` for the Pinecone index, and 8 final context chunks per question. Pinecone retrieves candidates by both semantic embedding and BM25 text matching, then merges rankings with reciprocal-rank fusion. Set `OLLAMA_HOST`, `OLLAMA_CHAT_MODEL`, `EMBEDDING_DIMENSION`, `PINECONE_INDEX_NAME`, `RETRIEVAL_TOP_K`, or `MINIMUM_SIMILARITY` in `backend/.env` to override defaults. The default namespace is `company-workspace`; keep it stable between runs. The SQLite registry is created automatically at `backend/data/documents.sqlite3`.

If your index is not 1024-dimensional, create a new 1024-dimensional cosine index and re-upload all PDFs. Embeddings from different models or dimensions cannot be mixed.

## Install and run

Open two terminals in the project root.

Terminal 1, backend:

```powershell
ollama signin
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

On macOS/Linux, activate with `source .venv/bin/activate` after creating the environment with `python3 -m venv .venv`.

Terminal 2, frontend:

```powershell
cd frontend
npm install
npm run dev
```

Open the Vite URL printed in the frontend terminal (normally `http://localhost:5173`). During development, Vite proxies same-origin `/api` requests to FastAPI on `http://127.0.0.1:8000`; this also works when the frontend is exposed through a Dev Tunnel. For production, route `/api` through your HTTPS reverse proxy to FastAPI, or set `VITE_API_BASE_URL` to a separately exposed HTTPS backend and allow the frontend origin in `FRONTEND_ORIGIN`.

## Try the RAG workflow

1. Confirm the API at `http://localhost:8000/api/health` returns `{"status":"ok"}`.
2. Upload a selectable-text PDF using **Add a document** or drag and drop it into the page. Files must be PDF and at most 20 MB. Scanned, image-only PDFs need OCR before upload.
3. Ask a question answered by the document. The reply includes expandable excerpts with the filename and one-based page number.
4. Ask something unrelated to the PDFs; the assistant should say it could not find the information rather than answer from outside knowledge.
5. Remove a PDF from the document list to delete its vectors and registry entry.

The chat transcript is stored in this browser's local storage; uploaded PDF contents are stored as text metadata in Pinecone. This starter does not store the original PDF binary.

## API

- `GET /api/health` checks that FastAPI is running.
- `POST /api/documents` accepts multipart form field `file` with a PDF.
- `GET /api/documents` lists registered documents.
- `DELETE /api/documents/{document_id}` removes the document's Pinecone vectors and registry record.
- `POST /api/chat` accepts `{"question":"..."}` and returns `answer` and `sources`.
- Interactive API docs are available at `http://localhost:8000/docs`.

## Tests and production build

Backend tests (run in the backend virtual environment):

```powershell
cd backend
python -m pytest -q
```

Frontend production build:

```powershell
cd frontend
npm run build
```

The tests cover chunk overlap and page attribution, PDF validation, registry persistence, API health/input validation, and mocked Pinecone hybrid retrieval plus Gemma chat. Live Ollama Cloud and Pinecone requests require a signed-in Ollama installation and configured Pinecone credentials; they are not mocked as end-to-end tests.

## Deployment and tenant isolation

This is a **single-workspace starter**, not a multi-user service. It has no login or authorization: anyone who can reach the API can list, query, upload, or delete this workspace's documents. Do not expose it publicly or use it for confidential data without adding authentication, authorization on every route, per-tenant Pinecone namespaces/metadata filters, and a tenant-aware registry. Keep provider credentials exclusively on the backend and configure production CORS to exact trusted origins. Use a reverse proxy and HTTPS in deployment.

## Troubleshooting

- **Ollama unavailable:** confirm the Ollama app/service is running at `OLLAMA_HOST` (default `http://localhost:11434`). Test with `ollama list` and `ollama run gemma4:31b-cloud`.
- **Gemma Cloud access or model error:** sign in with `ollama signin`, confirm your Ollama Cloud access, and verify the configured model name with `ollama run gemma4:31b-cloud`. Cloud inference requires internet access and sends prompts to Ollama.
- **Pinecone document schema error:** `ragone1` must be a document index with the embedded `chunk_text` field and `title` field; a vector-only index rejects document API writes.
- **Missing Pinecone index:** verify `PINECONE_API_KEY`, `PINECONE_INDEX_NAME`, and that the index is ready in the correct project/region. Restart the backend after changing settings.
- **Embedding dimension mismatch:** the `chunk_text` field in Pinecone must use a 1024-dimensional embedding configuration with cosine similarity. Re-upload documents after changing the index's embedding configuration.
- **CORS error:** make `FRONTEND_ORIGIN` exactly match the browser origin (including port), separate multiple origins with commas, and restart FastAPI.
- **No useful retrieval:** confirm the document appears in the list with chunks and contains selectable text. Ask a self-contained question using the person's name or exact resume terms. Retrieval combines BM25 keyword matches with semantic matches; `MINIMUM_SIMILARITY` (default `0.25`) filters only semantic results. Lower it cautiously if semantic matches are being missed. The final 8 chunks are sent to Gemma; increase `RETRIEVAL_TOP_K` if answers need more surrounding context.
- **Upload rejected:** only valid, non-encrypted PDFs up to 20 MB are supported. Scanned documents need OCR before upload.
- **Port already in use:** run `uvicorn app.main:app --reload --port 8001` and set `VITE_API_BASE_URL=http://localhost:8001`; keep CORS aligned.