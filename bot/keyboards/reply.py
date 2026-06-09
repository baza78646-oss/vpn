from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

def user_main_kb():
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="👤 Профиль"), KeyboardButton(text="💳 Купить подписку")],
            [KeyboardButton(text="🎁 Подарить другу"), KeyboardButton(text="🎟 Ввести промокод")],
            [KeyboardButton(text="🤝 Реферальная программа"), KeyboardButton(text="🎧 Поддержка")]
        ],
        resize_keyboard=True
    )
    return kb
