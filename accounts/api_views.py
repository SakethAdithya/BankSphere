from rest_framework import generics, viewsets

from .models import (
    Account,
    Transaction,
    Loan,
    LoanPayment,
    FixedDeposit,
    Beneficiary,
)

from .api_permissions import IsCustomer

from .api_serializers import (
    CustomerSerializer,
    AccountSerializer,
    TransactionSerializer,
    LoanSerializer,
    LoanPaymentSerializer,
    FixedDepositSerializer,
    BeneficiarySerializer,
)


class PrivateResponseMixin:

    def finalize_response(
        self, request, response, *args, **kwargs
    ):

        response = super().finalize_response(
            request, response, *args, **kwargs
        )

        response['Cache-Control'] = 'private, no-store'

        return response


class CustomerProfileAPIView(
    PrivateResponseMixin,
    generics.RetrieveAPIView
):

    serializer_class = CustomerSerializer

    permission_classes = [IsCustomer]

    def get_object(self):
        return self.request.user.customer_profile


class CustomerReadOnlyViewSet(
    PrivateResponseMixin,
    viewsets.ReadOnlyModelViewSet
):

    permission_classes = [IsCustomer]


class AccountViewSet(CustomerReadOnlyViewSet):

    serializer_class = AccountSerializer

    def get_queryset(self):

        return Account.objects.filter(
            customer=self.request.user.customer_profile
        ).order_by('-created_at')


class TransactionViewSet(CustomerReadOnlyViewSet):

    serializer_class = TransactionSerializer

    def get_queryset(self):

        return Transaction.objects.filter(
            account__customer=self.request.user.customer_profile
        ).select_related('account').order_by('-created_at')


class LoanViewSet(CustomerReadOnlyViewSet):

    serializer_class = LoanSerializer

    def get_queryset(self):

        return Loan.objects.filter(
            customer=self.request.user.customer_profile
        ).select_related('account').order_by('-created_at')


class LoanPaymentViewSet(CustomerReadOnlyViewSet):

    serializer_class = LoanPaymentSerializer

    def get_queryset(self):

        return LoanPayment.objects.filter(
            loan__customer=self.request.user.customer_profile
        ).select_related('loan').order_by('due_date', 'pk')


class FixedDepositViewSet(CustomerReadOnlyViewSet):

    serializer_class = FixedDepositSerializer

    def get_queryset(self):

        return FixedDeposit.objects.filter(
            customer=self.request.user.customer_profile
        ).select_related('account').order_by('-created_at')


class BeneficiaryViewSet(CustomerReadOnlyViewSet):

    serializer_class = BeneficiarySerializer

    def get_queryset(self):

        return Beneficiary.objects.filter(
            customer=self.request.user.customer_profile
        ).select_related(
            'beneficiary_account'
        ).order_by('-created_at')