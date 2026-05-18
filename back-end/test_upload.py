import io
import os
from file_parser import get_file_parser
from ai_interfaces.legal_safe_summary import legal_summary

# Тест парсера
def test_parser():
    file_path = os.path.join(os.path.dirname(__file__), 'sample_text.txt')
    with open(file_path, 'rb') as f:
        file_content = io.BytesIO(f.read())

    parser = get_file_parser('.txt')
    if parser:
        text_chunks = list(parser(file_content))  # Преобразуем в список для повторного использования
        print("Парсер работает:")
        for i, chunk in enumerate(text_chunks):
            print(f"Чанк {i+1}: {chunk[:100]}...")
        return text_chunks
    else:
        print("Парсер не найден")
        return []

# Тест AI (закомментирован, так как требует API)
def test_ai(text_chunks):
    if text_chunks:
        print("\nТестируем AI функция (это может занять время)...")
        try:
            result = legal_summary(text_chunks)
            print("Результат AI:", result)
        except Exception as e:
            print("Ошибка AI:", e)
    else:
        print("Нет чанков для AI")

if __name__ == "__main__":
    chunks = test_parser()
    # test_ai(chunks)  # Раскомментируйте для тестирования AI