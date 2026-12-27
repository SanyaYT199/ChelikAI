
import os
import asyncio
import logging
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")

if not BOT_TOKEN:
    raise RuntimeError("Не задан BOT_TOKEN в Railway Variables")

logging.basicConfig(level=logging.INFO)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

@dp.message(F.text)
async def handle_message(message: Message):
    if message.from_user and message.from_user.is_bot:
        return

    text = message.text.strip()

    if not text:
        return

    # Пока это тестовая основа.
    # Следующим этапом подключим настоящий ИИ.
    if text.lower() in ("привет", "здравствуй", "здарова"):
        await message.answer(
            "Здравствуйте. Я Флик31к, интеллект ChelikAI."
        )

async def main():
    print("ChelikAI / Флик31к запущен.")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())

