import aiosqlite
import uuid
import datetime
from typing import Optional, List, Dict, Any

from bot.config import DB_PATH

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                user_id INTEGER UNIQUE NOT NULL,
                username TEXT,
                balance INTEGER DEFAULT 0,
                referral_id INTEGER,
                sub_end_date TIMESTAMP,
                trial_used BOOLEAN DEFAULT 0,
                sub_uuid TEXT UNIQUE NOT NULL
            )
        ''')

        await db.execute('''
            CREATE TABLE IF NOT EXISTS tariffs (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                duration_days INTEGER NOT NULL,
                price INTEGER NOT NULL
            )
        ''')

        await db.execute('''
            CREATE TABLE IF NOT EXISTS promo_codes (
                id INTEGER PRIMARY KEY,
                code TEXT UNIQUE NOT NULL,
                discount_percent INTEGER NOT NULL,
                max_uses INTEGER DEFAULT 1,
                uses INTEGER DEFAULT 0
            )
        ''')

        # Populate initial tariffs if empty
        async with db.execute('SELECT COUNT(*) FROM tariffs') as cursor:
            count = (await cursor.fetchone())[0]
            if count == 0:
                tariffs = [
                    ('1 месяц', 30, 200),
                    ('3 месяца', 90, 500),
                    ('6 месяцев', 180, 800),
                    ('1 год', 365, 1500)
                ]
                await db.executemany(
                    'INSERT INTO tariffs (name, duration_days, price) VALUES (?, ?, ?)',
                    tariffs
                )

        await db.commit()

async def get_user(user_id: int) -> Optional[Dict[str, Any]]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute('SELECT * FROM users WHERE user_id = ?', (user_id,)) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None

async def add_user(user_id: int, username: str, referral_id: Optional[int] = None) -> str:
    sub_uuid = str(uuid.uuid4())
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            'INSERT INTO users (user_id, username, referral_id, sub_uuid) VALUES (?, ?, ?, ?)',
            (user_id, username, referral_id, sub_uuid)
        )
        if referral_id:
            # Reward referral
            await db.execute('UPDATE users SET balance = balance + 50 WHERE user_id = ?', (referral_id,))
        await db.commit()
    return sub_uuid

async def update_balance(user_id: int, amount: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute('UPDATE users SET balance = balance + ? WHERE user_id = ?', (amount, user_id))
        await db.commit()

async def add_subscription(user_id: int, days: int):
    async with aiosqlite.connect(DB_PATH) as db:
        # Get current sub_end_date
        async with db.execute('SELECT sub_end_date FROM users WHERE user_id = ?', (user_id,)) as cursor:
            row = await cursor.fetchone()
            current_end = row[0] if row and row[0] else None

        now = datetime.datetime.now()
        if current_end:
            # Try parsing
            if isinstance(current_end, str):
                try:
                    current_end = datetime.datetime.fromisoformat(current_end)
                except ValueError:
                    current_end = now
            if current_end < now:
                current_end = now
        else:
            current_end = now

        new_end = current_end + datetime.timedelta(days=days)
        await db.execute('UPDATE users SET sub_end_date = ? WHERE user_id = ?', (new_end.isoformat(), user_id))
        await db.commit()

async def use_trial(user_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute('UPDATE users SET trial_used = 1 WHERE user_id = ?', (user_id,))
        await db.commit()

async def get_tariffs() -> List[Dict[str, Any]]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute('SELECT * FROM tariffs') as cursor:
            rows = await cursor.fetchall()
            return [dict(r) for r in rows]

async def check_promo(code: str) -> Optional[Dict[str, Any]]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute('SELECT * FROM promo_codes WHERE code = ? AND uses < max_uses', (code,)) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None

async def use_promo(code: str):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute('UPDATE promo_codes SET uses = uses + 1 WHERE code = ?', (code,))
        await db.commit()

async def add_promo(code: str, discount: int, max_uses: int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            'INSERT INTO promo_codes (code, discount_percent, max_uses) VALUES (?, ?, ?)',
            (code, discount, max_uses)
        )
        await db.commit()

async def get_all_users() -> List[Dict[str, Any]]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute('SELECT * FROM users') as cursor:
            rows = await cursor.fetchall()
            return [dict(r) for r in rows]
