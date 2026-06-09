from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
import aiosqlite

from bot.config import ADMIN_IDS, DB_PATH
from bot.keyboards.inline import admin_main_kb
from bot.database import get_all_users, add_promo, get_tariffs

router = Router()

class BroadcastState(StatesGroup):
    waiting_for_message = State()

class PromoAddState(StatesGroup):
    waiting_for_data = State()

def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS

@router.message(Command("admin"))
async def admin_panel(message: Message):
    if not is_admin(message.from_user.id):
        return
    await message.answer("Панель администратора:", reply_markup=admin_main_kb())

@router.callback_query(F.data == "admin_stats")
async def admin_stats_cq(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return
    users = await get_all_users()
    count = len(users)
    await callback.message.edit_text(
        f"📊 Статистика\n\nВсего пользователей: {count}",
        reply_markup=admin_main_kb()
    )

@router.callback_query(F.data == "admin_users")
async def admin_users_cq(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return
    users = await get_all_users()
    await callback.message.edit_text(
        f"👥 Пользователи\n\nВсего: {len(users)}\n(Управление пользователями через БД)",
        reply_markup=admin_main_kb()
    )

@router.callback_query(F.data == "admin_promos")
async def admin_promos_cq(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        return
    await callback.message.answer("Введите данные для промокода в формате:\nCODE DISCOUNT MAX_USES\nНапример: NEWYEAR 50 100")
    await state.set_state(PromoAddState.waiting_for_data)
    await callback.answer()

@router.message(PromoAddState.waiting_for_data)
async def process_promo_add(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    try:
        parts = message.text.split()
        code = parts[0]
        discount = int(parts[1])
        max_uses = int(parts[2])
        await add_promo(code, discount, max_uses)
        await message.answer(f"Промокод {code} добавлен!")
    except Exception:
        await message.answer("Ошибка формата.")
    finally:
        await state.clear()
        await message.answer("Панель администратора:", reply_markup=admin_main_kb())

@router.callback_query(F.data == "admin_tariffs")
async def admin_tariffs_cq(callback: CallbackQuery):
    if not is_admin(callback.from_user.id):
        return
    tariffs = await get_tariffs()
    text = "⚙️ Тарифы и цены:\n\n"
    for t in tariffs:
        text += f"- {t['name']}: {t['price']} руб. ({t['duration_days']} дн.)\n"
    text += "\n(Изменение тарифов через БД)"

    await callback.message.edit_text(
        text,
        reply_markup=admin_main_kb()
    )

@router.callback_query(F.data == "admin_broadcast")
async def admin_broadcast_cq(callback: CallbackQuery, state: FSMContext):
    if not is_admin(callback.from_user.id):
        return
    await callback.message.answer("Введите сообщение для рассылки:")
    await state.set_state(BroadcastState.waiting_for_message)
    await callback.answer()

@router.message(BroadcastState.waiting_for_message)
async def process_broadcast(message: Message, bot: Bot, state: FSMContext):
    if not is_admin(message.from_user.id):
        return
    users = await get_all_users()
    count = 0
    for u in users:
        try:
            await bot.send_message(u['user_id'], message.text)
            count += 1
        except Exception:
            pass
    await message.answer(f"Рассылка завершена. Доставлено: {count}")
    await state.clear()
    await message.answer("Панель администратора:", reply_markup=admin_main_kb())

@router.callback_query(F.data == "admin_support")
async def admin_support_cq(callback: CallbackQuery):
    if not is_admin(callback.from_user.id if hasattr(callback, 'from_user') else callback.from_user.id):
        return
    await callback.message.edit_text(
        "Поддержка работает через пересылку сообщений. Ожидайте сообщения от пользователей.",
        reply_markup=admin_main_kb()
    )
