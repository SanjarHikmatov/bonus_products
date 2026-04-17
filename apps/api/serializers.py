from decimal import Decimal

from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from apps.accounts.models import MasterProfile, User
from apps.bonuses.models import Sale, WalletTransaction, WithdrawalRequest
from apps.bonuses.services import create_sale, get_wallet_summary, request_withdrawal


class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, min_length=8)

    class Meta:
        model = User
        fields = ("id", "email", "password", "role", "is_active", "created_at")
        read_only_fields = ("id", "created_at")

    def validate(self, attrs):
        if self.instance is None and not attrs.get("password"):
            raise serializers.ValidationError({"password": "This field is required."})
        return attrs

    def create(self, validated_data):
        password = validated_data.pop("password")
        return User.objects.create_user(password=password, **validated_data)

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password:
            instance.set_password(password)
        instance.save()
        return instance


class MasterProfileSerializer(serializers.ModelSerializer):
    wallet = serializers.SerializerMethodField()

    class Meta:
        model = MasterProfile
        fields = (
            "id",
            "master_id",
            "first_name",
            "last_name",
            "phone_number",
            "telegram_user_id",
            "telegram_username",
            "is_active",
            "notes",
            "wallet",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("master_id", "telegram_user_id", "telegram_username", "created_at", "updated_at")

    def get_wallet(self, obj):
        summary = get_wallet_summary(obj)
        return {key: f"{value:.2f}" for key, value in summary.items()}


class SaleSerializer(serializers.ModelSerializer):
    bonus_amount = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = Sale
        fields = (
            "id",
            "master",
            "created_by",
            "client_name",
            "client_phone",
            "amount",
            "bonus_percentage",
            "bonus_amount",
            "notes",
            "created_at",
        )
        read_only_fields = ("id", "created_by", "bonus_amount", "created_at")

    def create(self, validated_data):
        request = self.context["request"]
        try:
            return create_sale(created_by=request.user, **validated_data)
        except DjangoValidationError as exc:
            detail = exc.message_dict if hasattr(exc, "message_dict") else exc.messages
            raise serializers.ValidationError(detail) from exc


class WalletTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = WalletTransaction
        fields = (
            "id",
            "master",
            "transaction_type",
            "direction",
            "amount",
            "balance_after",
            "description",
            "created_at",
        )


class WithdrawalRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = WithdrawalRequest
        fields = (
            "id",
            "master",
            "amount",
            "status",
            "requested_via",
            "processed_by",
            "processed_at",
            "rejection_reason",
            "created_at",
        )
        read_only_fields = ("status", "requested_via", "processed_by", "processed_at", "rejection_reason", "created_at")


class CreateWithdrawalRequestSerializer(serializers.Serializer):
    master = serializers.PrimaryKeyRelatedField(queryset=MasterProfile.objects.filter(is_active=True))
    amount = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=Decimal("0.01"))

    def create(self, validated_data):
        try:
            return request_withdrawal(
                master=validated_data["master"],
                amount=validated_data["amount"],
                requested_via="admin_panel",
            )
        except DjangoValidationError as exc:
            detail = exc.message_dict if hasattr(exc, "message_dict") else exc.messages
            raise serializers.ValidationError(detail) from exc
