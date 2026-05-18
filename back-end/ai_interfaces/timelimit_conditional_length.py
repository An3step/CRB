import os
from huggingface_hub import InferenceClient
from chunk_optimizer import group_small_chunks

HF_TOKEN = os.getenv('HUGGINGFACE_API_TOKEN') or os.getenv('HF_API_TOKEN')
if not HF_TOKEN:
    raise RuntimeError(
        'HUGGINGFACE_API_TOKEN or HF_API_TOKEN environment variable is required'
    )

client = InferenceClient(token=HF_TOKEN, timeout=180)

# 3. Контроль длины под лимит времени (Llama 3.1 за скорость)
def _wrap_partial_summary(summaries, error):
    if not summaries:
        raise error
    partial = "\n".join(summaries).strip()
    warning = "\n\n⚠️ Внимание: часть текста не удалось обработать из-за ошибки. Ниже приведен частичный результат."
    return f"{partial}{warning}"


def quick_short_summary(text_chunks, time_limit_minutes=5, bold_key_fragments=False):
    text_chunks = group_small_chunks(text_chunks)
    summaries = []
    
    # Этап "Map": Краткая суммаризация каждого фрагмента с ограничением времени
    minute_budget = max(1, time_limit_minutes)
    chunk_max_tokens = min(800, max(120, minute_budget * 80))

    try:
        for i, chunk in enumerate(text_chunks):
            print(f"Обработка быстрого фрагмента №{i+1}...")
            
            prompt = f"""
Сделай очень краткий вывод из этого фрагмента в 1-2 предложениях.
Итоговая summary должна соответствовать примерно {minute_budget} минутам чтения.
Уложись в {chunk_max_tokens} токенов и, если лимит будет достигнут, заверши последнюю мысль корректным предложением."""
            if bold_key_fragments:
                prompt += " Выдели самые важные фрагменты ответа жирным шрифтом при помощи Markdown-обёртки **...** и обязательно сохрани это выделение в итоговом ответе."
            prompt += f" Фрагмент: {chunk}"

            response = client.chat_completion(
                model="meta-llama/Llama-3.1-8B-Instruct:fastest",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=chunk_max_tokens,
                temperature=0.1
            )
            summaries.append(response.choices[0].message.content)
    except Exception as exc:
        return _wrap_partial_summary(summaries, exc)

    final_input = "\n".join(summaries)
    final_prompt = f"Ты — редактор. Слей эти краткие выводы в один итоговый краткий отчет, рассчитанный примерно на {minute_budget} минут чтения. Ответ должен быть завершённым, не обрываться на середине слова и содержать связную мысль. Если лимит токенов подходит к концу, заверши последнюю мысль корректным предложением."
    if bold_key_fragments:
        final_prompt += " Сохрани и, если они ещё не выделены, добавь выделение самых важных фрагментов жирным шрифтом при помощи Markdown-обёртки **...**."

    final_response = client.chat_completion(
        model="meta-llama/Llama-3.1-8B-Instruct:fastest",
        messages=[
            {"role": "system", "content": final_prompt},
            {"role": "user", "content": final_input}
        ],
        max_tokens=min(800, chunk_max_tokens + 200),
        temperature=0.1
    )
    return final_response.choices[0].message.content


def stream_quick_short_summary(text_chunks, time_limit_minutes=5, bold_key_fragments=False):
    text_chunks = group_small_chunks(text_chunks)
    summaries = []
    minute_budget = max(1, time_limit_minutes)
    chunk_max_tokens = min(800, max(120, minute_budget * 80))

    try:
        for i, chunk in enumerate(text_chunks):
            print(f"Обработка быстрого фрагмента №{i+1}...")
            prompt = f"""
Сделай очень краткий вывод из этого фрагмента в 1-2 предложениях.
Итоговая summary должна соответствовать примерно {minute_budget} минутам чтения.
Уложись в {chunk_max_tokens} токенов и, если лимит будет достигнут, заверши последнюю мысль корректным предложением."""
            if bold_key_fragments:
                prompt += " Выдели самые важные фрагменты ответа жирным шрифтом при помощи Markdown-обёртки **...** и сохрани это выделение в итоговом ответе."
            prompt += f" Фрагмент: {chunk}"

            response = client.chat_completion(
                model="meta-llama/Llama-3.1-8B-Instruct:fastest",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=chunk_max_tokens,
                temperature=0.1
            )
            partial = response.choices[0].message.content
            summaries.append(partial)
            yield partial
    except Exception:
        partial_result = "\n".join(summaries).strip()
        warning = "\n\n⚠️ Внимание: часть текста не удалось обработать из-за ошибки. Ниже приведен частичный результат."
        yield f"{partial_result}{warning}"
        return

    final_input = "\n".join(summaries)
    final_prompt = f"Ты — редактор. Слей эти краткие выводы в один итоговый краткий отчет, рассчитанный примерно на {minute_budget} минут чтения. Ответ должен быть завершённым, не обрываться на середине слова и содержать связную мысль. Если лимит токенов подходит к концу, заверши последнюю мысль корректным предложением."
    if bold_key_fragments:
        final_prompt += " Сохрани и, если они ещё не выделены, добавь выделение самых важных фрагментов жирным шрифтом при помощи Markdown-обёртки **...**."

    try:
        final_response = client.chat_completion(
            model="meta-llama/Llama-3.1-8B-Instruct:fastest",
            messages=[
                {"role": "system", "content": final_prompt},
                {"role": "user", "content": final_input}
            ],
            max_tokens=min(800, chunk_max_tokens + 200),
            temperature=0.1
        )
        yield final_response.choices[0].message.content
    except Exception:
        partial_result = "\n".join(summaries).strip()
        warning = "\n\n⚠️ Внимание: часть текста не удалось обработать из-за ошибки. Ниже приведен частичный результат."
        yield f"{partial_result}{warning}"
        return