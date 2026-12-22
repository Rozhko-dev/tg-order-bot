from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

BTN_SERVICES = "📋 Послуги та ціни"
BTN_CREATE_ORDER = "📝 Залишити заявку"
BTN_FAQ = "❓ Часті питання"
BTN_CONTACTS = "📍 Контакти"
BTN_ADMIN = "⚙️ Адмін-панель"
BTN_CANCEL = "❌ Скасувати"
BTN_SHARE_PHONE = "📱 Поділитися номером"

SERVICES: dict[str, tuple[str, str]] = {
    "screen": ("Заміна екрана смартфона", "від 1 200 грн"),
    "battery": ("Заміна акумулятора", "від 750 грн"),
    "charging": ("Ремонт роз'єму зарядки", "від 600 грн"),
    "laptop_clean": ("Чистка ноутбука та заміна термопасти", "від 850 грн"),
    "laptop_kb": ("Ремонт / заміна клавіатури ноутбука", "від 1 100 грн"),
    "os_setup": ("Встановлення ОС та налаштування ПЗ", "від 550 грн"),
}
OTHER_SERVICE_KEY = "other"
OTHER_SERVICE_TITLE = "Інша проблема"


def get_service_title(service_key: str) -> str | None:
    if service_key == OTHER_SERVICE_KEY:
        return OTHER_SERVICE_TITLE
    item = SERVICES.get(service_key)
    return item[0] if item else None


def main_menu_kb(is_admin: bool = False) -> ReplyKeyboardMarkup:
    rows = [
        [KeyboardButton(text=BTN_SERVICES), KeyboardButton(text=BTN_CREATE_ORDER)],
        [KeyboardButton(text=BTN_FAQ), KeyboardButton(text=BTN_CONTACTS)],
    ]
    if is_admin:
        rows.append([KeyboardButton(text=BTN_ADMIN)])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)


def services_cta_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📝 Записатися", callback_data="start_order")]
        ]
    )


def service_choice_kb() -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=title, callback_data=f"service:{key}")]
        for key, (title, _) in SERVICES.items()
    ]
    rows.append(
        [
            InlineKeyboardButton(
                text=OTHER_SERVICE_TITLE,
                callback_data=f"service:{OTHER_SERVICE_KEY}",
            )
        ]
    )
    rows.append([InlineKeyboardButton(text=BTN_CANCEL, callback_data="cancel_order")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def name_step_kb(profile_name: str | None = None) -> ReplyKeyboardMarkup:
    rows: list[list[KeyboardButton]] = []
    if profile_name and profile_name.strip():
        rows.append([KeyboardButton(text=profile_name.strip()[:64])])
    rows.append([KeyboardButton(text=BTN_CANCEL)])
    return ReplyKeyboardMarkup(
        keyboard=rows,
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def phone_step_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BTN_SHARE_PHONE, request_contact=True)],
            [KeyboardButton(text=BTN_CANCEL)],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def cancel_reply_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=BTN_CANCEL)]],
        resize_keyboard=True,
    )


def comment_step_inline_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⏭ Пропустити", callback_data="skip_comment")],
            [InlineKeyboardButton(text=BTN_CANCEL, callback_data="cancel_order")],
        ]
    )


def confirm_order_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Підтвердити заявку",
                    callback_data="confirm_order",
                )
            ],
            [InlineKeyboardButton(text=BTN_CANCEL, callback_data="cancel_order")],
        ]
    )


def admin_panel_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🗂 Останні 5 заявок",
                    callback_data="admin:recent",
                )
            ],
            [
                InlineKeyboardButton(
                    text="📊 Експорт в Excel",
                    callback_data="admin:export",
                )
            ],
        ]
    )


def order_status_kb(order_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🟡 В роботу",
                    callback_data=f"status:{order_id}:in_progress",
                ),
                InlineKeyboardButton(
                    text="🟢 Виконано",
                    callback_data=f"status:{order_id}:done",
                ),
                InlineKeyboardButton(
                    text="🔴 Скасовано",
                    callback_data=f"status:{order_id}:cancelled",
                ),
            ]
        ]
    )
