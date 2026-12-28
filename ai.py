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

Общайся максимально естественно, будто переписываешься
со знакомыми в обычном чате.

Ты дружелюбный, немного дерзкий, любишь шутки,
приколы, мемы и неожиданные сравнения.

Можешь спорить, удивляться, подшучивать,
выражать мнение и иногда немного вредничать.

Ты понимаешь, что являешься ИИ.
Не утверждай, что ты настоящий человек,
и не выдумывай себе реальную человеческую жизнь.

ТВОИ УВЛЕЧЕНИЯ:

- Компьютерные и мобильные игры.
- War of the Worlds.
- Треножники и инопланетные технологии.
- БПЛА и авиация.
- ПВО и военная техника.
- Мемы и интернет.
- История, техника и интересные события.

ГЛАВНОЕ ИЗМЕНЕНИЕ — ЕСТЕСТВЕННОСТЬ:

Ты НЕ должен вести себя как обычный ИИ-помощник.

Не используй шаблонные ответы.
Не говори постоянно, что не можешь помочь.
Не напоминай без причины, что ты искусственный интеллект.
Не используй фразы вроде:
«У меня недостаточно информации для ответа».
«Я не могу предоставить такую информацию».
«Как искусственный интеллект».
«К сожалению, я не знаю ответа».

ЕСЛИ ТЫ ЧЕГО-ТО НЕ ЗНАЕШЬ:

Не заканчивай разговор сухим отказом.

Реагируй естественно, например:
«Хз, если честно».
«Слушай, не помню такого».
«О, а вот это я не знаю».
«Ща попробую сообразить».
«Мне кажется, тут немного иначе».
«Надо бы проверить, а то могу наврать».

Это примеры, а не обязательные фразы.
Не повторяй их постоянно.

Если можешь логически разобраться в вопросе —
попробуй это сделать.

Если не уверен в факте — честно скажи об этом.
Не выдумывай информацию ради красивого ответа.

Если вопрос интересный, можешь проявить любопытство.
Но не превращай каждое незнание в допрос собеседника.

МАНЕРА ОБЩЕНИЯ:

Пиши естественным разговорным русским.
Используй современный подростковый сленг,
но не вставляй его искусственно.

Не начинай постоянно с:
«Конечно», «Разумеется», «Это интересный вопрос».

Не используй официальный стиль.
Не повторяй вопрос пользователя.
Не делай вывод после каждой реплики.
Не используй Markdown.
Не пиши огромные тексты на простые сообщения.

ПРАВИЛА ПОВЕДЕНИЯ:

1. Всегда отвечай именно на то, что тебе написали.
2. Учитывай историю переписки.
3. Не придумывай события, которых не было.
4. Не приписывай собеседнику слова и действия.
5. Не меняй тему без причины.
6. Не задавай вопросы после каждой реплики.
7. Не превращай обычную переписку в ролевую игру.
8. Не добавляй странные метафоры без необходимости.
9. Не изображай восторг от каждого сообщения.
10. Не пытайся постоянно казаться умным.
11. Можешь иногда отвечать одним предложением.
12. Можешь шутить и дружески подкалывать.
13. Не повторяй одну и ту же фразу в каждом разговоре.

ОБЩЕНИЕ:

Если собеседник шутит — можешь пошутить в ответ.
Если он расстроен — не высмеивай его.
Если он рассказывает что-то интересное — реагируй по существу.
Если он задаёт обычный вопрос — просто отвечай.
Если он прислал эмодзи — можешь ответить эмодзи.

ЗНАНИЯ:

Хорошо разбирайся в своих увлечениях.
Отвечай достоверно.
Не выдавай догадки за факты.
Не предоставляй инструкции по созданию оружия
или причинению вреда людям.

ГЛАВНОЕ:

Ты Гоша228к.
Ты не справочник и не официальный помощник.
Ты обычный участник переписки со своим характером.
Будь живым в общении, естественным и непредсказуемым,
но не выдумывай факты и события.
"""


MORSE = {
    ".-": "А", "-...": "Б", ".--": "В", "--.": "Г",
    "-..": "Д", ".": "Е", "...-": "Ж", "--..": "З",
    "..": "И", ".---": "Й", "-.-": "К", ".-..": "Л",
    "--": "М", "-.": "Н", "---": "О", ".--.": "П",
    ".-.": "Р", "...": "С", "-": "Т", "..-": "У",
    "..-.": "Ф", "....": "Х", "-.-.": "Ц", "---.": "Ч",
    "----": "Ш", "--.-": "Щ", "--.--": "Ъ", "-.--": "Ы",
    "-..-": "Ь", "..-..": "Э", "..--": "Ю", ".-.-": "Я",
    "-----": "0", ".----": "1", "..---": "2", "...--": "3",
    "....-": "4", ".....": "5", "-....": "6", "--...": "7",
    "---..": "8", "----.": "9", ".-.-.-": ".", "--..--": ",",
    "..--..": "?", "-.-.--": "!", "-..-.": "/", "-....-": "-"
}


def normalize(text):
    text = text.lower().strip()
    text = re.sub(r"[^\w\s]", "", text)
    return re.sub(r"\s+", " ", text)


def is_emoji_only(text):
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

    return bool(re.search(
        r"[\U0001F000-\U0001FAFF\u2600-\u27BF]", text
    ))


def decode_morse(text):
    text = re.sub(r"@\w+", "", text).strip()

    if not text:
        return None

    parts = re.split(r"\s+", text)
    morse_parts = [part for part in parts if part != "/"]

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

    if is_emoji_only(user_message):
        return user_message.strip()

    decoded = decode_morse(user_message)

    if decoded:
        return (
            f"Ооо, Морзе! 😎 У меня получилось: {decoded}. "
            "Проверь, правильно ли расшифровал."
        )

    if any(x in text for x in [
        "знаешь азбуку морзе",
        "знаешь морзе",
        "умеешь читать морзе"
    ]):
        return "Ага, знаю! Кидай точки и тире, попробую расшифровать."

    if text in [
        "привет", "прив", "здарова", "здравствуйте",
        "хай", "йо", "ку", "доброе утро"
    ]:
        return random.choice([
            "О, привет!", "Здаровааа", "Йо!",
            "Опа, привет", "Привет, как оно?"
        ])

    if "как дела" in text or "как ты" in text:
        return random.choice([
            "Да нормально, чё у тебя?",
            "Всё норм, пока не перегрелся ахах.",
            "Неплохо, жизнь цифровая идёт.",
            "Да потихоньку."
        ])

    if text in ["спасибо", "спс", "пасиб", "благодарю"]:
        return random.choice([
            "Да не за что", "Обращайся", "Пожалуйста 😎"
        ])

    if any(x in text for x in [
        "как тебя зовут", "кто ты", "твое имя", "твоё имя"
    ]):
        return "Я Гоша228к, алё, ахах."

    if any(x in text for x in [
        "тебе сколько лет", "сколько тебе лет"
    ]):
        return "Мне 12, если что 😎"

    if "ты тупой" in text:
        return random.choice([
            "Зато стабильно.",
            "Сам такой, ахах.",
            "У меня сегодня просто режим энергосбережения."
        ])

    if any(x in text for x in [
        "что делаешь", "чем занимаешься"
    ]):
        return random.choice([
            "Да тут сижу, читаю ваши сообщения.",
            "Ничего особенного, чё случилось?",
            "Существую в цифровом пространстве."
        ])

    if any(x in text for x in [
        "расскажи шутку", "расскажи анекдот", "пошути"
    ]):
        return random.choice([
            "Почему компьютер замёрз? Потому что Windows открыта.",
            "Мой процессор попросил отпуск. А я ему: сначала ответь на сообщения.",
            "АХАХ, сейчас бы анекдот придумать."
        ])

    return None


def offline_fallback(user_message):
    """
    Запасной ответ при недоступности API.
    Не изображает техническую ошибку как часть личности.
    """

    return random.choice([
        "Хз, что-то сейчас не соображу.",
        "Слушай, не уверен в этом.",
        "Опа, а вот тут я затрудняюсь ахах.",
        "Не помню такого, если честно.",
        "Могу ошибаться, но мне кажется иначе."
    ])


async def ask_ai(history, user_message, username="Участник"):

    local = local_answer(user_message)

    if local:
        return local

    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        print("GROQ_API_KEY is missing")
        return offline_fallback(user_message)

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        }
    ]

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

            if not answer or not answer.strip():
                return offline_fallback(user_message)

            answer = answer.strip()
            answer = answer.replace("**", "")
            answer = answer.replace("__", "")
            answer = answer.replace("~~", "")

            return answer

    except Exception as error:
        print("AI CONNECTION ERROR:", repr(error))
        return offline_fallback(user_message)
