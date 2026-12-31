from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .api_views import (
    CustomerProfileAPIView,
    AccountViewSet,
    TransactionViewSet,
    LoanViewSet,
    LoanPaymentViewSet,
    FixedDepositViewSet,
    BeneficiaryViewSet,
)


router = DefaultRouter()

router.register(
    'accounts', AccountViewSet, basename='account'
)

router.register(
    'transactions', TransactionViewSet, basename='transaction'
)

router.register(
    'loans', LoanViewSet, basename='loan'
)

router.register(
    'loan-payments', LoanPaymentViewSet, basename='loan-payment'
)

router.register(
    'fixed-deposits', FixedDepositViewSet, basename='fixed-deposit'
)

router.register(
    'beneficiaries', BeneficiaryViewSet, basename='beneficiary'
)


urlpatterns = [
    path(
        'profile/',
        CustomerProfileAPIView.as_view(),
        name='api_profile'
    ),

    path('', include(router.urls)),
]