#!/usr/bin/env python3
"""
Модуль для суммаризации текста с использованием легковесной модели.
"""

from transformers import pipeline
import torch

def load_summarizer_model():
    """
    Загрузка небольшой модели для суммаризации.
    Используется distilbart-cnn-12-6 - легковесная версия BART.
    Альтернативы: 'facebook/bart-large-cnn' (больше), 't5-small' (очень маленькая)
    """
    # Используем distilbart - хороший баланс между размером и качеством
    model_name = "sshleifer/distilbart-cnn-12-6"
    
    # Для CPU используем float32, для GPU можно float16
    device = 0 if torch.cuda.is_available() else -1
    
    summarizer = pipeline(
        "summarization",
        model=model_name,
        device=device,
        torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32
    )
    
    return summarizer

# Загружаем модель один раз при импорте модуля
_summarizer = None

def get_summarizer():
    """Ленивая загрузка модели."""
    global _summarizer
    if _summarizer is None:
        _summarizer = load_summarizer_model()
    return _summarizer

def summarize_text(text, max_length=150, min_length=30, do_sample=False):
    """
    Суммаризация текста с помощью предобученной модели.
    
    Args:
        text (str): Исходный текст для суммаризации
        max_length (int): Максимальная длина суммаризации
        min_length (int): Минимальная длина суммаризации
        do_sample (bool): Использовать sampling или нет
    
    Returns:
        str: Суммаризированный текст
    """
    if not text or len(text.strip()) == 0:
        return "Текст не предоставлен для суммаризации."
    
    # Ограничиваем длину входного текста (модель имеет ограничение)
    # DistilBART может обработать до 1024 токенов
    if len(text) > 4000:
        # Обрезаем текст, сохраняя целые предложения
        text = text[:4000].rsplit('.', 1)[0] + '.'
    
    summarizer = get_summarizer()
    
    # Настройка параметров суммаризации
    params = {
        "max_length": max_length,
        "min_length": min_length,
        "do_sample": do_sample,
        "clean_up_tokenization_spaces": True
    }
    
    # Для коротких текстов уменьшаем максимальную длину
    if len(text.split()) < 100:
        params["max_length"] = min(50, max_length)
        params["min_length"] = min(10, min_length)
    
    try:
        result = summarizer(text, **params)
        return result[0]['summary_text']
    except Exception as e:
        print(f"Ошибка при суммаризации: {e}")
        # Возвращаем первые несколько предложений как fallback
        sentences = text.split('.')
        fallback = '. '.join(sentences[:2]) + '.'
        return fallback if len(fallback) > 10 else text[:200]

# Альтернативная версия с еще более легковесной моделью (T5-small)
def summarize_text_tiny(text, max_length=100, min_length=20):
    """
    Суммаризация с использованием очень маленькой модели T5-small.
    Занимает ~300MB RAM вместо ~1GB у DistilBART.
    """
    from transformers import T5ForConditionalGeneration, T5Tokenizer
    
    model_name = "t5-small"
    tokenizer = T5Tokenizer.from_pretrained(model_name)
    model = T5ForConditionalGeneration.from_pretrained(model_name)
    
    # T5 требует префикс "summarize: "
    input_text = "summarize: " + text[:2000]
    
    inputs = tokenizer.encode(input_text, return_tensors="pt", max_length=512, truncation=True)
    
    outputs = model.generate(
        inputs,
        max_length=max_length,
        min_length=min_length,
        length_penalty=2.0,
        num_beams=4,
        early_stopping=True
    )
    
    summary = tokenizer.decode(outputs[0], skip_special_tokens=True)
    return summary

# Очень простая fallback функция (без внешних зависимостей)
def simple_summarize(text, num_sentences=3):
    """
    Простейшая суммаризация без ML модели.
    Возвращает первые N предложений текста.
    """
    sentences = text.replace('\n', ' ').split('.')
    sentences = [s.strip() for s in sentences if len(s.strip()) > 20]
    
    if len(sentences) <= num_sentences:
        return text
    
    summary = '. '.join(sentences[:num_sentences]) + '.'
    return summary

if __name__ == "__main__":
    # Простой тест работы модуля
    test_text = """
    Искусственный интеллект (ИИ) — это область компьютерных наук, 
    занимающаяся созданием интеллектуальных машин, которые работают и реагируют как люди. 
    Современные системы ИИ могут обучаться на данных, распознавать образы, 
    принимать решения и решать сложные задачи. Машинное обучение, глубокое обучение 
    и нейронные сети являются ключевыми подходами в современном ИИ. 
    ИИ находит применение в медицине, финансах, транспорте, образовании и многих других областях.
    """
    
    print("Тестирование суммаризации...")
    print("=" * 50)
    
    # Используем основную функцию
    summary = summarize_text(test_text)
    print("Результат суммаризации:")
    print(summary)
    
    print("\n" + "=" * 50)
    print("Простая суммаризация (fallback):")
    print(simple_summarize(test_text, num_sentences=2))