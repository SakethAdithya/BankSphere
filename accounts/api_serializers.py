from rest_framework import serializers

from .models import (
    Customer,
    Account,
    Transaction,
    Loan,
    LoanPayment,
    FixedDeposit,
    Beneficiary,
)


class CustomerSerializer(serializers.ModelSerializer):

    username = serializers.CharField(
        source='user.username', read_only=True
    )

    first_name = serializers.CharField(
        source='user.first_name', read_only=True
    )

    last_name = serializers.CharField(
        source='user.last_name', read_only=True
    )

    email = serializers.EmailField(
        source='user.email', read_only=True
    )

    class Meta:
        model = Customer

        fields = (
            'customer_id',
            'username',
            'first_name',
            'last_name',
            'email',
            'phone',
            'address',
            'date_of_birth',
            'occupation',
            'is_kyc_verified',
            'created_at',
        )

        read_only_fields = fields


class AccountSerializer(serializers.ModelSerializer):

    class Meta:
        model = Account

        fields = (
            'id',
            'account_number',
            'account_type',
            'balance',
            'status',
            'interest_rate',
            'opening_date',
        )

        read_only_fields = fields


class TransactionSerializer(serializers.ModelSerializer):

    account_number = serializers.CharField(
        source='account.account_number',
        read_only=True
    )

    class Meta:
        model = Transaction

        fields = (
            'id',
            'transaction_id',
            'account_number',
            'transaction_type',
            'amount',
            'balance_after',
            'status',
            'description',
            'reference_number',
            'from_account',
            'to_account',
            'created_at',
        )

        read_only_fields = fields


class LoanSerializer(serializers.ModelSerializer):

    account_number = serializers.CharField(
        source='account.account_number',
        read_only=True
    )

    class Meta:
        model = Loan

        fields = (
            'id',
            'account_number',
            'loan_type',
            'loan_amount',
            'interest_rate',
            'tenure_months',
            'monthly_installment',
            'total_amount_payable',
            'status',
            'purpose',
            'created_at',
        )

        read_only_fields = fields


class LoanPaymentSerializer(serializers.ModelSerializer):

    class Meta:
        model = LoanPayment

        fields = (
            'id',
            'loan',
            'amount',
            'due_date',
            'payment_date',
            'is_paid',
        )

        read_only_fields = fields


class FixedDepositSerializer(serializers.ModelSerializer):

    account_number = serializers.CharField(
        source='account.account_number',
        read_only=True
    )

    class Meta:
        model = FixedDeposit

        fields = (
            'id',
            'account_number',
            'deposit_amount',
            'interest_rate',
            'tenure_months',
            'maturity_amount',
            'start_date',
            'maturity_date',
            'is_matured',
        )

        read_only_fields = fields


class BeneficiarySerializer(serializers.ModelSerializer):

    account_number = serializers.CharField(
        source='beneficiary_account.account_number',
        read_only=True
    )

    class Meta:
        model = Beneficiary

        fields = (
            'id',
            'nickname',
            'account_number',
            'created_at',
        )

        read_only_fields = fields