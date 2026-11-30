from app.services.registry import DocumentRegistry


def test_registry_add_list_and_delete(tmp_path) -> None:
    registry = DocumentRegistry(tmp_path / "documents.sqlite3")
    document = {"id": "doc-1", "filename": "policy.pdf", "page_count": 4, "chunk_count": 8, "uploaded_at": "2026-01-01T00:00:00+00:00"}

    registry.add(document)
    assert registry.list() == [document]
    assert registry.delete("doc-1") is True
    assert registry.list() == []
    assert registry.delete("missing") is False