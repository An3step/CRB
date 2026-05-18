import os
from huggingface_hub import InferenceClient
from chunk_optimizer import group_small_chunks

HF_TOKEN = os.getenv('HUGGINGFACE_API_TOKEN') or os.getenv('HF_API_TOKEN')
if not HF_TOKEN:
    raise RuntimeError(
        'HUGGINGFACE_API_TOKEN or HF_API_TOKEN environment variable is required'
    )

client = InferenceClient(token=HF_TOKEN, timeout=180)

# 1. Задача: «Юридически безопасная выжимка» (Рекомендуется Phi-4-mini)
# Эта модель обладает самым низким уровнем галлюцинаций (3.7%) в своем классе.[1, 2]
def _clean_partial_summary(raw_summary: str) -> str:
    lines = raw_summary.splitlines()
    cleaned_lines = []
    for line in lines:
        stripped = line.strip()
        if not stripped:
            cleaned_lines.append(line)
            continue
        if stripped.lower().startswith("ключевые факты:"):
            cleaned_line = stripped[len("ключевые факты:"):].strip()
            if cleaned_line:
                cleaned_lines.append(cleaned_line)
            continue
        if stripped.lower() == "ключевые факты":
            continue
        cleaned_lines.append(line)

    return "\n".join(cleaned_lines).strip()


def _is_legal_text(text_chunk: str) -> bool:
    response = client.chat_completion(
        model="meta-llama/Llama-3.1-8B-Instruct:fastest",
        messages=[
            {
                "role": "system",
                "content": "Ты — эксперт по юридическим текстам. Определи, является ли этот фрагмент юридическим или правовым документом. Отвечай только 'Да' или 'Нет'.",
            },
            {"role": "user", "content": text_chunk},
        ],
        max_tokens=30,
        temperature=0.0,
    )

    answer = response.choices[0].message.content.strip().lower()
    return answer.startswith("да") or answer.startswith("yes") or "да" in answer


def _wrap_partial_summary(summaries, error):
    if not summaries:
        raise error
    partial = _clean_partial_summary("\n".join(summaries)).strip()
    warning = "\n\n⚠️ Внимание: часть текста не удалось обработать из-за ошибки. Ниже приведен частичный результат."
    return f"{partial}{warning}"


def legal_summary(text_chunks):
    if not text_chunks:
        return "Текст пуст. Невозможно выполнить юридическую выжимку."

    if not _is_legal_text(text_chunks[0]):
        return "Текст не распознан как юридический документ. Юридическая выжимка применяется только к юридическим текстам."

    text_chunks = group_small_chunks(text_chunks)
    summaries = []
    
    try:
        # Этап "Map": Суммаризация каждого фрагмента
        for i, chunk in enumerate(text_chunks):
            print(f"Обработка юридического фрагмента №{i+1}...")
            chunk_max_tokens = 500
            
            response = client.chat_completion(
                model="meta-llama/Llama-3.1-8B-Instruct:fastest",
                messages=[
                    {
                        "role": "system",
                        "content": f"Ты — юридический аналитик. Извлеки ключевые факты из этого фрагмента текста без искажений. Дай ответ без заголовков и без повторяющихся формулировок 'Ключевые факты'. Ответ должен укладываться в 1-2 предложения и не превышать {chunk_max_tokens} токенов. Если лимит токенов близок, закончи последнюю мысль корректным завершённым предложением.",
                    },
                    {"role": "user", "content": chunk}
                ],
                max_tokens=chunk_max_tokens,
                temperature=0.1
            )
            summaries.append(_clean_partial_summary(response.choices[0].message.content))
    except Exception as exc:
        return _wrap_partial_summary(summaries, exc)

    # Этап "Reduce": Итоговая сборка всех выжимок
    final_input = "\n".join(summaries)
    
    try:
        final_response = client.chat_completion(
            model="meta-llama/Llama-3.1-8B-Instruct:fastest",
            messages=[
                {"role": "system", "content": "Ты — юридический эксперт. Слей эти выжимки в один связный юридический отчет, сохраняя точность фактов. Ответ должен быть цельным, завершённым и не обрываться на середине слова или предложения. Если приходится обрезать по лимиту, завершай последнюю мысль законченным предложением."},
                {"role": "user", "content": final_input}
            ],
            max_tokens=1500,
            temperature=0.1
        )
        return _clean_partial_summary(final_response.choices[0].message.content)
    except Exception as exc:
        return _wrap_partial_summary(summaries, exc)


def stream_legal_summary(text_chunks):
    if not text_chunks:
        yield "Текст пуст. Невозможно выполнить юридическую выжимку."
        return

    if not _is_legal_text(text_chunks[0]):
        yield "Текст не распознан как юридический документ. Юридическая выжимка применяется только к юридическим текстам."
        return

    text_chunks = group_small_chunks(text_chunks)
    summaries = []

    try:
        for i, chunk in enumerate(text_chunks):
            print(f"Обработка юридического фрагмента №{i+1}...")
            chunk_max_tokens = 500

            response = client.chat_completion(
                model="meta-llama/Llama-3.1-8B-Instruct:fastest",
                messages=[
                    {
                        "role": "system",
                        "content": f"Ты — юридический аналитик. Извлеки ключевые факты из этого фрагмента текста без искажений. Дай ответ без заголовков и без повторяющихся формулировок 'Ключевые факты'. Ответ должен укладываться в 1-2 предложения и не превышать {chunk_max_tokens} токенов. Если лимит токенов близок, закончи последнюю мысль корректным завершённым предложением.",
                    },
                    {"role": "user", "content": chunk}
                ],
                max_tokens=chunk_max_tokens,
                temperature=0.1
            )
            partial = _clean_partial_summary(response.choices[0].message.content)
            summaries.append(partial)
            yield partial
    except Exception:
        partial_result = _clean_partial_summary("\n".join(summaries)).strip()
        warning = "\n\n⚠️ Внимание: часть текста не удалось обработать из-за ошибки. Ниже приведен частичный результат."
        yield f"{partial_result}{warning}"
        return

    final_input = "\n".join(summaries)

    try:
        final_response = client.chat_completion(
            model="meta-llama/Llama-3.1-8B-Instruct:fastest",
            messages=[
                {"role": "system", "content": "Ты — юридический эксперт. Слей эти выжимки в один связный юридический отчет, сохраняя точность фактов. Ответ должен быть цельным, завершённым и не обрываться на середине слова или предложения. Если приходится обрезать по лимиту, завершай последнюю мысль законченным предложением."},
                {"role": "user", "content": final_input}
            ],
            max_tokens=1500,
            temperature=0.1
        )
        yield _clean_partial_summary(final_response.choices[0].message.content)
    except Exception:
        partial_result = _clean_partial_summary("\n".join(summaries)).strip()
        warning = "\n\n⚠️ Внимание: часть текста не удалось обработать из-за ошибки. Ниже приведен частичный результат."
        yield f"{partial_result}{warning}"

# def advanced_process(text, task_type="legal"):
#     if task_type == "legal":
#         system_msg = "Ты — юридический эксперт. Твоя задача — извлечь факты без искажений. Если сомневаешься, пиши 'Данные отсутствуют'."
#     else:
#         system_msg = "Сделай краткую выжимку текста."

#     response = client.chat_completion(
#         # Qwen3.5-9B сейчас лучше всего поддерживается провайдерами DeepInfra и Together
#         model="meta-llama/Llama-3.1-8B-Instruct:fastest",
#         messages=[
#             {"role": "system", "content": system_msg},
#             {"role": "user", "content": text}
#         ],
#         max_tokens=800,
#         temperature=0.1 # Низкая температура для юридической точности [4]
#     )
#     return response.choices[0].message.content