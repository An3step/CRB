from transformers import pipeline
import torch

# Использование pipeline для суммаризации с моделью, обученной на английском
# Для русского языка используем Facebook BART, который хорошо работает с многоязычными текстами
device = 0 if torch.cuda.is_available() else -1

summarizer = pipeline(
    "summarization",
    model="facebook/bart-large-cnn",
    device=device
)

def summarize_text(text: str, max_length: int = 100, min_length: int = 30) -> str:
    """
    Суммаризирует текст с использованием модели BART.

    :param text: Исходный текст для суммаризации
    :param max_length: Максимальная длина суммаризации
    :param min_length: Минимальная длина суммаризации
    :return: Суммаризированный текст
    """
    if not text or len(text.split()) < 10:
        return text
    
    try:
        summary = summarizer(text, max_length=max_length, min_length=min_length, do_sample=False)
        return summary[0]['summary_text']
    except Exception as e:
        print(f"Ошибка при суммаризации: {e}")
        return text