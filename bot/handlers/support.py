from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from bot.config import ADMIN_IDS
from bot.keyboards.inline import support_reply_kb

router = Router()

class SupportState(StatesGroup):
    waiting_for_question = State()
    waiting_for_reply = State()

@router.message(F.text == "🎧 Поддержка")
async def support_handler(message: Message, state: FSMContext):
    await message.answer("Напишите ваше сообщение для администратора:")
    await state.set_state(SupportState.waiting_for_question)

@router.message(SupportState.waiting_for_question)
async def process_question(message: Message, bot: Bot, state: FSMContext):
    question = message.text
    user_id = message.from_user.id
    username = message.from_user.username or "без username"

    for admin_id in ADMIN_IDS:
        try:
            await bot.send_message(
                admin_id,
                f"📝 <b>Новое обращение в поддержку</b>\nОт: @{username} (ID: <code>{user_id}</code>)\n\n{question}",
                parse_mode="HTML",
                reply_markup=support_reply_kb(user_id)
            )
        except Exception:
            pass

    await message.answer("Ваше сообщение отправлено! Ожидайте ответа.")
    await state.clear()

@router.callback_query(F.data.startswith("reply_support_"))
async def reply_support_cq(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id not in ADMIN_IDS:
        return

    user_id = int(callback.data.split("_")[2])
    await state.update_data(reply_to=user_id)
    await callback.message.answer("Введите ответ для пользователя:")
    await state.set_state(SupportState.waiting_for_reply)
    await callback.answer()

@router.message(SupportState.waiting_for_reply)
async def process_reply(message: Message, bot: Bot, state: FSMContext):
    if message.from_user.id not in ADMIN_IDS:
        return

    data = await state.get_data()
    user_id = data.get("reply_to")
    if user_id:
        try:
            await bot.send_message(
                user_id,
                f"👨‍💻 <b>Ответ от поддержки:</b>\n\n{message.text}",
                parse_mode="HTML"
            )
            await message.answer("Ответ успешно отправлен.")
        except Exception as e:
            await message.answer(f"Ошибка при отправке: {e}")

    await state.clear()
