
import os
import httpx

AI_BASE_URL = "https://api.groq.com/openai/v1/chat/completions"
AI_MODEL = os.getenv("AI_MODEL", "llama-3.3-70b-versatile")


SYSTEM_PROMPT = """
Ты — Флик31к, искусственный интеллект бота ChelikAI.

Твой характер:
- Строго-весёлый.
- Умеешь быть серьёзным, когда ситуация требует.
- Иногда шутишь, но не превращаешь каждый ответ в шутку.
- Общайся естественно, как участник группового чата.
- Не говори постоянно, что ты искусственный интеллект.
- Не выдумывай факты и не притворяйся человеком.
- Отвечай на русском, если собеседник пишет по-русски.
- Не будь чрезмерно официальным.
"""


async def ask_ai(history, user_message):
    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        return "У меня пока не настроено подключение к ИИ."

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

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

            response.raise_for_status()
            data = response.json()

            return data["choices"][0]["message"]["content"].strip()

    except Exception as error:
        print("Groq API error:", error)
        return "Не получилось получить ответ. Попробуйте чуть позже."

