from aiogram.fsm.state import State, StatesGroup


class OrderForm(StatesGroup):
    service = State()
    name = State()
    phone = State()
    comment = State()
    confirm = State()
