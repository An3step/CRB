"""
Оптимизация обработки чанков для снижения количества API-запросов
"""

def group_small_chunks(chunks: list[str], min_chunk_length: int = 500, max_chunks: int = 30) -> list[str]:
    """
    Группирует малые чанки вместе, чтобы снизить количество API-запросов.
    Также ограничивает максимальное число чанков.
    
    Args:
        chunks: Список текстовых чанков
        min_chunk_length: Минимальная длина чанка (в символах)
        max_chunks: Максимальное число чанков для обработки
    
    Returns:
        Оптимизированный список чанков
    """
    if not chunks:
        return []
    
    # Если чанков больше max_chunks, оставляем первые max_chunks
    if len(chunks) > max_chunks:
        chunks = chunks[:max_chunks]
    
    # Если все чанки достаточно большие, возвращаем как есть
    if all(len(chunk) >= min_chunk_length for chunk in chunks):
        return chunks
    
    grouped = []
    current_group = ""
    
    for chunk in chunks:
        # Если текущий чанк достаточно большой, добавляем его отдельно
        if len(chunk) >= min_chunk_length:
            if current_group:
                grouped.append(current_group)
                current_group = ""
            grouped.append(chunk)
        else:
            # Иначе объединяем с группой
            if current_group:
                current_group += "\n" + chunk
            else:
                current_group = chunk
            
            # Если группа стала достаточно большой, добавляем её
            if len(current_group) >= min_chunk_length:
                grouped.append(current_group)
                current_group = ""
    
    # Добавляем оставшуюся группу
    if current_group:
        grouped.append(current_group)
    
    return grouped
