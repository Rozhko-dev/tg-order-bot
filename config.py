from dataclasses import dataclass
from pathlib import Path
import os

from dotenv import load_dotenv

DEFAULT_DB_PATH = Path("data") / "orders.db"


@dataclass(frozen=True)
class Config:
    bot_token: str
    admin_ids: frozenset[int]
    db_path: Path = DEFAULT_DB_PATH


def parse_admin_ids(raw_value: str | None) -> frozenset[int]:
    if not raw_value or not raw_value.strip():
        raise ValueError("ADMIN_ID is not set in .env")

    ids: set[int] = set()
    for part in raw_value.split(","):
        cleaned = part.strip()
        if not cleaned:
            continue
        try:
            ids.add(int(cleaned))
        except ValueError as exc:
            raise ValueError(f"Invalid ADMIN_ID value: {cleaned!r}") from exc

    if not ids:
        raise ValueError("ADMIN_ID must contain at least one numeric Telegram ID")

    return frozenset(ids)


def load_config(env_path: str | Path | None = None) -> Config:
    load_dotenv(dotenv_path=env_path)

    bot_token = (os.getenv("BOT_TOKEN") or "").strip()
    if not bot_token:
        raise ValueError("BOT_TOKEN is not set in .env")

    admin_ids = parse_admin_ids(os.getenv("ADMIN_ID"))
    db_path_raw = (os.getenv("DB_PATH") or "").strip()
    db_path = Path(db_path_raw) if db_path_raw else DEFAULT_DB_PATH

    return Config(
        bot_token=bot_token,
        admin_ids=admin_ids,
        db_path=db_path,
    )
