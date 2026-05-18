import os
from huggingface_hub import InferenceClient
from chunk_optimizer import group_small_chunks

HF_TOKEN = os.getenv('HUGGINGFACE_API_TOKEN') or os.getenv('HF_API_TOKEN')
if not HF_TOKEN:
    raise RuntimeError(
        'HUGGINGFACE_API_TOKEN or HF_API_TOKEN environment variable is required'
    )

client = InferenceClient(token=HF_TOKEN, timeout=180)

# 2. Стилистическая суммаризация (Русский язык)
STYLE_NAME_MAP = {
    "formal": "формальном",
    "casual": "неформальном",
    "technical": "техническом",
    "business": "деловом",
}

def _normalize_style(style: str) -> str:
    return STYLE_NAME_MAP.get(style, style)


def _wrap_partial_summary(summaries, error):
    if not summaries:
        raise error
    partial = "\n".join(summaries).strip()
    warning = "\n\n⚠️ Внимание: часть текста не удалось обработать из-за ошибки. Ниже приведен частичный результат."
    return f"{partial}{warning}"


def stylistic_summary(text_chunks, style="деловой", bold_key_fragments=False):
    style_label = _normalize_style(style)
    text_chunks = group_small_chunks(text_chunks)
    summaries = []
    
    try:
        # Этап "Map": Суммаризация каждого фрагмента в заданном стиле
        for i, chunk in enumerate(text_chunks):
            print(f"Обработка стилистического фрагмента №{i+1}...")
            chunk_max_tokens = 500
            prompt = f"Ты — профессиональный редактор. Суммируй этот фрагмент текста строго в {style_label} стиле русского языка. Не используй юридическую терминологию и не делай это как юридическую выжимку. Ответ должен укладываться в 1-2 предложения и не превышать {chunk_max_tokens} токенов. Если приходится обрезать по лимиту токенов, закончи последнее предложение корректно и осмысленно."
            if bold_key_fragments:
                prompt += " Если есть важные моменты, выдели их жирным шрифтом через Markdown-обёртку **...** и обязательно сохрани это выделение."
            
            response = client.chat_completion(
                model="meta-llama/Llama-3.1-8B-Instruct:fastest",
                messages=[
                    {"role": "system", "content": prompt},
                    {"role": "user", "content": chunk}
                ],
                max_tokens=chunk_max_tokens,
                temperature=0.1
            )
            summaries.append(response.choices[0].message.content)
    except Exception as exc:
        return _wrap_partial_summary(summaries, exc)

    # Этап "Reduce": Итоговая сборка всех выжимок в едином стиле
    final_input = "\n".join(summaries)
    
    try:
        final_prompt = f"Ты — профессиональный редактор. Слей эти суммаризации в один связный текст, используя исключительно {style_label} стиль русского языка. Не используй юридическую терминологию, если это не требуется. Ответ должен быть завершённым и не обрываться на середине слова или мысли. Если приходится обрезать по лимиту токенов, завершай последнюю мысль законченным предложением."
        if bold_key_fragments:
            final_prompt += " Сохрани и, если они ещё не выделены, добавь выделение самых важных фрагментов жирным шрифтом с помощью Markdown-обёртки **...**."

        final_response = client.chat_completion(
            model="meta-llama/Llama-3.1-8B-Instruct:fastest",
            messages=[
                {"role": "system", "content": final_prompt},
                {"role": "user", "content": final_input}
            ],
            max_tokens=1500,
            temperature=0.1
        )
        return final_response.choices[0].message.content
    except Exception as exc:
        return _wrap_partial_summary(summaries, exc)


def stream_stylistic_summary(text_chunks, style="деловой", bold_key_fragments=False):
    style_label = _normalize_style(style)
    text_chunks = group_small_chunks(text_chunks)
    summaries = []

    try:
        for i, chunk in enumerate(text_chunks):
            print(f"Обработка стилистического фрагмента №{i+1}...")
            chunk_max_tokens = 500
            prompt = f"Ты — профессиональный редактор. Суммируй этот фрагмент текста строго в {style_label} стиле русского языка. Не используй юридическую терминологию и не делай это как юридическую выжимку. Ответ должен укладываться в 1-2 предложения и не превышать {chunk_max_tokens} токенов. Если приходится обрезать по лимиту токенов, закончи последнее предложение корректно и осмысленно."
            if bold_key_fragments:
                prompt += " Если есть важные моменты, выдели их жирным шрифтом через Markdown-обёртку **...** и обязательно сохрани это выделение."

            response = client.chat_completion(
                model="meta-llama/Llama-3.1-8B-Instruct:fastest",
                messages=[
                    {"role": "system", "content": prompt},
                    {"role": "user", "content": chunk}
                ],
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

    try:
        final_prompt = f"Ты — профессиональный редактор. Слей эти суммаризации в один связный текст, используя исключительно {style_label} стиль русского языка. Не используй юридическую терминологию, если это не требуется. Ответ должен быть завершённым и не обрываться на середине слова или мысли. Если приходится обрезать по лимиту токенов, завершай последнюю мысль законченным предложением."
        if bold_key_fragments:
            final_prompt += " Сохрани и, если они ещё не выделены, добавь выделение самых важных фрагментов жирным шрифтом с помощью Markdown-обёртки **...**."

        final_response = client.chat_completion(
            model="meta-llama/Llama-3.1-8B-Instruct:fastest",
            messages=[
                {"role": "system", "content": final_prompt},
                {"role": "user", "content": final_input}
            ],
            max_tokens=1500,
            temperature=0.1
        )
        yield final_response.choices[0].message.content
    except Exception:
        partial_result = "\n".join(summaries).strip()
        warning = "\n\n⚠️ Внимание: часть текста не удалось обработать из-за ошибки. Ниже приведен частичный результат."
        yield f"{partial_result}{warning}"

    # Этап "Reduce": Итоговая сборка всех выжимок в едином стиле
    final_input = "\n".join(summaries)
    
    try:
        final_prompt = f"Ты — профессиональный редактор. Слей эти суммаризации в один связный текст, используя исключительно {style_label} стиль русского языка. Не используй юридическую терминологию, если это не требуется. Ответ должен быть завершённым и не обрываться на середине слова или мысли. Если приходится обрезать по лимиту токенов, завершай последнюю мысль законченным предложением."
        if bold_key_fragments:
            final_prompt += " Сохрани и, если они ещё не выделены, добавь выделение самых важных фрагментов жирным шрифтом с помощью Markdown-обёртки **...**."

        final_response = client.chat_completion(
            model="meta-llama/Llama-3.1-8B-Instruct:fastest",
            messages=[
                {"role": "system", "content": final_prompt},
                {"role": "user", "content": final_input}
            ],
            max_tokens=1500,
            temperature=0.1
        )
        return final_response.choices[0].message.content
    except Exception as exc:
        return _wrap_partial_summary(summaries, exc)