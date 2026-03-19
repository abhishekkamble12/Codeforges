"""Tests for the document parser agent (text extraction and chunking)."""

import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agents.parser_agent import _extract_pdf_text, _extract_docx_text, _chunk_text


class TestChunking:
    """Tests for the text chunking utility."""

    def test_chunk_short_text(self):
        """Short text produces a single chunk."""
        text = "This is a short resume."
        chunks = _chunk_text(text)
        assert len(chunks) == 1
        assert chunks[0] == text

    def test_chunk_long_text(self):
        """Long text is split into overlapping chunks."""
        text = "a" * 5000
        chunks = _chunk_text(text)
        assert len(chunks) > 1

    def test_chunk_overlap(self):
        """Chunks share overlapping content."""
        text = "word " * 1000
        chunks = _chunk_text(text)
        if len(chunks) >= 2:
            tail_of_first = chunks[0][-100:]
            assert tail_of_first in chunks[1]

    def test_chunk_empty_text(self):
        """Empty text returns empty list."""
        chunks = _chunk_text("")
        assert chunks == []

    def test_chunk_whitespace_only(self):
        """Whitespace-only text returns empty list."""
        chunks = _chunk_text("   \n\n\t  ")
        assert chunks == []


class TestTextExtraction:
    """Tests for raw text extraction from documents."""

    def test_extract_txt_content(self):
        """Verify plain text extraction works."""
        content = b"Hello, this is a test resume.\nWith multiple lines."
        from agents.parser_agent import _extract_text
        text = _extract_text(content, "test.txt")
        assert "Hello" in text
        assert "multiple lines" in text

    def test_unsupported_format_raises(self):
        """Unsupported file types raise DocumentParsingError."""
        from core.exceptions import DocumentParsingError
        from agents.parser_agent import _extract_text
        with pytest.raises(DocumentParsingError, match="Unsupported"):
            _extract_text(b"content", "file.xyz")
