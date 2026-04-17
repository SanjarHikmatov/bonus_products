from rest_framework.routers import DefaultRouter

from .views import MasterProfileViewSet, SaleViewSet, UserViewSet, WalletTransactionViewSet, WithdrawalRequestViewSet


router = DefaultRouter()
router.register("users", UserViewSet, basename="user")
router.register("masters", MasterProfileViewSet, basename="master")
router.register("sales", SaleViewSet, basename="sale")
router.register("transactions", WalletTransactionViewSet, basename="transaction")
router.register("withdrawals", WithdrawalRequestViewSet, basename="withdrawal")

urlpatterns = router.urls

