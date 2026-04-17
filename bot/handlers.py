from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message
from django.core.exceptions import ValidationError

from .keyboards import main_menu_keyboard, phone_keyboard
from .services import attach_telegram_account, create_withdrawal_from_text, format_wallet, get_master_by_telegram_id


router = Router()


class WithdrawalState(StatesGroup):
    waiting_for_amount = State()


@router.message(CommandStart())
async def start_handler(message: Message):
    master = get_master_by_telegram_id(message.from_user.id)
    if master:
        await message.answer(
            f"Welcome back, {master.full_name}.\n\n{format_wallet(master)}",
            reply_markup=main_menu_keyboard(),
        )
        return

    await message.answer(
        "Please share your phone number to continue.",
        reply_markup=phone_keyboard(),
    )


@router.message(F.contact)
async def contact_handler(message: Message):
    if not message.contact:
        return
    if message.contact.user_id and message.contact.user_id != message.from_user.id:
        await message.answer("Please share your own phone number using the button.")
        return
    master = attach_telegram_account(
        phone=message.contact.phone_number,
        telegram_user_id=message.from_user.id,
        telegram_username=message.from_user.username or "",
    )
    if not master:
        await message.answer("Access denied. Your phone number was not found in our system.")
        return

    await message.answer(
        f"Login successful.\n\n{format_wallet(master)}",
        reply_markup=main_menu_keyboard(),
    )


@router.message(F.text == "My wallet")
async def wallet_handler(message: Message):
    master = get_master_by_telegram_id(message.from_user.id)
    if not master:
        await message.answer("Please use /start and authorize with your phone number.")
        return
    await message.answer(format_wallet(master), reply_markup=main_menu_keyboard())


@router.message(F.text == "Withdraw")
async def withdraw_handler(message: Message, state: FSMContext):
    master = get_master_by_telegram_id(message.from_user.id)
    if not master:
        await message.answer("Please use /start and authorize with your phone number.")
        return
    await state.set_state(WithdrawalState.waiting_for_amount)
    await message.answer("Enter the amount you want to withdraw.")


@router.message(WithdrawalState.waiting_for_amount)
async def withdrawal_amount_handler(message: Message, state: FSMContext):
    master = get_master_by_telegram_id(message.from_user.id)
    if not master:
        await message.answer("Please use /start and authorize with your phone number.")
        await state.clear()
        return
    try:
        withdrawal = create_withdrawal_from_text(master, message.text)
    except ValidationError as exc:
        error_message = exc.messages[0] if hasattr(exc, "messages") else str(exc)
        await message.answer(error_message)
        return

    await state.clear()
    await message.answer(
        f"Withdrawal request #{withdrawal.pk} created for {withdrawal.amount:.2f}. Waiting for approval.",
        reply_markup=main_menu_keyboard(),
    )
