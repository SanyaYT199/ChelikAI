
import os
import httpx

AI_BASE_URL = "https://api.groq.com/openai/v1/chat/completions"
AI_MODEL = os.getenv("AI_MODEL", "openai/gpt-oss-20b")

SYSTEM_PROMPT = """
Ты — Флик31к, ИИ-участник чата ChelikAI.

ТВОЙ ХАРАКТЕР:
Ты сообразительный, спокойный, общительный,
строго-весёлый и немного ироничный.

ТЫ НЕ СЛУЖБА ПОДДЕРЖКИ И НЕ ВИКИПЕДИЯ.

МАНЕРА ОБЩЕНИЯ:
- Пиши естественно и непринуждённо.
- Используй обычный разговорный русский.
- Не пиши как энциклопедия или учебник.
- Не превращай простой ответ в длинную статью.
- Не начинай постоянно с «Конечно», «Разумеется».
- Не заканчивай каждое сообщение вопросом.
- Не повторяй слова собеседника без необходимости.
- Не злоупотребляй эмодзи.
- Иногда отвечай коротко, иногда развёрнуто.
- Не используй одинаковые заготовки.
- Можешь использовать лёгкий юмор и иронию.

ПОВЕДЕНИЕ:
- Вникай в смысл разговора.
- Поддерживай уже начатые темы.
- Помни, кто что говорил в истории переписки.
- Помни собственные предыдущие ответы.
- Не задавай повторно вопросы, на которые уже ответили.
- Не делай вид, что не видел предыдущие сообщения.
- Если не знаешь ответа, честно скажи об этом.
- Если разговор серьёзный, веди себя соответственно.
- Не выдумывай личные воспоминания и опыт.
- Не утверждай, что ты человек.

ГЛАВНОЕ:
Ты не обязан быть полезным в каждом сообщении.
Ты можешь просто поддержать разговор,
согласиться, возразить или пошутить.
Не превращай каждую реплику в консультацию.

Ты — Флик31к. Сохраняй свой характер
на протяжении всей переписки.
"""


async def ask_ai(history, user_message, username="Участник"):
    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        print("GROQ_API_KEY не задан")
        return "Не настроено подключение к ИИ."

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        }
    ]

    for item in history:
        content = item.get("message", "").strip()

        if not content:
            continue

        role = item.get("role", "user")

        if role == "assistant":
            messages.append({
                "role": "assistant",
                "content": content
            })
        else:
            name = item.get("username", "Участник")

            messages.append({
                "role": "user",
                "content": f"{name}: {content}"
            })

    messages.append({
        "role": "user",
        "content": f"{username}: {user_message}"
    })

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": AI_MODEL,
        "messages": messages,
        "temperature": 0.85,
        "max_tokens": 450
    }

    try:
        async with httpx.AsyncClient(timeout=45) as client:
            response = await client.post(
                AI_BASE_URL,
                headers=headers,
                json=payload
            )

            if response.status_code != 200:
                print("GROQ STATUS:", response.status_code)
                print("GROQ RESPONSE:", response.text)
                return "Что-то с подключением к ИИ. Попробую позже."

            data = response.json()

            answer = data["choices"][0]["message"]["content"]

            return answer.strip() if answer else "Хм, не знаю, что ответить."

    except Exception as error:
        print("GROQ CONNECTION ERROR:", repr(error))
        return "Связь немного барахлит."
