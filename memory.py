
import os
import aiosqlite

DB_NAME = os.getenv("DATABASE_PATH", "chelikai.db")
MAX_MESSAGES = 60


async def init_db():
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                username TEXT,
                message TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Добавляем роль сообщения в старую базу,
        # если её ещё нет.
        cursor = await db.execute("PRAGMA table_info(messages)")
        columns = [row[1] for row in await cursor.fetchall()]

        if "role" not in columns:
            await db.execute("""
                ALTER TABLE messages
                ADD COLUMN role TEXT DEFAULT 'user'
            """)

        await db.execute("""
            CREATE INDEX IF NOT EXISTS idx_chat_messages
            ON messages(chat_id, id)
        """)

        await db.commit()


async def save_message(
    chat_id,
    user_id,
    username,
    message,
    role=None
):
    if role is None:
        role = "assistant" if username == "Флик31к" else "user"

    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
            INSERT INTO messages
            (chat_id, user_id, username, message, role)
            VALUES (?, ?, ?, ?, ?)
        """, (
            chat_id,
            user_id,
            username,
            message,
            role
        ))

        await db.execute("""
            DELETE FROM messages
            WHERE chat_id = ?
            AND id NOT IN (
                SELECT id FROM messages
                WHERE chat_id = ?
                ORDER BY id DESC
                LIMIT ?
            )
        """, (chat_id, chat_id, MAX_MESSAGES))

        await db.commit()


async def get_history(chat_id):
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute("""
            SELECT username, message, role, user_id
            FROM messages
            WHERE chat_id = ?
            ORDER BY id DESC
            LIMIT ?
        """, (chat_id, MAX_MESSAGES))

        rows = await cursor.fetchall()

    history = []

    for username, message, role, user_id in reversed(rows):
        if username == "Флик31к":
            role = "assistant"
        else:
            role = "user"

        history.append({
            "username": username or "Участник",
            "message": message,
            "role": role,
            "user_id": user_id
        })

    return history


async def clear_history(chat_id):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "DELETE FROM messages WHERE chat_id = ?",
            (chat_id,)
        )
        await db.commit()
