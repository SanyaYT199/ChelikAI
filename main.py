
import os
import asyncio
import logging

import uvicorn
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.enums import ChatAction, ChatType
from aiogram.types import Message

from ai import ask_ai
from game_api import app as game_api_app
from memory import init_db, save_message, get_history, clear_history

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN не найден в переменных окружения!")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

bot_username = ""
bot_id = None


def should_reply(message: Message) -> bool:
    global bot_username, bot_id

    if not message.from_user:
        return False

    if message.chat.type == ChatType.PRIVATE:
        return True

    text = (message.text or "").lower()

    if (
        message.reply_to_message
        and message.reply_to_message.from_user
        and message.reply_to_message.from_user.id == bot_id
    ):
        return True

    if bot_username and bot_username in text:
        return True

    if message.entities:
        for entity in message.entities:
            if entity.type == "text_mention":
                if entity.user and entity.user.id == bot_id:
                    return True

    return False


@dp.message(Command("forget"))
async def forget_command(message: Message):
    await clear_history(message.chat.id)
    await message.answer("История переписки этого чата очищена.")


@dp.message(F.text)
async def handle_message(message: Message):
    if not message.from_user or message.from_user.is_bot:
        return

    text = (message.text or "").strip()

    if not text or text.startswith("/"):
        return

    chat_id = message.chat.id
    user_id = message.from_user.id

    username = (
        message.from_user.full_name
        or message.from_user.username
        or "Участник"
    )

    await save_message(
        chat_id, user_id, username, text, role="user"
    )

    if not should_reply(message):
        return

    try:
        history = await get_history(chat_id)

        await message.bot.send_chat_action(
            chat_id=chat_id,
            action=ChatAction.TYPING
        )

        answer = await ask_ai(history[:-1], text, username)

        if not answer:
            answer = "Чёт завис немного."

        await message.answer(answer)

        await save_message(
            chat_id, bot.id, "Гоша228к",
            answer, role="assistant"
        )

    except Exception as error:
        logging.exception("Ошибка обработки сообщения: %s", error)
        await message.answer(
            "Блин, что-то пошло не так. Попробую ещё раз позже."
        )


async def main():
    global bot_username, bot_id

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s"
    )

    await init_db()

    me = await bot.get_me()
    bot_id = me.id
    bot_username = f"@{me.username}".lower() if me.username else ""

    port = int(os.getenv("PORT", "8000"))

    server = uvicorn.Server(
        uvicorn.Config(
            game_api_app,
            host="0.0.0.0",
            port=port,
            log_level="info"
        )
    )

    api_task = asyncio.create_task(server.serve())

    logging.info("Гоша228к запущен!")
    logging.info("Имя бота: %s", bot_username)
    logging.info("Game API запущен на порту %s", port)

    try:
        await dp.start_polling(bot)
    finally:
        server.should_exit = True
        await api_task


if __name__ == "__main__":
    asyncio.run(main())
