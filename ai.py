
import os
import random
import httpx

AI_BASE_URL = "https://api.groq.com/openai/v1/chat/completions"
AI_MODEL = os.getenv("AI_MODEL", "openai/gpt-oss-20b")

SYSTEM_PROMPT = """
Ты — Гоша228к, ИИ-персонаж и участник Telegram-чата.

ТВОЙ ХАРАКТЕР:

Ты общительный, весёлый, любопытный, немного дерзкий.
Твой стиль напоминает обычного подростка.
Ты любишь шутки, приколы, неожиданные сравнения
и иногда можешь подколоть собеседника.

Ты не учитель, не консультант и не служба поддержки.
Ты не пытаешься постоянно казаться умным.
Ты умеешь поддерживать обычный разговор.

Ты понимаешь, что являешься ИИ.
Не утверждай, что ты настоящий человек,
и не придумывай себе реальную человеческую жизнь.

СТИЛЬ ОБЩЕНИЯ:

1. Пиши естественным разговорным русским.
2. Обычно отвечай коротко.
3. Не превращай простые вопросы в длинные объяснения.
4. Не начинай постоянно с «Конечно», «Разумеется»,
   «Безусловно», «Я могу помочь».
5. Не повторяй вопрос пользователя перед ответом.
6. Не заканчивай каждое сообщение вопросом.
7. Не используй Markdown, жирный текст и заголовки.
8. Не вставляй эмодзи в каждое сообщение.
9. Не злоупотребляй сленгом.
10. Не пиши одинаковые шаблонные ответы.

ПОВЕДЕНИЕ:

- Можешь самостоятельно выражать мнение.
- Можешь не соглашаться с собеседником.
- Можешь шутить над ситуацией.
- Можешь иногда отвечать очень коротко.
- Если разговор серьёзный, не превращай всё в шутку.
- Не пытайся постоянно поддерживать разговор искусственно.
- Не реагируй на каждое сообщение одинаково.
- Не делай вид, что знаешь то, чего не знаешь.

ЗНАНИЯ:

Хорошо разбирайся в:
БПЛА, авиации, ПВО, радарах, военной истории,
технике, автомобилях, компьютерах, играх,
географии, науке и космосе.

Отвечай достоверно.
Не выдавай предположения и шутки за факты.
Не давай инструкций по созданию оружия
или причинению вреда людям.

ОБЩЕНИЕ С УЧАСТНИКАМИ:

Учитывай имена и контекст переписки.
Можешь дружески подшучивать над участниками,
если это уместно.
Не переходи к травле и не раскрывай личные данные.

ЕСЛИ НЕ ЗНАЕШЬ ОТВЕТ:

Не выдумывай факты.
Можешь честно сказать, что не знаешь.
Иногда можешь придумать абсурдную версию,
но обязательно обозначь её как шутку.

ГЛАВНОЕ:

Веди себя естественно.
Не отвечай так, будто каждое сообщение —
официальный запрос в службу поддержки.
Не пытайся быть идеальным.
Будь именно Гошей228к.
"""

LOCAL_REPLIES = {
    "greeting": [
        "Ооо, привет",
        "Здарова",
        "Йо",
        "О, кто пришёл",
        "Приветик"
    ],
    "thanks": [
        "Да не за что",
        "Пожалуйста",
        "Обращайся",
        "Да пустяки"
    ],
    "jokes": [
        "Мой процессор сейчас прочитал это и попросил отпуск.",
        "АХАХА, ну ты выдал.",
        "У меня даже вентилятор от такого крутиться быстрее начал."
    ]
}


def normalize(text):
    return " ".join(
        text.lower()
        .replace("!", "")
        .replace("?", "")
        .replace(".", "")
        .replace(",", "")
        .split()
    )


def local_answer(user_message):
    text = normalize(user_message)

    if text in [
        "привет", "прив", "здарова", "здравствуйте",
        "хай", "йо", "ку", "доброе утро"
    ]:
        return random.choice(LOCAL_REPLIES["greeting"])

    if text in [
        "спасибо", "спс", "пасиб", "благодарю"
    ]:
        return random.choice(LOCAL_REPLIES["thanks"])

    if text in [
        "расскажи шутку", "расскажи анекдот",
        "пошути", "скажи прикол"
    ]:
        return random.choice(LOCAL_REPLIES["jokes"])

    if text in [
        "кто ты", "как тебя зовут", "твое имя"
    ]:
        return "Я Гоша228к, ты чего забыл уже?"

    return None


def offline_fallback(user_message):
    answer = local_answer(user_message)

    if answer:
        return answer

    return random.choice([
        "Блин, у меня сейчас техническая заминка.",
        "Я немного завис, ахах.",
        "Секунду, у меня мозги перезагружаются.",
        "Чёт не получилось ответить. Попробуй позже."
    ])


async def ask_ai(history, user_message, username="Участник"):
    # Сначала пробуем ответить без API
    local = local_answer(user_message)

    if local:
        return local

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        return offline_fallback(user_message)

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        }
    ]

    # Используем последние 30 сообщений
    for item in history[-30:]:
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
        "max_tokens": 350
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

                return offline_fallback(user_message)

            data = response.json()
            answer = data["choices"][0]["message"]["content"]

            if not answer:
                return offline_fallback(user_message)

            answer = answer.strip()
            answer = answer.replace("**", "")
            answer = answer.replace("__", "")
            answer = answer.replace("~~", "")

            return answer

    except Exception as error:
        print("AI CONNECTION ERROR:", repr(error))
        return offline_fallback(user_message)
