"""Unit tests for file_parser module."""

import pytest
from pathlib import Path
import sys
from io import BytesIO

# Add parent directory to path
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

from file_parser import get_file_parser


class TestFileParser:
    """Unit tests for file_parser module."""

    def test_get_parser_txt(self):
        """Test that .txt parser is available."""
        parser = get_file_parser('.txt')
        assert parser is not None
        assert callable(parser)

    def test_get_parser_pdf(self):
        """Test that .pdf parser is available."""
        parser = get_file_parser('.pdf')
        assert parser is not None
        assert callable(parser)

    def test_get_parser_docx(self):
        """Test that .docx parser is available."""
        parser = get_file_parser('.docx')
        assert parser is not None
        assert callable(parser)

    def test_get_parser_unsupported(self):
        """Test that unsupported file type returns None."""
        parser = get_file_parser('.xyz')
        assert parser is None

    def test_txt_parser_basic(self):
        """Test that txt parser can read basic text."""
        parser = get_file_parser('.txt')
        
        content = b"Line 1\nLine 2\nLine 3"
        file_obj = BytesIO(content)
        
        chunks = list(parser(file_obj))
        assert len(chunks) > 0
        assert any("Line" in chunk for chunk in chunks)

    def test_txt_parser_empty_file(self):
        """Test that txt parser handles empty file."""
        parser = get_file_parser('.txt')
        
        content = b""
        file_obj = BytesIO(content)
        
        chunks = list(parser(file_obj))
        # Empty file should return empty list or list with empty string
        assert isinstance(chunks, list)

    def test_parser_case_insensitive(self):
        """Test that parser lookup is case-insensitive."""
        parser_lower = get_file_parser('.txt')
        parser_upper = get_file_parser('.TXT')
        
        # Both should return a parser (or both None)
        assert (parser_lower is not None) == (parser_upper is not None)
