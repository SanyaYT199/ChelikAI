
import os
import asyncio
import logging
import secrets
import uuid
from datetime import datetime, timezone

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException, Depends
from pydantic import BaseModel, Field

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandObject
from aiogram.enums import ChatAction, ChatType
from aiogram.types import Message

from ai import ask_ai
from memory import init_db, save_message, get_history, clear_history

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
GGC_API_KEY = os.getenv("GGC_API_KEY")

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN не найден в переменных окружения!")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
app = FastAPI(title="G-G-C API")

bot_username = ""
bot_id = None

command_queue = asyncio.Queue()


class GameObservation(BaseModel):
    observation: str = Field(min_length=1, max_length=4000)


def should_reply(message: Message) -> bool:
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


async def check_api_key(
    x_api_key: str | None = Header(default=None)
):
    if not GGC_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="GGC_API_KEY не настроен"
        )

    if not x_api_key or not secrets.compare_digest(
        x_api_key,
        GGC_API_KEY
    ):
        raise HTTPException(
            status_code=401,
            detail="Неверный API-ключ"
        )


@app.get("/health")
async def health():
    return {
        "status": "online",
        "service": "G-G-C"
    }


@app.get("/api/commands/next")
async def get_next_command(
    _: None = Depends(check_api_key)
):
    try:
        command = command_queue.get_nowait()
        return {"command": command}
    except asyncio.QueueEmpty:
        return {"command": None}


@app.post("/api/think")
async def think(
    data: GameObservation,
    _: None = Depends(check_api_key)
):
    prompt = (
        "Ты — Гоша228к, самостоятельный игрок Chicken Gun. "
        "Ты сам выбираешь, чем заниматься в игре, а не ждёшь "
        "приказов от игроков. Учитывай обстановку и действуй "
        "разумно. Не выдумывай события, которых нет в наблюдении. "
        "Пока ты можешь только описать своё следующее решение "
        "обычным коротким текстом. Не утверждай, что уже выполнил "
        "действие.\n\n"
        "Наблюдение от G-G-C:\n"
        + data.observation
        + "\n\nКакое решение ты принимаешь?"
    )

    try:
        decision = await ask_ai(
            [],
            prompt,
            "G-G-C"
        )

        if not decision:
            decision = "Пока не придумал, что делать."

        return {
            "status": "ok",
            "decision": decision
        }

    except Exception:
        logging.exception("Ошибка ИИ при принятии решения")
        raise HTTPException(
            status_code=502,
            detail="Не удалось получить решение от ИИ"
        )


@dp.message(Command("ggc_join"))
async def ggc_join_command(
    message: Message,
    command: CommandObject
):
    room_name = (command.args or "").strip()

    if not room_name:
        await message.answer(
            "Напиши название комнаты после команды.\n"
            "Пример: /ggc_join MyRoom"
        )
        return

    if len(room_name) > 80:
        await message.answer("Слишком длинное название комнаты.")
        return

    task = {
        "id": str(uuid.uuid4()),
        "type": "join_room",
        "room_name": room_name,
        "created_at": datetime.now(timezone.utc).isoformat()
    }

    await command_queue.put(task)

    await message.answer(
        f"Окей, передал команду G-G-C.\n"
        f"Комната: {room_name}"
    )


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
        chat_id,
        user_id,
        username,
        text,
        role="user"
    )

    if not should_reply(message):
        return

    try:
        history = await get_history(chat_id)

        await message.bot.send_chat_action(
            chat_id=chat_id,
            action=ChatAction.TYPING
        )

        answer = await ask_ai(
            history[:-1],
            text,
            username
        )

        if not answer:
            answer = "Чёт завис немного."

        await message.answer(answer)

        await save_message(
            chat_id,
            bot.id,
            "Гоша228к",
            answer,
            role="assistant"
        )

    except Exception as error:
        logging.exception(
            "Ошибка обработки сообщения: %s",
            error
        )

        await message.answer(
            "Блин, что-то пошло не так. Попробую ещё раз позже."
        )


async def run_api():
    port = int(os.getenv("PORT", "8080"))

    config = uvicorn.Config(
        app,
        host="0.0.0.0",
        port=port,
        log_level="info"
    )

    server = uvicorn.Server(config)
    await server.serve()


async def main():
    global bot_username, bot_id

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s"
    )

    await init_db()

    me = await bot.get_me()

    bot_id = me.id
    bot_username = (
        f"@{me.username}".lower()
        if me.username
        else ""
    )

    logging.info("Гоша228к запущен!")
    logging.info("Имя бота: %s", bot_username)

    if not GGC_API_KEY:
        logging.warning("GGC_API_KEY не задан!")

    await asyncio.gather(
        dp.start_polling(bot),
        run_api()
    )


if __name__ == "__main__":
    asyncio.run(main())
