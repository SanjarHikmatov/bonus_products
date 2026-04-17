from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError

from apps.accounts.models import MasterProfile
from apps.bonuses.services import get_wallet_summary, request_withdrawal


def normalize_phone(phone: str) -> str:
    return phone.replace(" ", "")


def attach_telegram_account(*, phone: str, telegram_user_id: int, telegram_username: str = "") -> MasterProfile | None:
    phone = normalize_phone(phone)
    master = MasterProfile.objects.filter(phone_number=phone, is_active=True).first()
    if not master:
        return None
    master.telegram_user_id = telegram_user_id
    master.telegram_username = telegram_username or ""
    master.save(update_fields=["telegram_user_id", "telegram_username", "updated_at"])
    return master


def get_master_by_telegram_id(telegram_user_id: int) -> MasterProfile | None:
    return MasterProfile.objects.filter(telegram_user_id=telegram_user_id, is_active=True).first()


def format_wallet(master: MasterProfile) -> str:
    wallet = get_wallet_summary(master)
    return (
        f"Master ID: {master.master_id}\n"
        f"Name: {master.full_name}\n"
        f"Total earned: {wallet['total_earned']:.2f}\n"
        f"Current balance: {wallet['balance']:.2f}\n"
        f"Total withdrawn: {wallet['total_withdrawn']:.2f}"
    )


def create_withdrawal_from_text(master: MasterProfile, raw_amount: str):
    try:
        amount = Decimal(raw_amount)
    except InvalidOperation as exc:
        raise ValidationError("Enter a valid amount.") from exc
    return request_withdrawal(master=master, amount=amount, requested_via="telegram")

