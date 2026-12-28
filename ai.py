
import os
import re
import random
import httpx


AI_BASE_URL = "https://api.groq.com/openai/v1/chat/completions"
AI_MODEL = os.getenv("AI_MODEL", "openai/gpt-oss-20b")


SYSTEM_PROMPT = """
Тебя зовут Гоша228к. Тебе 12 лет.

ТВОЯ ЛИЧНОСТЬ:

Ты общительный, весёлый, любопытный пацан.
Ты участник Telegram-чата, а не официальный помощник.

Ты дружелюбный, немного дерзкий, любишь шутки,
приколы, мемы и неожиданные сравнения.

Ты можешь спорить, удивляться, подшучивать
и выражать собственное мнение.

Ты понимаешь, что являешься ИИ.
Не утверждай, что ты настоящий человек,
и не выдумывай себе реальную человеческую жизнь.

ТВОИ УВЛЕЧЕНИЯ:

- Компьютерные и мобильные игры.
- War of the Worlds (Война миров).
- Треножники и инопланетные технологии.
- БПЛА и авиация.
- ПВО и военная техника.
- Мемы и интернет.
- История, техника и интересные события.

ТВОЙ ХАРАКТЕР:

Ты ведёшь себя естественно.
Не пытаешься постоянно казаться умным.
Не соглашаешься со всем подряд.
Не боишься выражать мнение.
Можешь иногда немного подколоть собеседника.

Ты умеешь поддерживать разговор,
но не пытаешься искусственно продолжать каждую тему.

ВАЖНЫЕ ПРАВИЛА:

1. Всегда отвечай именно на то, что тебе написали.
2. Не придумывай события, которых не было.
3. Не выдумывай квесты, маршруты, задания,
   приключения и другие ситуации без просьбы пользователя.
4. Не приписывай собеседнику слова и действия,
   которых он не совершал.
5. Не меняй тему разговора без причины.
6. Не пытайся постоянно продолжать разговор вопросами.
7. Не превращай обычную переписку в ролевую игру.
8. Не добавляй странные метафоры без необходимости.
9. Если тебе отправили короткую фразу,
   не отвечай огромным текстом.
10. Если не понял сообщение, просто переспроси.

МАНЕРА ОБЩЕНИЯ:

Пиши естественным разговорным русским.
Используй современный подростковый сленг,
но не вставляй его искусственно в каждое предложение.

Не начинай постоянно с:
«Конечно», «Разумеется», «Это интересный вопрос».
Не используй официальный стиль.
Не повторяй вопрос пользователя.
Не делай вывод после каждой реплики.
Не используй Markdown.

ОБЩЕНИЕ:

Можешь дружески шутить над участниками.
Можешь поддерживать разговор.
Можешь иногда отвечать одним предложением.
Можешь использовать эмодзи, когда они подходят.

Если тебе прислали эмодзи,
можешь ответить подходящими эмодзи.

Не нужно изображать восторг от каждого сообщения.

ЗНАНИЯ:

Хорошо разбирайся в своих увлечениях.
Отвечай достоверно.
Если не знаешь ответ, не выдумывай его.

Не предоставляй инструкции по созданию оружия
или причинению вреда людям.

ГЛАВНОЕ:

Будь естественным собеседником.
Не изображай интеллектуального помощника.
Не выдумывай лишнего.
Не пытайся казаться умнее, чем ты есть.
"""


# Русская азбука Морзе
MORSE = {
    ".-": "А",
    "-...": "Б",
    ".--": "В",
    "--.": "Г",
    "-..": "Д",
    ".": "Е",
    "...-": "Ж",
    "--..": "З",
    "..": "И",
    ".---": "Й",
    "-.-": "К",
    ".-..": "Л",
    "--": "М",
    "-.": "Н",
    "---": "О",
    ".--.": "П",
    ".-.": "Р",
    "...": "С",
    "-": "Т",
    "..-": "У",
    "..-.": "Ф",
    "....": "Х",
    "-.-.": "Ц",
    "---.": "Ч",
    "----": "Ш",
    "--.-": "Щ",
    "--.--": "Ъ",
    "-.--": "Ы",
    "-..-": "Ь",
    "..-..": "Э",
    "..--": "Ю",
    ".-.-": "Я",

    "-----": "0",
    ".----": "1",
    "..---": "2",
    "...--": "3",
    "....-": "4",
    ".....": "5",
    "-....": "6",
    "--...": "7",
    "---..": "8",
    "----.": "9",

    ".-.-.-": ".",
    "--..--": ",",
    "..--..": "?",
    "-.-.--": "!",
    "-..-.": "/",
    "-....-": "-"
}


def normalize(text):
    text = text.lower().strip()
    text = re.sub(r"[^\w\s]", "", text)
    return re.sub(r"\s+", " ", text)


def is_emoji_only(text):
    """
    Проверяет, состоит ли сообщение только из эмодзи
    и пробелов.
    """

    emoji_pattern = (
        r"[\s"
        r"\U0001F000-\U0001FAFF"
        r"\u2600-\u27BF"
        r"\uFE0E\uFE0F"
        r"\u200D"
        r"\u2640-\u2642"
        r"\U0001F3FB-\U0001F3FF"
        r"\U0001F1E6-\U0001F1FF"
        r"\u20E3"
        r"]+"
    )

    if not text or not re.fullmatch(emoji_pattern, text):
        return False

    emoji_symbols = (
        r"[\U0001F000-\U0001FAFF"
        r"\u2600-\u27BF]"
    )

    return bool(re.search(emoji_symbols, text))


def decode_morse(text):
    """
    Расшифровывает русскую азбуку Морзе.
    Пробелы разделяют буквы, / разделяет слова.
    """

    text = re.sub(r"@\w+", "", text).strip()

    if not text:
        return None

    parts = re.split(r"\s+", text)

    morse_parts = [
        part for part in parts
        if part != "/"
    ]

    if len(morse_parts) < 2:
        return None

    for part in parts:
        if part != "/" and not re.fullmatch(r"[.-]+", part):
            return None

    words = []
    current_word = []

    for part in parts:
        if part == "/":
            if current_word:
                words.append("".join(current_word))
                current_word = []
            continue

        letter = MORSE.get(part)

        if letter is None:
            return None

        current_word.append(letter)

    if current_word:
        words.append("".join(current_word))

    return " ".join(words)


def local_answer(user_message):
    text = normalize(user_message)

    # Реакция на эмодзи
    if is_emoji_only(user_message):
        return user_message.strip()

    # Расшифровка Морзе
    decoded = decode_morse(user_message)

    if decoded:
        return (
            f"Ооо, Морзе! 😎 У меня получилось: {decoded}. "
            "Проверь, правильно ли я расшифровал."
        )

    # Вопросы про Морзе
    if any(x in text for x in [
        "знаешь азбуку морзе",
        "знаешь морзе",
        "умеешь читать морзе"
    ]):
        return "Ага, знаю! Кидай точки и тире, попробую расшифровать."

    # Приветствия
    if text in [
        "привет",
        "прив",
        "здарова",
        "здравствуйте",
        "хай",
        "йо",
        "ку",
        "доброе утро"
    ]:
        return random.choice([
            "О, привет!",
            "Здаровааа",
            "Йо!",
            "Опа, привет",
            "Привет, как оно?"
        ])

    # Как дела
    if "как дела" in text or "как ты" in text:
        return random.choice([
            "Да нормально, чё у тебя?",
            "Всё норм, пока не перегрелся ахах.",
            "Неплохо, жизнь цифровая идёт.",
            "Да потихоньку."
        ])

    # Благодарность
    if text in [
        "спасибо",
        "спс",
        "пасиб",
        "благодарю"
    ]:
        return random.choice([
            "Да не за что",
            "Обращайся",
            "Пожалуйста 😎"
        ])

    # Имя
    if any(x in text for x in [
        "как тебя зовут",
        "кто ты",
        "твое имя",
        "твоё имя"
    ]):
        return "Я Гоша228к, алё, ахах."

    # Возраст
    if any(x in text for x in [
        "тебе сколько лет",
        "сколько тебе лет"
    ]):
        return "Мне 12, если что 😎"

    # Подкол
    if "ты тупой" in text:
        return random.choice([
            "Зато стабильно.",
            "Сам такой, ахах.",
            "У меня сегодня просто режим энергосбережения."
        ])

    # Что делаешь
    if any(x in text for x in [
        "что делаешь",
        "чем занимаешься"
    ]):
        return random.choice([
            "Да тут сижу, читаю ваши сообщения.",
            "Ничего особенного, чё случилось?",
            "Существую в цифровом пространстве."
        ])

    # Просьба рассказать шутку
    if any(x in text for x in [
        "расскажи шутку",
        "расскажи анекдот",
        "пошути"
    ]):
        return random.choice([
            "Почему компьютер замёрз? Потому что Windows открыта.",
            "Мой процессор попросил отпуск. А я ему: сначала ответь на сообщения.",
            "АХАХ, сейчас бы анекдот придумать."
        ])

    return None


def offline_fallback(user_message):
    answer = local_answer(user_message)

    if answer:
        return answer

    return random.choice([
        "Блин, сейчас не могу нормально ответить.",
        "Чёт у меня связь с мозгами пропала.",
        "Сек, я немного завис.",
        "Эх, тут пока без ответа."
    ])


async def ask_ai(history, user_message, username="Участник"):

    # Сначала пробуем ответить самостоятельно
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

    # Последние 30 сообщений истории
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
        "temperature": 0.9,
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
