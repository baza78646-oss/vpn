from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery, LabeledPrice, PreCheckoutQuery
from aiogram.fsm.context import FSMContext
from bot.database import use_promo
from aiogram.types.message import ContentType
from bot.database import get_tariffs, add_subscription, get_user
from bot.xui import add_client_to_all
from yookassa import Configuration, Payment
import json
import uuid

from bot.config import YOOKASSA_SHOP_ID, YOOKASSA_SECRET_KEY, CRYPTOCLOUD_API_KEY, CRYPTOCLOUD_SHOP_ID
import aiohttp

Configuration.account_id = YOOKASSA_SHOP_ID
Configuration.secret_key = YOOKASSA_SECRET_KEY

router = Router()

# Telegram Stars
@router.callback_query(F.data.startswith("pay_stars_"))
async def pay_stars_handler(callback: CallbackQuery, bot: Bot, state: FSMContext):
    tariff_id = int(callback.data.split("_")[2])
    tariffs = await get_tariffs()
    tariff = next((t for t in tariffs if t['id'] == tariff_id), None)

    if not tariff:
        return await callback.answer("Тариф не найден")

    data = await state.get_data()
    discount = data.get('discount', 0)
    final_price = tariff['price'] * (100 - discount) // 100
    prices = [LabeledPrice(label=tariff['name'], amount=final_price)] # Stars amount needs to be carefully mapped. Assume 1 rub = 1 star for test

    await bot.send_invoice(
        chat_id=callback.message.chat.id,
        title=f"Подписка {tariff['name']}",
        description=f"Оплата тарифа {tariff['name']} на VPN",
        payload=f"vpn_sub_{tariff['id']}",
        provider_token="", # Empty for Telegram Stars
        currency="XTR",
        prices=prices,
    )
    await callback.answer()

@router.pre_checkout_query()
async def pre_checkout_handler(pre_checkout_query: PreCheckoutQuery, bot: Bot):
    await bot.answer_pre_checkout_query(pre_checkout_query.id, ok=True)

@router.message(F.successful_payment)
async def successful_payment_handler(message: Message, state: FSMContext):
    payload = message.successful_payment.invoice_payload
    if payload.startswith("vpn_sub_"):
        tariff_id = int(payload.split("_")[2])
        tariffs = await get_tariffs()
        tariff = next((t for t in tariffs if t['id'] == tariff_id), None)
        if tariff:
            await add_subscription(message.from_user.id, tariff['duration_days'])
            user = await get_user(message.from_user.id)
            await add_client_to_all(user['sub_uuid'], user['username'])
            data = await state.get_data()
            if 'active_promo' in data:
                await use_promo(data['active_promo'])
                await state.update_data(active_promo=None, discount=0)
            await message.answer("Оплата прошла успешно! Подписка продлена.")

# YooKassa
@router.callback_query(F.data.startswith("pay_yoo_"))
async def pay_yoo_handler(callback: CallbackQuery, state: FSMContext):
    tariff_id = int(callback.data.split("_")[2])
    tariffs = await get_tariffs()
    tariff = next((t for t in tariffs if t['id'] == tariff_id), None)

    if not tariff:
        return await callback.answer("Тариф не найден")

    try:
        payment = Payment.create({
            "amount": {
                "value": f"{tariff['price'] * (100 - (await state.get_data()).get('discount', 0)) // 100}.00",
                "currency": "RUB"
            },
            "confirmation": {
                "type": "redirect",
                "return_url": "https://t.me/your_bot"
            },
            "capture": True,
            "description": f"Оплата VPN: {tariff['name']}"
        }, uuid.uuid4())

        await callback.message.answer(f"Ссылка для оплаты ЮКасса:\n{payment.confirmation.confirmation_url}")
        # In a real app, we'd save payment.id to DB and check status via webhook or polling
    except Exception as e:
        await callback.message.answer("Ошибка при создании платежа ЮКасса.")
    await callback.answer()

# CryptoCloud
@router.callback_query(F.data.startswith("pay_crypto_"))
async def pay_crypto_handler(callback: CallbackQuery, state: FSMContext):
    tariff_id = int(callback.data.split("_")[2])
    tariffs = await get_tariffs()
    tariff = next((t for t in tariffs if t['id'] == tariff_id), None)

    if not tariff:
        return await callback.answer("Тариф не найден")

    if not CRYPTOCLOUD_API_KEY:
         await callback.message.answer("CryptoCloud не настроен.")
         return await callback.answer()

    url = "https://api.cryptocloud.plus/v2/invoice/create"
    headers = {
        "Authorization": f"Bearer {CRYPTOCLOUD_API_KEY}",
        "Content-Type": "application/json"
    }
    data = {
        "shop_id": CRYPTOCLOUD_SHOP_ID,
        "amount": tariff['price'] * (100 - (await state.get_data()).get('discount', 0)) // 100,
        "currency": "RUB",
        "order_id": str(uuid.uuid4())
    }

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, json=data) as resp:
                if resp.status == 200:
                    resp_data = await resp.json()
                    if resp_data.get('status') == 'success':
                        pay_url = resp_data.get('result', {}).get('link')
                        await callback.message.answer(f"Ссылка для оплаты CryptoCloud:\n{pay_url}")
                    else:
                        await callback.message.answer("Ошибка создания платежа.")
                else:
                    await callback.message.answer("Ошибка API CryptoCloud.")
    except Exception as e:
        await callback.message.answer("Ошибка запроса.")
    await callback.answer()
