from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

def admin_main_kb():
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="📊 Статистика", callback_data="admin_stats"))
    builder.row(InlineKeyboardButton(text="👥 Пользователи", callback_data="admin_users"))
    builder.row(InlineKeyboardButton(text="💰 Промокоды", callback_data="admin_promos"))
    builder.row(InlineKeyboardButton(text="⚙️ Тарифы и цены", callback_data="admin_tariffs"))
    builder.row(InlineKeyboardButton(text="📢 Рассылка", callback_data="admin_broadcast"))
    builder.row(InlineKeyboardButton(text="💬 Поддержка", callback_data="admin_support"))
    return builder.as_markup()

def tariffs_kb(tariffs):
    builder = InlineKeyboardBuilder()
    for t in tariffs:
        builder.row(InlineKeyboardButton(text=f"{t['name']} - {t['price']} руб", callback_data=f"buy_{t['id']}"))
    builder.row(InlineKeyboardButton(text="🔙 Назад", callback_data="back_to_main"))
    return builder.as_markup()

def payment_methods_kb(tariff_id: int, tariff_price: int):
    builder = InlineKeyboardBuilder()
    # For Telegram Stars natively, we'll send an invoice instead.
    # But user first selects method
    builder.row(InlineKeyboardButton(text="⭐️ Telegram Stars", callback_data=f"pay_stars_{tariff_id}"))
    builder.row(InlineKeyboardButton(text="💳 ЮКасса (Карта/СБП)", callback_data=f"pay_yoo_{tariff_id}"))
    builder.row(InlineKeyboardButton(text="🪙 CryptoCloud", callback_data=f"pay_crypto_{tariff_id}"))
    builder.row(InlineKeyboardButton(text="🔙 Назад", callback_data="buy_sub"))
    return builder.as_markup()

def support_reply_kb(user_id: int):
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="Ответить", callback_data=f"reply_support_{user_id}"))
    return builder.as_markup()
