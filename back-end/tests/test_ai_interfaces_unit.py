"""Unit tests for AI interfaces (styled_summary and timelimit_conditional_length)."""

import pytest
from unittest.mock import patch, MagicMock
import sys
from pathlib import Path

backend_dir = Path(__file__).parent.parent
sys.path.insert(0, str(backend_dir))

from ai_interfaces.styled_summary import stylistic_summary, stream_stylistic_summary
from ai_interfaces.timelimit_conditional_length import quick_short_summary, stream_quick_short_summary


class TestStylizedSummary:
    """Unit tests for styled_summary module."""

    @patch('ai_interfaces.styled_summary.client')
    @patch('ai_interfaces.styled_summary.group_small_chunks')
    def test_stylistic_summary_basic(self, mock_group, mock_client, sample_text_chunks):
        """Test basic stylistic summary without bold highlighting."""
        mock_group.return_value = sample_text_chunks
        
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "Результат суммаризации в деловом стиле."
        
        mock_client.chat_completion.side_effect = [
            MagicMock(choices=[MagicMock(message=MagicMock(content="Сводка 1."))]),
            MagicMock(choices=[MagicMock(message=MagicMock(content="Сводка 2."))]),
            MagicMock(choices=[MagicMock(message=MagicMock(content="Сводка 3."))]),
            MagicMock(choices=[MagicMock(message=MagicMock(content="Финальная сводка в деловом стиле."))]),
        ]
        
        result = stylistic_summary(sample_text_chunks, style="business", bold_key_fragments=False)
        
        assert result is not None
        assert mock_client.chat_completion.call_count == 4
        
        first_call_args = mock_client.chat_completion.call_args_list[0]
        prompt = first_call_args.kwargs['messages'][0]['content']
        assert "деловом" in prompt

    @patch('ai_interfaces.styled_summary.client')
    @patch('ai_interfaces.styled_summary.group_small_chunks')
    def test_stylistic_summary_with_bold_flag(self, mock_group, mock_client, sample_text_chunks):
        """Test stylistic summary with bold highlighting enabled."""
        mock_group.return_value = sample_text_chunks
        
        mock_client.chat_completion.side_effect = [
            MagicMock(choices=[MagicMock(message=MagicMock(content="**Важное:** Сводка 1."))]),
            MagicMock(choices=[MagicMock(message=MagicMock(content="**Ключевой пункт:** Сводка 2."))]),
            MagicMock(choices=[MagicMock(message=MagicMock(content="**Основное:** Сводка 3."))]),
            MagicMock(choices=[MagicMock(message=MagicMock(content="**Значимое:** Финальная сводка."))]),
        ]
        
        result = stylistic_summary(sample_text_chunks, style="casual", bold_key_fragments=True)
        
        assert result is not None
        assert mock_client.chat_completion.call_count == 4
        calls = [call.kwargs['messages'][0]['content'] for call in mock_client.chat_completion.call_args_list]
        assert any("**" in call or "жирный" in call.lower() for call in calls)

    @patch('ai_interfaces.styled_summary.client')
    @patch('ai_interfaces.styled_summary.group_small_chunks')
    def test_stream_stylistic_summary(self, mock_group, mock_client, sample_text_chunks):
        """Test streaming stylistic summary yields partial results."""
        mock_group.return_value = sample_text_chunks[:2]
        
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        
        mock_response.choices[0].message.content = "Сводка фрагмента 1."
        mock_client.chat_completion.side_effect = [
            MagicMock(choices=[MagicMock(message=MagicMock(content="Сводка фрагмента 1."))]),
            MagicMock(choices=[MagicMock(message=MagicMock(content="Сводка фрагмента 2."))]),
            MagicMock(choices=[MagicMock(message=MagicMock(content="Итоговая сводка всех фрагментов."))]),
        ]
        
        partials = list(stream_stylistic_summary(sample_text_chunks[:2], bold_key_fragments=False))
        assert len(partials) >= 2
        assert any("фрагмент" in p or "Сводка" in p for p in partials)

    @patch('ai_interfaces.styled_summary.client')
    @patch('ai_interfaces.styled_summary.group_small_chunks')
    def test_stylistic_summary_style_normalization(self, mock_group, mock_client, sample_text_chunks):
        """Test that different style names are correctly normalized."""
        mock_group.return_value = sample_text_chunks[:1]
        
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "Результат."
        mock_client.chat_completion.return_value = mock_response

        stylistic_summary(sample_text_chunks[:1], style="formal", bold_key_fragments=False)
        
        call_args = mock_client.chat_completion.call_args
        prompt = call_args.kwargs['messages'][0]['content']
        assert "формальном" in prompt


class TestQuickSummary:
    """Unit tests for timelimit_conditional_length module."""

    @patch('ai_interfaces.timelimit_conditional_length.client')
    @patch('ai_interfaces.timelimit_conditional_length.group_small_chunks')
    def test_quick_summary_basic(self, mock_group, mock_client, sample_text_chunks):
        """Test quick summary without bold highlighting."""
        mock_group.return_value = sample_text_chunks
        
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "Краткая сводка текста."
        mock_client.chat_completion.return_value = mock_response
        
        result = quick_short_summary(sample_text_chunks, time_limit_minutes=5, bold_key_fragments=False)
        
        assert result is not None
        assert mock_client.chat_completion.called

    @patch('ai_interfaces.timelimit_conditional_length.client')
    @patch('ai_interfaces.timelimit_conditional_length.group_small_chunks')
    def test_quick_summary_with_bold_flag(self, mock_group, mock_client, sample_text_chunks):
        """Test quick summary with bold highlighting enabled."""
        mock_group.return_value = sample_text_chunks
        
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "**Важное:** краткая сводка."
        mock_client.chat_completion.return_value = mock_response
        
        result = quick_short_summary(sample_text_chunks, time_limit_minutes=5, bold_key_fragments=True)
        
        assert result is not None
        call_args = mock_client.chat_completion.call_args
        prompt = call_args.kwargs['messages'][0]['content']
        assert "**" in prompt or "жирный" in prompt.lower()

    @patch('ai_interfaces.timelimit_conditional_length.client')
    @patch('ai_interfaces.timelimit_conditional_length.group_small_chunks')
    def test_quick_summary_time_budget(self, mock_group, mock_client, sample_text_chunks):
        """Test that time limit affects token budget calculation."""
        mock_group.return_value = sample_text_chunks[:1]
        
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "Результат."
        mock_client.chat_completion.return_value = mock_response

        quick_short_summary(sample_text_chunks[:1], time_limit_minutes=10, bold_key_fragments=False)
        
        call_args = mock_client.chat_completion.call_args
        max_tokens = call_args.kwargs.get('max_tokens')
        assert max_tokens is not None
        assert max_tokens > 0

    @patch('ai_interfaces.timelimit_conditional_length.client')
    @patch('ai_interfaces.timelimit_conditional_length.group_small_chunks')
    def test_stream_quick_summary(self, mock_group, mock_client, sample_text_chunks):
        """Test streaming quick summary yields partial results."""
        mock_group.return_value = sample_text_chunks[:2]

        mock_client.chat_completion.side_effect = [
            MagicMock(choices=[MagicMock(message=MagicMock(content="Быстрая сводка 1."))]),
            MagicMock(choices=[MagicMock(message=MagicMock(content="Быстрая сводка 2."))]),
            MagicMock(choices=[MagicMock(message=MagicMock(content="Итоговая краткая сводка."))]),
        ]
        
        partials = list(stream_quick_short_summary(sample_text_chunks[:2], time_limit_minutes=5, bold_key_fragments=False))
        
        assert len(partials) >= 2
        assert any("сводка" in p.lower() for p in partials)
