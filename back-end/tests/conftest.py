"""Shared fixtures and test configuration for backend tests."""

import os
import sys
from pathlib import Path
import tempfile
from unittest.mock import MagicMock, patch

import pytest

# Add parent directory to path for imports
backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))


@pytest.fixture
def mock_huggingface_client():
    """Mock Hugging Face InferenceClient to avoid API calls."""
    with patch('ai_interfaces.styled_summary.client') as mock_client, \
         patch('ai_interfaces.timelimit_conditional_length.client') as mock_quick_client, \
         patch('ai_interfaces.legal_safe_summary.client') as mock_legal_client:
        
        # Setup default response
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "Мокированный результат суммаризации."
        
        mock_client.chat_completion.return_value = mock_response
        mock_quick_client.chat_completion.return_value = mock_response
        mock_legal_client.chat_completion.return_value = mock_response
        
        yield {
            'styled': mock_client,
            'quick': mock_quick_client,
            'legal': mock_legal_client,
            'response': mock_response
        }


@pytest.fixture
def sample_text_chunks():
    """Provide sample text chunks for testing."""
    return [
        "Первый фрагмент текста. Содержит важную информацию о компании.",
        "Второй фрагмент текста. Описывает процессы и процедуры.",
        "Третий фрагмент текста. Заключение и рекомендации."
    ]


@pytest.fixture
def temp_upload_dir():
    """Create a temporary directory for upload testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


@pytest.fixture
def sample_file_content():
    """Provide sample file content for parsing tests."""
    return """
    Заголовок документа
    
    Первый раздел содержит важную информацию.
    Второй раздел описывает детали и особенности.
    Третий раздел содержит выводы и рекомендации.
    """
