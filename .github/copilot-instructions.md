# Workspace Notes

- Keep the Pinecone credential in `backend/.env`; never expose it to Vite. Ollama cloud access is managed by the local Ollama sign-in.
- Use the configured Pinecone document index directly; its `chunk_text` field provides integrated embeddings and semantic search.
- Preserve document IDs, original filenames, and one-based page numbers in vector metadata and source citations.
- Keep the initial workspace single-tenant. Add authentication and tenant-scoped namespaces before multi-user deployment.
- Run backend tests from `backend/` with `python -m pytest -q`; build the frontend from `frontend/` with `npm run build`.