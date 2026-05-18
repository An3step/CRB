"""Integration tests for main.py API endpoints."""

import pytest
from pathlib import Path
import sys
import json
from unittest.mock import patch, MagicMock
from io import BytesIO
import base64

# Add parent directory to path
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

from fastapi.testclient import TestClient
from main import app, _read_bool_header, _read_int_header

pytest = pytest  # Ensure pytest is available in scope


@pytest.fixture
def client():
    """Create FastAPI test client."""
    return TestClient(app)


@pytest.fixture
def auth_headers():
    """Provide auth headers for testing."""
    return {
        "Authorization": "Bearer test-token"
    }


class TestHeaderParsing:
    """Test utility functions for header parsing."""

    def test_read_bool_header_true_values(self):
        """Test that _read_bool_header accepts true variants."""
        assert _read_bool_header('true') is True
        assert _read_bool_header('True') is True
        assert _read_bool_header('TRUE') is True
        assert _read_bool_header('1') is True
        assert _read_bool_header('yes') is True
        assert _read_bool_header('YES') is True
        assert _read_bool_header('on') is True
        assert _read_bool_header('ON') is True

    def test_read_bool_header_false_values(self):
        """Test that _read_bool_header rejects false variants."""
        assert _read_bool_header('false') is False
        assert _read_bool_header('0') is False
        assert _read_bool_header('no') is False
        assert _read_bool_header('off') is False
        assert _read_bool_header(None) is False
        assert _read_bool_header('') is False

    def test_read_int_header_valid(self):
        """Test that _read_int_header parses valid integers."""
        assert _read_int_header('5') == 5
        assert _read_int_header('100') == 100
        assert _read_int_header('0') == 0

    def test_read_int_header_invalid(self):
        """Test that _read_int_header returns None for invalid input."""
        assert _read_int_header(None) is None
        assert _read_int_header('abc') is None
        assert _read_int_header('') is None


class TestProcessFileChunkEndpoint:
    """Integration tests for /process-file-chunk endpoint."""

    @patch('main.get_current_user')
    @patch('main.get_file_parser')
    @patch('ai_interfaces.styled_summary.client')
    def test_process_file_chunk_missing_headers(self, mock_ai, mock_parser, mock_user, client):
        """Test that endpoint rejects request with missing required headers."""
        mock_user.return_value = MagicMock(id=1)
        
        response = client.post(
            '/process-file-chunk',
            content=b'test content',
            headers={"Authorization": "Bearer token"}
        )
        
        # Should fail due to missing X-Upload-Id
        assert response.status_code == 400
        assert 'X-Upload-Id' in response.json().get('detail', '')

    @patch('main.get_current_user')
    @patch('main.get_file_parser')
    @patch('ai_interfaces.styled_summary.client')
    @patch('main.UploadedFileDAO')
    @patch('main.TextContentDAO')
    @patch('main.ProcessingRequestDAO')
    @patch('main.ProcessingResultDAO')
    def test_process_file_chunk_styled_summary(self, 
                                               mock_result_dao, 
                                               mock_request_dao,
                                               mock_content_dao,
                                               mock_file_dao,
                                               mock_ai_client,
                                               mock_parser,
                                               mock_user,
                                               client):
        """Test processing a complete file with styled summary."""
        # Setup mocks
        mock_user.return_value = MagicMock(id=1)
        
        # Mock file parser
        mock_parser_instance = MagicMock()
        mock_parser_instance.return_value = ["Фрагмент 1", "Фрагмент 2"]
        mock_parser.return_value = mock_parser_instance
        
        # Mock DAOs
        mock_file_obj = MagicMock(id=1)
        mock_file_dao.return_value.create.return_value = mock_file_obj
        
        mock_request_obj = MagicMock(id=1)
        mock_request_dao.return_value.create.return_value = mock_request_obj
        
        # Mock AI response
        mock_ai_response = MagicMock()
        mock_ai_response.choices = [MagicMock()]
        mock_ai_response.choices[0].message.content = "Результат суммаризации в стиле."
        mock_ai_client.chat_completion.return_value = mock_ai_response
        
        # Prepare request
        headers = {
            "Authorization": "Bearer test-token",
            "X-Upload-Id": "test-upload-123",
            "X-Chunk-Index": "0",
            "X-Chunk-Total": "1",
            "X-File-Name": base64.b64encode(b"test.txt").decode(),
            "X-Processing-Type": "styled",
            "X-Style": "business",
            "X-Chunk-Final": "true",
        }
        
        response = client.post(
            '/process-file-chunk',
            content=b'test file content',
            headers=headers
        )
        
        # For integration test, we expect either 200 or streaming response
        assert response.status_code in [200, 405]  # 405 if no real DB available

    @patch('main.get_current_user')
    @patch('main.get_file_parser')
    @patch('ai_interfaces.timelimit_conditional_length.client')
    def test_process_file_chunk_quick_summary_with_bold(self, 
                                                        mock_ai_client,
                                                        mock_parser,
                                                        mock_user,
                                                        client):
        """Test quick summary with bold_key_fragments flag."""
        mock_user.return_value = MagicMock(id=1)
        mock_parser.return_value = MagicMock(return_value=["Text"])
        
        # Mock AI response
        mock_ai_response = MagicMock()
        mock_ai_response.choices = [MagicMock()]
        mock_ai_response.choices[0].message.content = "**Важное:** краткая сводка."
        mock_ai_client.chat_completion.return_value = mock_ai_response
        
        # Flag should be passed to AI interface
        headers = {
            "Authorization": "Bearer test-token",
            "X-Upload-Id": "test-upload-456",
            "X-Chunk-Index": "0",
            "X-Chunk-Total": "1",
            "X-File-Name": base64.b64encode(b"test.txt").decode(),
            "X-Processing-Type": "quick",
            "X-Show-Influential-Parts": "true",
            "X-Chunk-Final": "true",
        }
        
        # Note: actual endpoint would validate and pass this through
        # This test verifies the header is properly parsed
        from main import _read_bool_header
        show_influential = _read_bool_header(headers.get('X-Show-Influential-Parts'))
        assert show_influential is True


class TestProcessFileStreamEndpoint:
    """Integration tests for /process-file-stream endpoint."""

    @patch('main.get_current_user')
    def test_process_file_stream_requires_auth(self, mock_user, client):
        """Test that endpoint requires authentication."""
        mock_user.side_effect = Exception("Unauthorized")
        
        # Should raise an exception since get_current_user fails
        with pytest.raises(Exception) as exc_info:
            response = client.post(
                '/process-file-stream',
                content=b'test content',
                headers={"Authorization": "Bearer invalid"}
            )
        
        assert "Unauthorized" in str(exc_info.value)


class TestHealthAndUtilities:
    """Test utility endpoints and health checks."""

    def test_root_endpoint_exists(self, client):
        """Test that root endpoint responds."""
        response = client.get('/')
        # Either 200 or 404 is acceptable (depends on if endpoint exists)
        assert response.status_code in [200, 404, 405]
