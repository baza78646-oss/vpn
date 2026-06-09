import datetime
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.filters import CommandStart, CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from bot.database import get_user, add_user, use_trial, get_tariffs, check_promo, use_promo, update_balance, add_subscription
from bot.keyboards.reply import user_main_kb
from bot.keyboards.inline import tariffs_kb, payment_methods_kb
from bot.xui import add_client_to_all

router = Router()

class PromoState(StatesGroup):
    waiting_for_code = State()

class GiftState(StatesGroup):
    waiting_for_friend_id = State()
    waiting_for_tariff = State()

@router.message(CommandStart())
async def cmd_start(message: Message, command: CommandObject, bot: Bot):
    user_id = message.from_user.id
    username = message.from_user.username or f"user_{user_id}"
    user = await get_user(user_id)

    if not user:
        ref_id = None
        if command.args and command.args.startswith("ref_"):
            try:
                ref_id = int(command.args.split("_")[1])
            except ValueError:
                pass

        sub_uuid = await add_user(user_id, username, referral_id=ref_id)

        bot_info = await bot.me()
        await message.answer(
            f"Привет, {message.from_user.first_name}! 👋\n"
            "Добро пожаловать в бота для покупки VPN.\n"
            "Тебе доступен бесплатный пробный период на 3 дня!\n"
            "Нажми '👤 Профиль', чтобы активировать его.",
            reply_markup=user_main_kb()
        )
    else:
        await message.answer("Главное меню", reply_markup=user_main_kb())

@router.message(F.text == "👤 Профиль")
async def profile_handler(message: Message, bot: Bot):
    user = await get_user(message.from_user.id)
    if not user:
        return

    bot_info = await bot.me()
    sub_url = f"http://127.0.0.1:8080/sub/{user['sub_uuid']}" # This should be the real domain ideally

    text = (
        f"👤 <b>Ваш профиль:</b>\n"
        f"ID: <code>{user['user_id']}</code>\n"
        f"Баланс: {user['balance']} руб.\n"
    )

    if user['sub_end_date']:
        try:
            end_date = datetime.datetime.fromisoformat(user['sub_end_date'])
            if end_date > datetime.datetime.now():
                text += f"📅 Подписка активна до: {end_date.strftime('%d.%m.%Y %H:%M')}\n\n"
                text += f"🔗 <b>Ваша ссылка для подключения (VLESS/V2Ray):</b>\n<code>{sub_url}</code>\n"
            else:
                text += "📅 Подписка истекла.\n"
        except Exception:
            text += "📅 Ошибка даты подписки.\n"
    else:
        text += "📅 Подписка не активна.\n"

    if not user['trial_used']:
        text += "\n🎁 <b>Доступен пробный период на 3 дня!</b>\nНажми 'Активировать пробный период' ниже."
        # Could add inline button here or handle text

    await message.answer(text, parse_mode="HTML")

@router.message(F.text == "Активировать пробный период")
async def activate_trial(message: Message):
    user = await get_user(message.from_user.id)
    if user and not user['trial_used']:
        await use_trial(message.from_user.id)
        await add_subscription(message.from_user.id, 3)
        await add_client_to_all(user['sub_uuid'], user['username'])
        await message.answer("Пробный период на 3 дня успешно активирован!")
    else:
        await message.answer("Вы уже использовали пробный период.")

@router.message(F.text == "💳 Купить подписку")
async def buy_sub_handler(message: Message):
    tariffs = await get_tariffs()
    await message.answer("Выберите тариф:", reply_markup=tariffs_kb(tariffs))

@router.callback_query(F.data == "buy_sub")
async def cq_buy_sub(callback: CallbackQuery):
    tariffs = await get_tariffs()
    await callback.message.edit_text("Выберите тариф:", reply_markup=tariffs_kb(tariffs))

@router.callback_query(F.data.startswith("buy_"))
async def choose_payment_method(callback: CallbackQuery):
    try:
        tariff_id = int(callback.data.split("_")[1])
    except ValueError:
        return

    tariffs = await get_tariffs()
    tariff = next((t for t in tariffs if t['id'] == tariff_id), None)
    if not tariff:
        await callback.answer("Тариф не найден")
        return

    await callback.message.edit_text(
        f"Тариф: {tariff['name']} - {tariff['price']} руб.\nВыберите способ оплаты:",
        reply_markup=payment_methods_kb(tariff['id'], tariff['price'])
    )

@router.message(F.text == "🤝 Реферальная программа")
async def referral_handler(message: Message, bot: Bot):
    bot_info = await bot.me()
    ref_link = f"https://t.me/{bot_info.username}?start=ref_{message.from_user.id}"
    await message.answer(
        f"Приглашай друзей и получай 50 руб на баланс за каждого!\n\n"
        f"Твоя ссылка: <code>{ref_link}</code>",
        parse_mode="HTML"
    )

@router.message(F.text == "🎟 Ввести промокод")
async def promo_handler(message: Message, state: FSMContext):
    await message.answer("Введите промокод:")
    await state.set_state(PromoState.waiting_for_code)

@router.message(PromoState.waiting_for_code)
async def process_promo(message: Message, state: FSMContext):
    code = message.text.strip()
    promo = await check_promo(code)
    if promo:
        # We save the promo discount to state. We don't mark it used yet until purchase.
        # But FSM state is per-user, so it will persist until next purchase.
        await state.update_data(active_promo=code, discount=promo['discount_percent'])
        await message.answer(f"Промокод применен! Скидка {promo['discount_percent']}% будет применена при следующей покупке.")
    else:
        await message.answer("Неверный или недействительный промокод.")
    # Do not clear state entirely if we want to keep promo data, or clear state and rely on FSM data persisting
    # aiogram state.clear() wipes data. We just exit state.
    await state.set_state(None)

@router.message(F.text == "🎁 Подарить другу")
async def gift_handler(message: Message, state: FSMContext):
    await message.answer("Введите ID пользователя (Telegram ID), которому хотите подарить подписку:")
    await state.set_state(GiftState.waiting_for_friend_id)

@router.message(GiftState.waiting_for_friend_id)
async def process_gift_friend_id(message: Message, state: FSMContext):
    try:
        friend_id = int(message.text)
    except ValueError:
        return await message.answer("Пожалуйста, введите корректный числовой ID.")

    friend_user = await get_user(friend_id)
    if not friend_user:
        return await message.answer("Пользователь не найден в базе бота. Он должен сначала запустить бота.")

    await state.update_data(friend_id=friend_id)
    tariffs = await get_tariffs()
    await message.answer("Выберите тариф для подарка:", reply_markup=tariffs_kb(tariffs))
    await state.set_state(GiftState.waiting_for_tariff)

# To fully handle gifting, we'd need to link the gift to the payment flow.
# For simplicity in this demo, we'll allow gifting from the user's internal balance.
@router.callback_query(GiftState.waiting_for_tariff, F.data.startswith("buy_"))
async def process_gift_tariff(callback: CallbackQuery, state: FSMContext, bot: Bot):
    tariff_id = int(callback.data.split("_")[1])
    tariffs = await get_tariffs()
    tariff = next((t for t in tariffs if t['id'] == tariff_id), None)

    if not tariff:
        return await callback.answer("Тариф не найден")

    user = await get_user(callback.from_user.id)
    if user['balance'] < tariff['price']:
        await callback.answer("Недостаточно средств на балансе. Пополните баланс (пока не реализовано отдельно) или приглашайте друзей.", show_alert=True)
        return

    # Deduct from user
    await update_balance(callback.from_user.id, -tariff['price'])

    # Give to friend
    data = await state.get_data()
    friend_id = data['friend_id']

    await add_subscription(friend_id, tariff['duration_days'])
    friend_user = await get_user(friend_id)
    await add_client_to_all(friend_user['sub_uuid'], friend_user['username'])

    await callback.message.edit_text(f"Вы успешно подарили тариф '{tariff['name']}' пользователю {friend_id}!")
    try:
        await bot.send_message(friend_id, f"🎁 Вам подарили подписку '{tariff['name']}'! Проверьте профиль.")
    except Exception:
        pass

    await state.clear()
