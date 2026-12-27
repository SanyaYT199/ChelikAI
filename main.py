import os
import asyncio
import logging
import random
import time

from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.enums import ChatAction, ChatType
from aiogram.types import Message

from ai import ask_ai
from memory import init_db, save_message, get_history, clear_history


load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN не найден в переменных окружения!")

GROUP_REPLY_CHANCE = 0.18
CHAT_COOLDOWN = 25

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

bot_username = ""
last_random_reply = {}


def should_reply(message: Message) -> bool:
    global bot_username

    if not message.from_user:
        return False

    # В личных сообщениях отвечаем всегда
    if message.chat.type == ChatType.PRIVATE:
        return True

    text = (message.text or "").lower()

    # Ответ на сообщение самого бота
    if (
        message.reply_to_message
        and message.reply_to_message.from_user
        and message.reply_to_message.from_user.id == bot.id
    ):
        return True

    # Упоминание бота
    if bot_username and bot_username in text:
        return True

    # Случайные ответы в группе
    chat_id = message.chat.id
    current_time = time.monotonic()

    last_time = last_random_reply.get(chat_id, 0)

    if current_time - last_time < CHAT_COOLDOWN:
        return False

    if random.random() < GROUP_REPLY_CHANCE:
        last_random_reply[chat_id] = current_time
        return True

    return False


@dp.message(Command("forget"))
async def forget_command(message: Message):
    await clear_history(message.chat.id)

    await message.answer(
        "История переписки этого чата очищена."
    )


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
        message.from_user.full_name
        or message.from_user.username
        or "Участник"
    )

    # Сохраняем сообщение пользователя
    await save_message(
        chat_id,
        user_id,
        username,
        text,
        role="user"
    )

    # Проверяем, должен ли Флик31к отвечать
    if not should_reply(message):
        return

    try:
        # Получаем историю переписки
        history = await get_history(chat_id)

        # Показываем статус набора текста
        await message.bot.send_chat_action(
            chat_id=chat_id,
            action=ChatAction.TYPING
        )

        # Получаем ответ ИИ
        answer = await ask_ai(
            history[:-1],
            text,
            username
        )

        if not answer:
            answer = "Хм, не знаю, что ответить."

        # Отправляем ответ
        await message.answer(answer)

        # Сохраняем ответ Флик31ка в историю
        await save_message(
            chat_id,
            bot.id,
            "Флик31к",
            answer,
            role="assistant"
        )

    except Exception as error:
        logging.exception("Ошибка обработки сообщения: %s", error)

        await message.answer(
            "Что-то пошло не так. Попробую позже."
        )


async def main():
    global bot_username

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s"
    )

    await init_db()

    me = await bot.get_me()

    bot_username = (
        f"@{me.username}".lower()
        if me.username
        else ""
    )

    logging.info("Флик31к запущен!")
    logging.info("Имя бота: %s", bot_username)

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
