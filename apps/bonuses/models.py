from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Sum

from apps.accounts.models import MasterProfile, TimeStampedModel


class Sale(TimeStampedModel):
    master = models.ForeignKey(MasterProfile, on_delete=models.PROTECT, related_name="sales")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_sales",
    )
    client_name = models.CharField(max_length=255, blank=True)
    client_phone = models.CharField(max_length=16, blank=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    bonus_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00")), MaxValueValidator(Decimal("100.00"))],
    )
    bonus_amount = models.DecimalField(max_digits=12, decimal_places=2, editable=False)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Sale #{self.pk or 'new'} - {self.master.master_id}"

    def clean(self):
        if self.amount <= 0:
            raise ValidationError({"amount": "Sale amount must be greater than zero."})

    def save(self, *args, **kwargs):
        self.full_clean()
        self.bonus_amount = (self.amount * self.bonus_percentage) / Decimal("100")
        super().save(*args, **kwargs)


class WalletTransaction(TimeStampedModel):
    class TransactionType(models.TextChoices):
        BONUS = "bonus", "Bonus"
        WITHDRAWAL = "withdrawal", "Withdrawal"
        ADJUSTMENT = "adjustment", "Adjustment"

    class Direction(models.TextChoices):
        CREDIT = "credit", "Credit"
        DEBIT = "debit", "Debit"

    master = models.ForeignKey(MasterProfile, on_delete=models.PROTECT, related_name="transactions")
    transaction_type = models.CharField(max_length=20, choices=TransactionType.choices)
    direction = models.CharField(max_length=10, choices=Direction.choices)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    balance_after = models.DecimalField(max_digits=12, decimal_places=2)
    sale = models.OneToOneField(
        Sale,
        on_delete=models.PROTECT,
        related_name="wallet_transaction",
        null=True,
        blank=True,
    )
    withdrawal = models.OneToOneField(
        "WithdrawalRequest",
        on_delete=models.PROTECT,
        related_name="wallet_transaction",
        null=True,
        blank=True,
    )
    description = models.CharField(max_length=255, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="wallet_transactions",
        null=True,
        blank=True,
    )

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self) -> str:
        return f"{self.master.master_id}: {self.transaction_type} {self.amount}"


class WithdrawalRequest(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    master = models.ForeignKey(MasterProfile, on_delete=models.PROTECT, related_name="withdrawals")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    requested_via = models.CharField(max_length=20, default="telegram")
    processed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="processed_withdrawals",
        null=True,
        blank=True,
    )
    processed_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Withdrawal #{self.pk or 'new'} - {self.master.master_id} - {self.status}"

    def clean(self):
        if self.amount <= 0:
            raise ValidationError({"amount": "Withdrawal amount must be greater than zero."})


class WalletTransactionQuerySet(models.QuerySet):
    def for_master(self, master: MasterProfile) -> dict:
        totals = self.filter(master=master).aggregate(
            total_earned=Sum(
                "amount",
                filter=models.Q(
                    transaction_type=WalletTransaction.TransactionType.BONUS,
                    direction=WalletTransaction.Direction.CREDIT,
                ),
            ),
            total_withdrawn=Sum(
                "amount",
                filter=models.Q(
                    transaction_type=WalletTransaction.TransactionType.WITHDRAWAL,
                    direction=WalletTransaction.Direction.DEBIT,
                ),
            ),
        )
        latest = self.filter(master=master).order_by("-created_at", "-id").first()
        return {
            "total_earned": totals["total_earned"] or Decimal("0.00"),
            "total_withdrawn": totals["total_withdrawn"] or Decimal("0.00"),
            "balance": latest.balance_after if latest else Decimal("0.00"),
        }


WalletTransaction.add_to_class("objects", WalletTransactionQuerySet.as_manager())
