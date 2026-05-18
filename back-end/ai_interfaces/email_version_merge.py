import os
from huggingface_hub import InferenceClient
from chunk_optimizer import group_small_chunks

HF_TOKEN = os.getenv('HUGGINGFACE_API_TOKEN') or os.getenv('HF_API_TOKEN')
if not HF_TOKEN:
    raise RuntimeError(
        'HUGGINGFACE_API_TOKEN or HF_API_TOKEN environment variable is required'
    )

client = InferenceClient(token=HF_TOKEN, timeout=180)

def _wrap_partial_summary(summaries, error):
    if not summaries:
        raise error
    partial = "\n".join(summaries).strip()
    warning = "\n\n⚠️ Внимание: часть текста не удалось обработать из-за ошибки. Ниже приведен частичный результат."
    return f"{partial}{warning}"


def merge_versions(text_chunks):
    text_chunks = group_small_chunks(text_chunks)
    summaries = []
    
    try:
        # Этап "Map": Обработка каждого фрагмента версий
        for i, chunk in enumerate(text_chunks):
            print(f"Обработка фрагмента версий №{i+1}...")
            chunk_max_tokens = 500
            
            response = client.chat_completion(
                model="meta-llama/Llama-3.1-8B-Instruct:fastest",
                messages=[
                    {"role": "system", "content": f"Извлеки ключевые изменения и логику из этого фрагмента версий писем. Ответ должен укладываться в 1-2 предложения и не превышать {chunk_max_tokens} токенов. Если нужно, закончи последнее предложение корректно, даже если ответ приближается к лимиту токенов."},
                    {"role": "user", "content": chunk}
                ],
                max_tokens=chunk_max_tokens,
                temperature=0.1
            )
            summaries.append(response.choices[0].message.content)
    except Exception as exc:
        return _wrap_partial_summary(summaries, exc)

    # Этап "Reduce": Слияние в финальную версию
    final_input = "\n".join(summaries)
    
    try:
        final_response = client.chat_completion(
            model="meta-llama/Llama-3.1-8B-Instruct:fastest",
            messages=[
                {"role": "system", "content": "Слей эти версии писем в одну финальную, сохраняя хронологию и логику изменений. Ответ должен быть завершённым и не обрываться на середине слова или мысли. Если токенов мало, завершай последнюю мысль корректным и законченным предложением."},
                {"role": "user", "content": final_input}
            ],
            max_tokens=1500,
            temperature=0.1
        )
        return final_response.choices[0].message.content
    except Exception as exc:
        return _wrap_partial_summary(summaries, exc)