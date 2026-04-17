from django.contrib import admin, messages
from django.core.exceptions import ValidationError

from .models import Sale, WalletTransaction, WithdrawalRequest
from .services import approve_withdrawal, create_bonus_transaction, reject_withdrawal


@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ("id", "master", "amount", "bonus_percentage", "bonus_amount", "created_by", "created_at")
    list_filter = ("created_at", "bonus_percentage")
    search_fields = ("master__master_id", "master__first_name", "master__last_name", "client_name", "client_phone")
    readonly_fields = ("bonus_amount", "created_at", "updated_at")

    def save_model(self, request, obj, form, change):
        if change:
            raise ValidationError("Existing sales cannot be edited because they are already posted to the wallet ledger.")
        obj.created_by = request.user
        super().save_model(request, obj, form, change)
        create_bonus_transaction(sale=obj, created_by=request.user)

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(WalletTransaction)
class WalletTransactionAdmin(admin.ModelAdmin):
    list_display = ("id", "master", "transaction_type", "direction", "amount", "balance_after", "created_at")
    list_filter = ("transaction_type", "direction", "created_at")
    search_fields = ("master__master_id", "description")
    readonly_fields = (
        "master",
        "transaction_type",
        "direction",
        "amount",
        "balance_after",
        "sale",
        "withdrawal",
        "description",
        "created_by",
        "created_at",
        "updated_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.action(description="Approve selected withdrawals")
def approve_selected(modeladmin, request, queryset):
    if not request.user.is_super_admin:
        modeladmin.message_user(request, "Only super admins can approve withdrawals.", level=messages.ERROR)
        return
    for withdrawal in queryset:
        try:
            approve_withdrawal(withdrawal=withdrawal, processed_by=request.user)
        except ValidationError as exc:
            modeladmin.message_user(request, f"Withdrawal #{withdrawal.pk}: {exc}", level=messages.ERROR)


@admin.action(description="Reject selected withdrawals")
def reject_selected(modeladmin, request, queryset):
    if not request.user.is_super_admin:
        modeladmin.message_user(request, "Only super admins can reject withdrawals.", level=messages.ERROR)
        return
    for withdrawal in queryset:
        try:
            reject_withdrawal(withdrawal=withdrawal, processed_by=request.user, reason="Rejected from admin panel")
        except ValidationError as exc:
            modeladmin.message_user(request, f"Withdrawal #{withdrawal.pk}: {exc}", level=messages.ERROR)


@admin.register(WithdrawalRequest)
class WithdrawalRequestAdmin(admin.ModelAdmin):
    list_display = ("id", "master", "amount", "status", "requested_via", "processed_by", "processed_at", "created_at")
    list_filter = ("status", "requested_via", "created_at")
    search_fields = ("master__master_id", "master__phone_number")
    readonly_fields = (
        "master",
        "amount",
        "status",
        "requested_via",
        "processed_by",
        "processed_at",
        "rejection_reason",
        "created_at",
        "updated_at",
    )
    actions = (approve_selected, reject_selected)

    def get_actions(self, request):
        actions = super().get_actions(request)
        if not request.user.is_super_admin:
            actions.pop("approve_selected", None)
            actions.pop("reject_selected", None)
        return actions

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
