from datetime import datetime
from pathlib import Path
from typing import Any

import aiosqlite

DEFAULT_DB_PATH = Path("data") / "orders.db"

STATUS_NEW = "Нова"
STATUS_IN_PROGRESS = "В роботі"
STATUS_DONE = "Виконано"
STATUS_CANCELLED = "Скасовано"

VALID_STATUSES = {
    STATUS_NEW,
    STATUS_IN_PROGRESS,
    STATUS_DONE,
    STATUS_CANCELLED,
}

STATUS_CODE_MAP = {
    "in_progress": STATUS_IN_PROGRESS,
    "done": STATUS_DONE,
    "cancelled": STATUS_CANCELLED,
}

STATUS_BADGES = {
    STATUS_NEW: "🔵 Нова",
    STATUS_IN_PROGRESS: "🟡 В роботі",
    STATUS_DONE: "🟢 Виконано",
    STATUS_CANCELLED: "🔴 Скасовано",
}


async def init_db(db_path: str | Path = DEFAULT_DB_PATH) -> None:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    async with aiosqlite.connect(path) as db:
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                username TEXT,
                client_name TEXT NOT NULL,
                phone TEXT NOT NULL,
                service TEXT NOT NULL,
                comment TEXT,
                status TEXT NOT NULL DEFAULT 'Нова',
                created_at TEXT NOT NULL
            )
            """
        )
        await db.commit()


async def add_order(
    user_id: int,
    username: str | None,
    client_name: str,
    phone: str,
    service: str,
    comment: str | None = None,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> dict[str, Any]:
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    clean_username = username.lstrip("@").strip() if username else None
    clean_comment = comment.strip() if comment and comment.strip() else None

    async with aiosqlite.connect(db_path) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            """
            INSERT INTO orders (
                user_id, username, client_name, phone, service, comment, status, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                clean_username,
                client_name.strip(),
                phone.strip(),
                service.strip(),
                clean_comment,
                STATUS_NEW,
                created_at,
            ),
        )
        await db.commit()
        order_id = cursor.lastrowid

        row_cursor = await db.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
        row = await row_cursor.fetchone()
        return dict(row)


async def get_order(
    order_id: int,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> dict[str, Any] | None:
    async with aiosqlite.connect(db_path) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
        row = await cursor.fetchone()
        return dict(row) if row else None


async def update_order_status(
    order_id: int,
    status: str,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> dict[str, Any] | None:
    if status not in VALID_STATUSES:
        raise ValueError(f"Unsupported status: {status!r}")

    async with aiosqlite.connect(db_path) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "UPDATE orders SET status = ? WHERE id = ?",
            (status, order_id),
        )
        await db.commit()
        if cursor.rowcount == 0:
            return None

        row_cursor = await db.execute("SELECT * FROM orders WHERE id = ?", (order_id,))
        row = await row_cursor.fetchone()
        return dict(row) if row else None


async def get_recent_orders(
    limit: int = 5,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> list[dict[str, Any]]:
    async with aiosqlite.connect(db_path) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM orders ORDER BY id DESC LIMIT ?",
            (limit,),
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]


async def get_orders_stats(
    db_path: str | Path = DEFAULT_DB_PATH,
) -> dict[str, int]:
    stats = {
        "total": 0,
        "new": 0,
        "in_progress": 0,
        "done": 0,
        "cancelled": 0,
    }
    status_to_key = {
        STATUS_NEW: "new",
        STATUS_IN_PROGRESS: "in_progress",
        STATUS_DONE: "done",
        STATUS_CANCELLED: "cancelled",
    }

    async with aiosqlite.connect(db_path) as db:
        cursor = await db.execute(
            "SELECT status, COUNT(*) FROM orders GROUP BY status"
        )
        rows = await cursor.fetchall()

    for status, count in rows:
        stats["total"] += count
        key = status_to_key.get(status)
        if key:
            stats[key] = count

    return stats


async def get_all_orders(
    db_path: str | Path = DEFAULT_DB_PATH,
) -> list[dict[str, Any]]:
    async with aiosqlite.connect(db_path) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM orders ORDER BY id DESC")
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]
