from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from apps.accounts.models import MasterProfile
from apps.bonuses.models import Sale, WalletTransaction, WithdrawalRequest
from apps.bonuses.services import approve_withdrawal, reject_withdrawal

from .permissions import IsAdminOrSuperAdmin, IsSuperAdmin
from .serializers import (
    CreateWithdrawalRequestSerializer,
    MasterProfileSerializer,
    SaleSerializer,
    UserSerializer,
    WalletTransactionSerializer,
    WithdrawalRequestSerializer,
)


User = get_user_model()


class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all().order_by("-created_at")
    serializer_class = UserSerializer

    def get_permissions(self):
        return [permission() for permission in self.permission_classes]

    permission_classes = [IsSuperAdmin]


class MasterProfileViewSet(viewsets.ModelViewSet):
    queryset = MasterProfile.objects.all().order_by("-created_at")
    serializer_class = MasterProfileSerializer

    permission_classes = [IsAdminOrSuperAdmin]


class SaleViewSet(mixins.CreateModelMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    queryset = Sale.objects.select_related("master", "created_by").all()
    serializer_class = SaleSerializer

    permission_classes = [IsAdminOrSuperAdmin]


class WalletTransactionViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    queryset = WalletTransaction.objects.select_related("master").all()
    serializer_class = WalletTransactionSerializer

    permission_classes = [IsAdminOrSuperAdmin]


class WithdrawalRequestViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    queryset = WithdrawalRequest.objects.select_related("master", "processed_by").all()
    permission_classes = [IsAdminOrSuperAdmin]

    def get_serializer_class(self):
        if self.action == "create":
            return CreateWithdrawalRequestSerializer
        return WithdrawalRequestSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        withdrawal = serializer.save()
        output = WithdrawalRequestSerializer(withdrawal, context=self.get_serializer_context())
        headers = self.get_success_headers(output.data)
        return Response(output.data, status=status.HTTP_201_CREATED, headers=headers)

    @action(detail=True, methods=["post"], permission_classes=[IsSuperAdmin])
    def approve(self, request, pk=None):
        withdrawal = self.get_object()
        try:
            approve_withdrawal(withdrawal=withdrawal, processed_by=request.user)
        except DjangoValidationError as exc:
            detail = exc.message_dict if hasattr(exc, "message_dict") else exc.messages
            raise ValidationError(detail) from exc
        serializer = WithdrawalRequestSerializer(withdrawal)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["post"], permission_classes=[IsSuperAdmin])
    def reject(self, request, pk=None):
        withdrawal = self.get_object()
        reason = request.data.get("reason", "")
        try:
            reject_withdrawal(withdrawal=withdrawal, processed_by=request.user, reason=reason)
        except DjangoValidationError as exc:
            detail = exc.message_dict if hasattr(exc, "message_dict") else exc.messages
            raise ValidationError(detail) from exc
        serializer = WithdrawalRequestSerializer(withdrawal)
        return Response(serializer.data, status=status.HTTP_200_OK)
