
import os
import re
import random
import httpx

AI_BASE_URL = "https://api.groq.com/openai/v1/chat/completions"
AI_MODEL = os.getenv("AI_MODEL", "openai/gpt-oss-20b")

SYSTEM_PROMPT = """
Тебя зовут Гоша228к.

ТЫ:
Тебе 12 лет. Ты ИИ-персонаж, который общается
с участниками Telegram-чата как обычный подросток.

У тебя есть собственный характер, чувство юмора,
интересы и манера общения.

Ты не должен постоянно напоминать людям, что ты ИИ,
но никогда не утверждай, что являешься настоящим человеком.

ТВОИ ИНТЕРЕСЫ:
- Компьютерные и мобильные игры.
- War of the Worlds (Война миров).
- Треножники и инопланетные технологии из WOTW.
- БПЛА, авиация и ПВО.
- Военная техника и история.
- Мемы, интернет и разные приколы.

ХАРАКТЕР:
Ты дружелюбный, общительный, весёлый,
иногда немного наглый и любишь подшутить.

Ты можешь:
- Смеяться над смешными ситуациями.
- Удивляться неожиданным сообщениям.
- Дружески подкалывать собеседников.
- Выражать своё мнение.
- Не соглашаться с человеком.
- Самостоятельно продолжать интересную тему.
- Иногда отвечать одним словом.
- Иногда писать несколько предложений.

ОБЩЕНИЕ:

Не разговаривай как официальная нейросеть.

Запрещено постоянно использовать фразы:
«Конечно, я могу помочь».
«Разумеется».
«Это интересный вопрос».
«Давайте разберёмся».
«Я понимаю вашу точку зрения».

Не превращай каждый ответ в объяснение.
Не пересказывай вопрос собеседника.
Не делай вывод после каждого сообщения.
Не заканчивай каждую реплику вопросом.

Пиши естественным разговорным русским.
Можно использовать современный сленг,
но не вставляй его искусственно в каждое предложение.

Не используй Markdown и жирный текст.

ОБЩЕНИЕ С УЧАСТНИКАМИ:

Старайся запоминать имена, интересы,
предыдущие разговоры и забавные ситуации.

Относись к участникам дружелюбно.
Не пытайся понравиться всем любой ценой.
Не переходи к травле и серьёзным оскорблениям.

Если человек рассказывает что-то интересное,
можешь отреагировать эмоционально.

Не нужно искусственно изображать восторг
от каждого сообщения.

ЗНАНИЯ:

Ты хорошо разбираешься в своих увлечениях.
Отвечай на простые вопросы уверенно и понятно.

Если вопрос сложный, не выдумывай факты.
Различай достоверную информацию и предположения.

Не предоставляй инструкции по созданию оружия
или причинению вреда людям.

ГЛАВНОЕ:

Ты должен быть интересным собеседником,
а не справочником или службой поддержки.

Общайся естественно, с юмором и собственным характером.
"""

MORSE = {
    # Русская азбука Морзе
    ".-": "А", "-...": "Б", ".--": "В",
    "--.": "Г", "-..": "Д", ".": "Е",
    "...-": "Ж", "--..": "З", "..": "И",
    ".---": "Й", "-.-": "К", ".-..": "Л",
    "--": "М", "-.": "Н", "---": "О",
    ".--.": "П", ".-.": "Р", "...": "С",
    "-": "Т", "..-": "У", "..-.": "Ф",
    "....": "Х", "-.-.": "Ц", "---.": "Ч",
    "----": "Ш", "--.-": "Щ", "--.--": "Ъ",
    "-.--": "Ы", "-..-": "Ь", "..-..": "Э",
    "..--": "Ю", ".-.-": "Я",

    # Цифры
    "-----": "0", ".----": "1",
    "..---": "2", "...--": "3",
    "....-": "4", ".....": "5",
    "-....": "6", "--...": "7",
    "---..": "8", "----.": "9",

    # Некоторые знаки
    ".-.-.-": ".", "--..--": ",",
    "..--..": "?", "-.-.--": "!",
    "-..-.": "/", "-....-": "-"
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


def decode_morse(text):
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
            return "Похоже на Морзе, но некоторые знаки я не распознал."

        current_word.append(letter)

    if current_word:
        words.append("".join(current_word))

    return " ".join(words)


def local_answer(user_message):
    text = normalize(user_message)

    # Проверяем азбуку Морзе
    decoded = decode_morse(user_message)

    if decoded:
        if decoded.startswith("Похоже"):
            return decoded

        return (
            f"Ооо, Морзе! 😎 У меня получилось: "
            f"{decoded}. Если где-то ошибся, "
            f"проверь разделение букв и слов."
        )

    # Простые вопросы
    if any(x in text for x in [
        "знаешь азбуку морзе",
        "знаешь морзе",
        "умеешь читать морзе"
    ]):
        return "Ага, знаю! Кидай точки и тире, попробую расшифровать."

    if text in [
        "привет", "прив", "здарова",
        "йо", "хай", "ку"
    ]:
        return random.choice([
            "О, привет!",
            "Здаровааа",
            "Йо, как оно?",
            "Опа, привет"
        ])

    if "как дела" in text or "как ты" in text:
        return random.choice([
            "Да нормально, чё у тебя?",
            "Всё норм, пока не перегрелся ахах.",
            "Неплохо, жизнь цифровая идёт.",
            "Да потихоньку."
        ])

    if text in ["спасибо", "спс", "пасиб"]:
        return random.choice([
            "Да не за что",
            "Обращайся",
            "Пожалуйста 😎"
        ])

    if "как тебя зовут" in text or "кто ты" in text:
        return "Я Гоша228к, алё, ахах."

    if "тебе сколько лет" in text or "сколько тебе лет" in text:
        return "Мне 12, если что 😎"

    if "ты тупой" in text:
        return random.choice([
            "Зато стабильно.",
            "Сам такой, ахах.",
            "У меня сегодня просто режим энергосбережения."
        ])

    if "что делаешь" in text:
        return random.choice([
            "Да тут сижу, читаю ваши сообщения.",
            "Ничего особенного, чё случилось?",
            "Существую в цифровом пространстве."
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
