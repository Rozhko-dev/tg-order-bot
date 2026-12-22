from html import escape
import logging
from pathlib import Path
import tempfile
from typing import Any
from uuid import uuid4

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import BaseFilter, Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, FSInputFile, Message

from config import Config
from db import (
    STATUS_BADGES,
    STATUS_CODE_MAP,
    get_all_orders,
    get_orders_stats,
    get_recent_orders,
    update_order_status,
)
from export_excel import generate_orders_excel
from keyboards import BTN_ADMIN, admin_panel_kb, order_status_kb

logger = logging.getLogger(__name__)

router = Router(name="admin")


class AdminFilter(BaseFilter):
    async def __call__(
        self,
        event: Message | CallbackQuery,
        config: Config,
    ) -> bool:
        user = event.from_user
        return bool(user and user.id in config.admin_ids)


router.message.filter(AdminFilter())
router.callback_query.filter(AdminFilter())


def format_order_card(order: dict[str, Any]) -> str:
    status = order.get("status") or ""
    status_label = STATUS_BADGES.get(status, escape(status))
    username = order.get("username")
    username_line = f"@{escape(username)}" if username else "не вказано"
    comment = order.get("comment")
    comment_line = escape(comment) if comment else "Без коментаря"

    return (
        f"<b>Заявка #{order['id']}</b>\n"
        f"Статус: <b>{status_label}</b>\n\n"
        f"Клієнт: {escape(str(order['client_name']))}\n"
        f"Телефон: <code>{escape(str(order['phone']))}</code>\n"
        f"Telegram: {username_line} (ID: <code>{order['user_id']}</code>)\n"
        f"Послуга: {escape(str(order['service']))}\n"
        f"Коментар: {comment_line}\n"
        f"Створено: {escape(str(order['created_at']))}"
    )


def format_stats_text(stats: dict[str, int]) -> str:
    return (
        "<b>Адмін-панель TechFix</b>\n\n"
        f"Всього заявок: <b>{stats['total']}</b>\n"
        f"• Нові: <b>{stats['new']}</b>\n"
        f"• В роботі: <b>{stats['in_progress']}</b>\n"
        f"• Виконані: <b>{stats['done']}</b>\n"
        f"• Скасовані: <b>{stats['cancelled']}</b>"
    )


async def send_excel_export(target_message: Message, config: Config) -> None:
    orders = await get_all_orders(config.db_path)
    if not orders:
        await target_message.answer("База порожня — немає заявок для експорту.")
        return

    temp_path = Path(tempfile.gettempdir()) / f"orders_export_{uuid4().hex}.xlsx"
    try:
        generate_orders_excel(orders, temp_path)
        document = FSInputFile(temp_path, filename="orders_export.xlsx")
        await target_message.answer_document(
            document=document,
            caption=f"Експорт заявок ({len(orders)} шт.).",
        )
    except Exception:
        logger.exception("[ERROR] Failed to export orders to Excel")
        await target_message.answer("Не вдалося сформувати файл експорту. Спробуйте пізніше.")
    finally:
        temp_path.unlink(missing_ok=True)


@router.message(Command("admin"))
@router.message(F.text == BTN_ADMIN)
async def show_admin_panel(message: Message, state: FSMContext, config: Config) -> None:
    await state.clear()
    stats = await get_orders_stats(config.db_path)
    await message.answer(
        format_stats_text(stats),
        reply_markup=admin_panel_kb(),
    )


@router.message(Command("export"))
async def cmd_export(message: Message, config: Config) -> None:
    await send_excel_export(message, config)


@router.callback_query(F.data == "admin:recent")
async def cb_recent_orders(callback: CallbackQuery, config: Config) -> None:
    orders = await get_recent_orders(limit=5, db_path=config.db_path)
    await callback.answer()
    if not callback.message:
        return

    if not orders:
        await callback.message.answer("Заявок поки немає.")
        return

    lines = ["<b>Останні заявки:</b>\n"]
    for order in orders:
        status_label = STATUS_BADGES.get(order["status"], escape(str(order["status"])))
        lines.append(
            f"<b>#{order['id']}</b> — {status_label}\n"
            f"Клієнт: {escape(str(order['client_name']))} ({escape(str(order['phone']))})\n"
            f"Послуга: {escape(str(order['service']))}\n"
            f"Дата: {escape(str(order['created_at']))}\n"
        )

    await callback.message.answer("\n".join(lines).strip())


@router.callback_query(F.data == "admin:export")
async def cb_export_orders(callback: CallbackQuery, config: Config) -> None:
    await callback.answer("Готую файл...")
    if not callback.message:
        return
    await send_excel_export(callback.message, config)


@router.callback_query(F.data.startswith("status:"))
async def cb_change_order_status(callback: CallbackQuery, config: Config) -> None:
    parts = (callback.data or "").split(":")
    if len(parts) != 3:
        await callback.answer("Некоректні дані статусу.", show_alert=True)
        return

    _, order_id_raw, status_code = parts
    new_status = STATUS_CODE_MAP.get(status_code)
    if not order_id_raw.isdigit() or not new_status:
        await callback.answer("Некоректний статус.", show_alert=True)
        return

    order_id = int(order_id_raw)
    updated_order = await update_order_status(order_id, new_status, config.db_path)
    if not updated_order:
        await callback.answer("Заявку не знайдено.", show_alert=True)
        return

    if callback.message:
        try:
            await callback.message.edit_text(
                format_order_card(updated_order),
                reply_markup=order_status_kb(order_id),
            )
        except TelegramBadRequest as exc:
            if "message is not modified" in str(exc).lower():
                await callback.answer(f"Статус уже встановлено: {new_status}")
                return
            logger.warning("[ERROR] Failed to edit admin card for order #%s: %s", order_id, exc)

    await callback.answer(f"Статус оновлено: {new_status}")
