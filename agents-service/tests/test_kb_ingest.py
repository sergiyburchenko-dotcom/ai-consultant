"""Test text chunker."""
from shared.kb_ingest import TextChunker, MarkdownLoader


def test_chunker_short_text():
    chunker = TextChunker(chunk_size=100, overlap=10)
    chunks = chunker.chunk_text("Short text.")
    assert len(chunks) == 1
    assert chunks[0] == "Short text."


def test_chunker_long_text():
    chunker = TextChunker(chunk_size=50, overlap=5)
    text = "A. " * 30  # 90 chars total
    chunks = chunker.chunk_text(text)
    assert len(chunks) > 1
    for c in chunks:
        assert len(c) <= 60  # may slightly exceed due to sentence boundary


def test_chunker_empty():
    chunker = TextChunker()
    assert chunker.chunk_text("") == []
    assert chunker.chunk_text("   \n  ") == []


def test_chunker_breaks_on_sentence():
    chunker = TextChunker(chunk_size=100, overlap=10)
    text = "First sentence. Second sentence. Third sentence. Fourth sentence here is longer."
    chunks = chunker.chunk_text(text)
    assert len(chunks) >= 1
    # At least one chunk should end with a period
    assert any(c.endswith(".") for c in chunks)


def test_markdown_loader(tmp_path):
    test_file = tmp_path / "test.md"
    test_file.write_text("# Title\n\nThis is content. **Bold** text.", encoding="utf-8")

    docs = MarkdownLoader.load(test_file)
    assert len(docs) == 1
    assert "Title" in docs[0].text
    assert "Bold text" in docs[0].text  # markdown stripped
    assert docs[0].metadata["type"] == "markdown"
