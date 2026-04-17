from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import MasterProfile, User

from .models import Sale, WalletTransaction, WithdrawalRequest


def get_wallet_summary(master: MasterProfile) -> dict:
    return WalletTransaction.objects.for_master(master)


def get_current_balance(master: MasterProfile) -> Decimal:
    return get_wallet_summary(master)["balance"]


def create_bonus_transaction(*, sale: Sale, created_by: User | None = None) -> WalletTransaction:
    if WalletTransaction.objects.filter(sale=sale).exists():
        raise ValidationError("A wallet transaction already exists for this sale.")

    balance_after = get_current_balance(sale.master) + sale.bonus_amount
    return WalletTransaction.objects.create(
        master=sale.master,
        transaction_type=WalletTransaction.TransactionType.BONUS,
        direction=WalletTransaction.Direction.CREDIT,
        amount=sale.bonus_amount,
        balance_after=balance_after,
        sale=sale,
        created_by=created_by or sale.created_by,
        description=f"Bonus from sale #{sale.pk}",
    )


@transaction.atomic
def create_sale(
    *,
    master: MasterProfile,
    amount: Decimal,
    bonus_percentage: Decimal,
    created_by: User,
    client_name: str = "",
    client_phone: str = "",
    notes: str = "",
) -> Sale:
    sale = Sale.objects.create(
        master=master,
        amount=amount,
        bonus_percentage=bonus_percentage,
        created_by=created_by,
        client_name=client_name,
        client_phone=client_phone,
        notes=notes,
    )
    create_bonus_transaction(sale=sale, created_by=created_by)
    return sale


@transaction.atomic
def request_withdrawal(
    *,
    master: MasterProfile,
    amount: Decimal,
    requested_via: str = "telegram",
) -> WithdrawalRequest:
    balance = get_current_balance(master)
    if amount <= 0:
        raise ValidationError("Withdrawal amount must be greater than zero.")
    if amount > balance:
        raise ValidationError("Insufficient balance.")
    if WithdrawalRequest.objects.filter(master=master, status=WithdrawalRequest.Status.PENDING).exists():
        raise ValidationError("There is already a pending withdrawal request.")
    return WithdrawalRequest.objects.create(
        master=master,
        amount=amount,
        requested_via=requested_via,
    )


@transaction.atomic
def approve_withdrawal(*, withdrawal: WithdrawalRequest, processed_by: User) -> WithdrawalRequest:
    if withdrawal.status != WithdrawalRequest.Status.PENDING:
        raise ValidationError("Only pending withdrawals can be approved.")

    balance = get_current_balance(withdrawal.master)
    if withdrawal.amount > balance:
        raise ValidationError("Current balance is lower than requested amount.")

    new_balance = balance - withdrawal.amount
    WalletTransaction.objects.create(
        master=withdrawal.master,
        transaction_type=WalletTransaction.TransactionType.WITHDRAWAL,
        direction=WalletTransaction.Direction.DEBIT,
        amount=withdrawal.amount,
        balance_after=new_balance,
        withdrawal=withdrawal,
        created_by=processed_by,
        description=f"Approved withdrawal #{withdrawal.pk}",
    )
    withdrawal.status = WithdrawalRequest.Status.APPROVED
    withdrawal.processed_by = processed_by
    withdrawal.processed_at = timezone.now()
    withdrawal.rejection_reason = ""
    withdrawal.save(update_fields=["status", "processed_by", "processed_at", "rejection_reason", "updated_at"])
    return withdrawal


@transaction.atomic
def reject_withdrawal(*, withdrawal: WithdrawalRequest, processed_by: User, reason: str = "") -> WithdrawalRequest:
    if withdrawal.status != WithdrawalRequest.Status.PENDING:
        raise ValidationError("Only pending withdrawals can be rejected.")

    withdrawal.status = WithdrawalRequest.Status.REJECTED
    withdrawal.processed_by = processed_by
    withdrawal.processed_at = timezone.now()
    withdrawal.rejection_reason = reason
    withdrawal.save(update_fields=["status", "processed_by", "processed_at", "rejection_reason", "updated_at"])
    return withdrawal
