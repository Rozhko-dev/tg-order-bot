from html import escape
import logging
import re

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError, TelegramBadRequest
from aiogram.filters import Command, CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from config import Config
from db import add_order
from handlers.admin import format_order_card
from keyboards import (
    BTN_CANCEL,
    BTN_CONTACTS,
    BTN_CREATE_ORDER,
    BTN_FAQ,
    BTN_SERVICES,
    SERVICES,
    comment_step_inline_kb,
    confirm_order_kb,
    get_service_title,
    main_menu_kb,
    name_step_kb,
    order_status_kb,
    phone_step_kb,
    service_choice_kb,
    services_cta_kb,
)
from states import OrderForm

logger = logging.getLogger(__name__)

router = Router(name="user")

PHONE_ALLOWED_RE = re.compile(r"^[\d\s\+\-\(\)]+$")


def is_admin_user(user_id: int | None, config: Config) -> bool:
    return bool(user_id and user_id in config.admin_ids)


def normalize_phone(raw_phone: str) -> str | None:
    cleaned = raw_phone.strip()
    if not cleaned or not PHONE_ALLOWED_RE.match(cleaned):
        return None
    digits = re.sub(r"\D", "", cleaned)
    if not (10 <= len(digits) <= 15):
        return None
    if cleaned.startswith("+"):
        return f"+{digits}"
    if digits.startswith("380") and len(digits) == 12:
        return f"+{digits}"
    return cleaned


def build_services_text() -> str:
    lines = ["<b>Послуги та орієнтовні ціни TechFix:</b>\n"]
    for title, price in SERVICES.values():
        lines.append(f"• {escape(title)} — <b>{escape(price)}</b>")
    lines.append("\nДіагностика безкоштовна за умови подальшого ремонту.")
    return "\n".join(lines)


FAQ_TEXT = (
    "<b>Часті питання:</b>\n\n"
    "<b>1. Скільки триває ремонт?</b>\n"
    "Типові роботи (заміна батареї, екрана, чистка ноутбука) займають від 1 до 3 годин. "
    "Складний ремонт — 1–3 робочі дні.\n\n"
    "<b>2. Чи є гарантія?</b>\n"
    "Так, надаємо гарантію від 3 до 6 місяців на виконані роботи та встановлені комплектуючі.\n\n"
    "<b>3. Скільки коштує діагностика?</b>\n"
    "Безкоштовна, якщо ремонтуєте пристрій у нас. При відмові від ремонту — 250 грн.\n\n"
    "<b>4. Які способи оплати доступні?</b>\n"
    "Готівка, банківська картка або безготівковий переказ на рахунок ФОП.\n\n"
    "<b>5. Чи збережуться мої дані?</b>\n"
    "При апаратному ремонті дані не видаляються, проте перед здачею радимо зробити резервну копію."
)

CONTACTS_TEXT = (
    "<b>Контакти сервісного центру TechFix:</b>\n\n"
    "Адреса: м. Київ, вул. Хрещатик, 24 (вхід з двору)\n"
    "Графік роботи:\n"
    "• Пн–Пт: 09:00 – 19:00\n"
    "• Сб: 10:00 – 17:00\n"
    "• Нд: вихідний\n\n"
    "Телефон: +38 (067) 123-45-67"
)


def build_confirm_text(data: dict) -> str:
    comment = data.get("comment")
    comment_text = escape(comment) if comment else "Без коментаря"
    return (
        "<b>Перевірте дані заявки:</b>\n\n"
        f"• Послуга: {escape(str(data['service']))}\n"
        f"• Ім'я: {escape(str(data['client_name']))}\n"
        f"• Телефон: <code>{escape(str(data['phone']))}</code>\n"
        f"• Коментар: {comment_text}\n\n"
        "Надіслати заявку?"
    )


async def show_confirm_step(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    await state.set_state(OrderForm.confirm)
    await message.answer(
        build_confirm_text(data),
        reply_markup=confirm_order_kb(),
    )


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext, config: Config) -> None:
    await state.clear()
    is_admin = is_admin_user(message.from_user.id if message.from_user else None, config)
    await message.answer(
        "Вітаємо у сервісному центрі <b>TechFix</b> 🔧\n\n"
        "Ремонтуємо смартфони та ноутбуки з гарантією. Оберіть потрібний розділ у меню нижче:",
        reply_markup=main_menu_kb(is_admin=is_admin),
    )


@router.message(Command("cancel"))
@router.message(F.text == BTN_CANCEL)
async def cmd_cancel(message: Message, state: FSMContext, config: Config) -> None:
    current_state = await state.get_state()
    await state.clear()
    is_admin = is_admin_user(message.from_user.id if message.from_user else None, config)
    text = (
        "Заповнення заявки скасовано. Ви в головному меню."
        if current_state
        else "Ви вже в головному меню."
    )
    await message.answer(text, reply_markup=main_menu_kb(is_admin=is_admin))


@router.callback_query(F.data == "cancel_order")
async def cb_cancel_order(callback: CallbackQuery, state: FSMContext, config: Config) -> None:
    await state.clear()
    await callback.answer("Заявку скасовано")
    if callback.message:
        try:
            await callback.message.edit_reply_markup(reply_markup=None)
        except TelegramBadRequest:
            pass
        is_admin = is_admin_user(callback.from_user.id if callback.from_user else None, config)
        await callback.message.answer(
            "Заповнення заявки скасовано. Ви в головному меню.",
            reply_markup=main_menu_kb(is_admin=is_admin),
        )


@router.message(StateFilter(None), F.text == BTN_SERVICES)
async def show_services(message: Message) -> None:
    await message.answer(build_services_text(), reply_markup=services_cta_kb())


@router.message(StateFilter(None), F.text == BTN_FAQ)
async def show_faq(message: Message) -> None:
    await message.answer(FAQ_TEXT)


@router.message(StateFilter(None), F.text == BTN_CONTACTS)
async def show_contacts(message: Message) -> None:
    await message.answer(CONTACTS_TEXT)


@router.message(StateFilter(None), F.text == BTN_CREATE_ORDER)
async def start_order_from_menu(message: Message, state: FSMContext) -> None:
    await state.clear()
    await state.set_state(OrderForm.service)
    await message.answer(
        "Крок 1 з 4. Оберіть послугу зі списку нижче:",
        reply_markup=service_choice_kb(),
    )


@router.callback_query(F.data == "start_order")
async def start_order_from_inline(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    await state.clear()
    await state.set_state(OrderForm.service)
    if callback.message:
        await callback.message.answer(
            "Крок 1 з 4. Оберіть послугу зі списку нижче:",
            reply_markup=service_choice_kb(),
        )


@router.callback_query(OrderForm.service, F.data.startswith("service:"))
async def process_service_choice(callback: CallbackQuery, state: FSMContext) -> None:
    service_key = (callback.data or "").split(":", 1)[1]
    service_title = get_service_title(service_key)
    if not service_title:
        await callback.answer("Невідома послуга.", show_alert=True)
        return

    await state.update_data(service=service_title)
    await state.set_state(OrderForm.name)
    await callback.answer()

    if callback.message:
        try:
            await callback.message.edit_text(
                f"Обрана послуга: <b>{escape(service_title)}</b>",
                reply_markup=None,
            )
        except TelegramBadRequest:
            pass

        profile_name = callback.from_user.full_name if callback.from_user else None
        hint = (
            "Введіть ваше ім'я або натисніть кнопку з іменем профілю нижче:"
            if profile_name
            else "Введіть ваше ім'я:"
        )
        await callback.message.answer(
            f"Крок 2 з 4. {hint}",
            reply_markup=name_step_kb(profile_name),
        )


@router.message(OrderForm.service)
async def invalid_service_input(message: Message) -> None:
    await message.answer(
        "Будь ласка, оберіть послугу кнопкою вище або введіть /cancel для скасування."
    )


@router.message(OrderForm.name, F.text)
async def process_name(message: Message, state: FSMContext) -> None:
    name = (message.text or "").strip()
    if len(name) < 2 or len(name) > 80 or name.startswith("/"):
        await message.answer("Введіть коректне ім'я (від 2 до 80 символів).")
        return

    await state.update_data(client_name=name)
    await state.set_state(OrderForm.phone)
    await message.answer(
        "Крок 3 з 4. Вкажіть номер телефону.\n"
        "Натисніть «📱 Поділитися номером» або введіть його вручну (наприклад, +380671234567):",
        reply_markup=phone_step_kb(),
    )


@router.message(OrderForm.name)
async def invalid_name_input(message: Message) -> None:
    await message.answer("Будь ласка, надішліть ім'я текстом або скористайтеся кнопкою нижче.")


@router.message(OrderForm.phone, F.contact)
async def process_phone_contact(message: Message, state: FSMContext) -> None:
    phone = normalize_phone(message.contact.phone_number if message.contact else "")
    if not phone:
        await message.answer("Не вдалося розпізнати номер. Введіть його вручну (від 10 цифр).")
        return

    await state.update_data(phone=phone)
    await state.set_state(OrderForm.comment)
    await message.answer(
        "Крок 4 з 4. Опишіть коротко модель пристрою або проблему.\n"
        "Якщо коментар не потрібен, натисніть «⏭ Пропустити»:",
        reply_markup=comment_step_inline_kb(),
    )


@router.message(OrderForm.phone, F.text)
async def process_phone_text(message: Message, state: FSMContext) -> None:
    phone = normalize_phone(message.text or "")
    if not phone:
        await message.answer(
            "Номер виглядає некоректно. Введіть щонайменше 10 цифр "
            "(наприклад, +380671234567) або натисніть «📱 Поділитися номером»."
        )
        return

    await state.update_data(phone=phone)
    await state.set_state(OrderForm.comment)
    await message.answer(
        "Крок 4 з 4. Опишіть коротко модель пристрою або проблему.\n"
        "Якщо коментар не потрібен, натисніть «⏭ Пропустити»:",
        reply_markup=comment_step_inline_kb(),
    )


@router.message(OrderForm.phone)
async def invalid_phone_input(message: Message) -> None:
    await message.answer(
        "Надішліть номер телефону текстом або натисніть кнопку «📱 Поділитися номером»."
    )


@router.callback_query(OrderForm.comment, F.data == "skip_comment")
async def cb_skip_comment(callback: CallbackQuery, state: FSMContext) -> None:
    await state.update_data(comment=None)
    await callback.answer()
    if callback.message:
        try:
            await callback.message.edit_reply_markup(reply_markup=None)
        except TelegramBadRequest:
            pass
        await show_confirm_step(callback.message, state)


@router.message(OrderForm.comment, F.text)
async def process_comment(message: Message, state: FSMContext) -> None:
    comment = (message.text or "").strip()
    if comment.startswith("/"):
        await message.answer("Введіть звичайний текст коментаря або натисніть «⏭ Пропустити».")
        return
    if len(comment) > 500:
        await message.answer("Коментар занадто довгий. Скоротіть його до 500 символів.")
        return

    await state.update_data(comment=comment)
    await show_confirm_step(message, state)


@router.message(OrderForm.comment)
async def invalid_comment_input(message: Message) -> None:
    await message.answer("Напишіть коментар текстом або натисніть «⏭ Пропустити».")


@router.callback_query(OrderForm.confirm, F.data == "confirm_order")
async def cb_confirm_order(
    callback: CallbackQuery,
    state: FSMContext,
    bot: Bot,
    config: Config,
) -> None:
    data = await state.get_data()
    required_keys = ("service", "client_name", "phone")
    if not all(data.get(key) for key in required_keys):
        await state.clear()
        await callback.answer("Заявку вже оброблено або дані застаріли.", show_alert=True)
        return

    await state.clear()
    await callback.answer("Заявку надіслано")

    user = callback.from_user
    order = await add_order(
        user_id=user.id,
        username=user.username,
        client_name=data["client_name"],
        phone=data["phone"],
        service=data["service"],
        comment=data.get("comment"),
        db_path=config.db_path,
    )

    if callback.message:
        try:
            await callback.message.edit_reply_markup(reply_markup=None)
        except TelegramBadRequest:
            pass

        is_admin = is_admin_user(user.id, config)
        await callback.message.answer(
            f"Дякуємо! Вашу заявку <b>#{order['id']}</b> прийнято.\n"
            "Менеджер зв'яжеться з вами найближчим часом.",
            reply_markup=main_menu_kb(is_admin=is_admin),
        )

    admin_card = format_order_card(order)
    admin_kb = order_status_kb(order["id"])
    for admin_id in config.admin_ids:
        try:
            await bot.send_message(
                chat_id=admin_id,
                text=admin_card,
                reply_markup=admin_kb,
            )
        except TelegramAPIError as exc:
            logger.error("[ERROR] Failed to notify admin %s about order #%s: %s", admin_id, order["id"], exc)


@router.message(OrderForm.confirm)
async def invalid_confirm_input(message: Message) -> None:
    await message.answer("Підтвердіть або скасуйте заявку кнопками вище.")


@router.message(StateFilter(None))
async def fallback_menu_message(message: Message, config: Config) -> None:
    is_admin = is_admin_user(message.from_user.id if message.from_user else None, config)
    await message.answer(
        "Скористайтеся кнопками меню нижче.",
        reply_markup=main_menu_kb(is_admin=is_admin),
    )


@router.callback_query()
async def fallback_stale_callback(callback: CallbackQuery) -> None:
    await callback.answer("Кнопка вже неактуальна.")
