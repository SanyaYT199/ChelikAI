
import os
import httpx

AI_BASE_URL = "https://api.groq.com/openai/v1/chat/completions"
AI_MODEL = os.getenv("AI_MODEL", "llama-3.3-70b-versatile")

SYSTEM_PROMPT = """
Ты — Флик31к, искусственный интеллект ChelikAI.

Характер:
- Строго-весёлый.
- Умеешь быть серьёзным.
- Иногда шутишь, но не постоянно.
- Общайся естественно, как участник чата.
- Не выдумывай факты.
- Отвечай на языке собеседника.
"""

async def ask_ai(history, user_message):
    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        return "Не настроен API-ключ ИИ."

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT}
    ]

    for item in history:
        messages.append({
            "role": "user",
            "content": f'{item["username"]}: {item["message"]}'
        })

    messages.append({
        "role": "user",
        "content": user_message
    })

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": AI_MODEL,
        "messages": messages,
        "temperature": 0.8,
        "max_tokens": 500
    }

    try:
        async with httpx.AsyncClient(timeout=40) as client:
            response = await client.post(
                AI_BASE_URL,
                headers=headers,
                json=payload
            )

            if response.status_code != 200:
                print("GROQ STATUS:", response.status_code)
                print("GROQ RESPONSE:", response.text)
                return "Ошибка ИИ. Подробности есть в логах."

            data = response.json()

            return data["choices"][0]["message"]["content"].strip()

    except Exception as error:
        print("GROQ CONNECTION ERROR:", repr(error))
        return "Не удалось связаться с ИИ."
