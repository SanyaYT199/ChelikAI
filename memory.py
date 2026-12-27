import aiosqlite

DB_NAME = "chelikai.db"
MAX_MESSAGES = 30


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
        await db.commit()


async def save_message(chat_id, user_id, username, message):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute("""
            INSERT INTO messages
            (chat_id, user_id, username, message)
            VALUES (?, ?, ?, ?)
        """, (chat_id, user_id, username, message))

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
            SELECT username, message
            FROM messages
            WHERE chat_id = ?
            ORDER BY id DESC
            LIMIT ?
        """, (chat_id, MAX_MESSAGES))

        rows = await cursor.fetchall()

    return [
        {"username": username, "message": message}
        for username, message in reversed(rows)
    ]


async def clear_history(chat_id):
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "DELETE FROM messages WHERE chat_id = ?",
            (chat_id,)
        )
        await db.commit()
