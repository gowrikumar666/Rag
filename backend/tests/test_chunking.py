import pytest

from app.services.chunking import PageText, split_pages


def test_chunks_overlap_and_keep_source_page() -> None:
    chunks = split_pages([PageText(page=4, text="abcdefghij")], chunk_size=6, overlap=2)

    assert [chunk.text for chunk in chunks] == ["abcdef", "efghij"]
    assert [chunk.page for chunk in chunks] == [4, 4]


def test_pages_do_not_merge_and_empty_pages_are_skipped() -> None:
    chunks = split_pages([PageText(page=1, text="first"), PageText(page=2, text=" "), PageText(page=3, text="third")], 20, 2)

    assert [(chunk.page, chunk.text) for chunk in chunks] == [(1, "first"), (3, "third")]


def test_overlap_must_be_smaller_than_chunk_size() -> None:
    with pytest.raises(ValueError):
        split_pages([PageText(page=1, text="content")], 5, 5)