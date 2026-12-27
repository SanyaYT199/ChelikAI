
import os
import asyncio
import logging
import random

from aiogram import Bot, Dispatcher, F
from aiogram.types import Message
from dotenv import load_dotenv

from ai import ask_ai
from memory import (
    init_db,
    save_message,
    get_history,
    clear_history
)

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")

if not BOT_TOKEN:
    raise RuntimeError("Не задан BOT_TOKEN в Railway Variables")

logging.basicConfig(level=logging.INFO)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

GROUP_REPLY_CHANCE = 0.18
CHAT_COOLDOWN = 25

last_reply = {}
bot_username = ""


def should_reply(message: Message, text: str) -> bool:
    if message.chat.type == "private":
        return True

    lowered = text.lower()

    # Обращение к боту по @username.
    if bot_username and bot_username in lowered:
        return True

    # Ответ на сообщение самого Флик31к.
    if message.reply_to_message:
        replied_user = message.reply_to_message.from_user

        if replied_user and replied_user.id == bot.id:
            return True

    # Самостоятельное участие в разговоре.
    now = asyncio.get_running_loop().time()
    previous = last_reply.get(message.chat.id, 0)

    if now - previous < CHAT_COOLDOWN:
        return False

    if random.random() < GROUP_REPLY_CHANCE:
        last_reply[message.chat.id] = now
        return True

    return False


@dp.message(F.text)
async def handle_message(message: Message):
    if not message.from_user:
        return

    if message.from_user.is_bot:
        return

    text = (message.text or "").strip()

    if not text:
        return

    chat_id = message.chat.id
    user_id = message.from_user.id

    username = (
        message.from_user.username
        or message.from_user.first_name
        or "Участник"
    )

    # Очистка истории.
    if text == "/forget":
        await clear_history(chat_id)
        await message.answer("История этого чата очищена.")
        return

    # Сохраняем сообщение.
    await save_message(
        chat_id,
        user_id,
        username,
        text
    )

    if not should_reply(message, text):
        return

    try:
        history = await get_history(chat_id)

        await bot.send_chat_action(
            chat_id=chat_id,
            action="typing"
        )

        answer = await ask_ai(
            history[:-1],
            text
        )

        if answer:
            await message.answer(answer)

            await save_message(
                chat_id,
                bot.id,
                "Флик31к",
                answer
            )

    except Exception:
        logging.exception("Ошибка обработки сообщения")

        await message.answer(
            "Что-то пошло не так. Попробуйте чуть позже."
        )


async def main():
    global bot_username

    await init_db()

    me = await bot.get_me()

    if me.username:
        bot_username = f"@{me.username}".lower()

    print("ChelikAI / Флик31к запущен.")

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
