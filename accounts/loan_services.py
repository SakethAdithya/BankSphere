
from calendar import monthrange
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import Customer, Account, Loan, LoanPayment, Transaction

from .services import (
    generate_transaction_id,
    generate_reference_number,
    MAX_BALANCE
)


LOAN_INTEREST_RATES = {
    'personal': Decimal('12.00'),
    'home': Decimal('8.50'),
    'auto': Decimal('9.00'),
    'education': Decimal('7.50'),
    'business': Decimal('11.00'),
}

CENT = Decimal('0.01')


def money(value):

    return value.quantize(
        CENT,
        rounding=ROUND_HALF_UP
    )


# EMI CALCULATION

def calculate_emi(principal, annual_rate, months):

    principal = Decimal(str(principal))
    annual_rate = Decimal(str(annual_rate))

    if principal <= 0 or months <= 0 or annual_rate < 0:

        raise ValidationError('Invalid loan details.')

    monthly_rate = annual_rate / Decimal('1200')

    if monthly_rate == 0:

        emi = principal / months

    else:

        factor = (1 + monthly_rate) ** months

        emi = (
            principal * monthly_rate * factor
            / (factor - 1)
        )

    return money(emi)


def build_schedule(principal, annual_rate, months):

    principal = Decimal(str(principal))
    annual_rate = Decimal(str(annual_rate))

    emi = calculate_emi(
        principal,
        annual_rate,
        months
    )

    monthly_rate = annual_rate / Decimal('1200')

    balance = principal
    installments = []

    for month in range(1, months + 1):

        interest = money(balance * monthly_rate)

        if month == months:

            payment = money(balance + interest)

        else:

            payment = min(
                emi,
                money(balance + interest)
            )

        principal_paid = payment - interest

        balance = money(balance - principal_paid)

        installments.append(payment)

    return emi, installments


def add_months(start_date, months):

    month_index = start_date.month - 1 + months

    year = start_date.year + month_index // 12

    month = month_index % 12 + 1

    day = min(
        start_date.day,
        monthrange(year, month)[1]
    )

    return date(year, month, day)


# LOAN APPLICATION

@transaction.atomic
def apply_for_loan(
    user,
    account_id,
    loan_type,
    amount,
    tenure_months,
    purpose
):

    customer = Customer.objects.select_for_update().get(
        user=user
    )

    if not customer.is_kyc_verified:

        raise ValidationError(
            'Complete your KYC verification first.'
        )

    account = Account.objects.select_for_update().filter(
        pk=account_id,
        customer=customer,
        status='active',
        account_type__in=['savings', 'current']
    ).first()

    if account is None:

        raise ValidationError('Invalid bank account.')

    if loan_type not in LOAN_INTEREST_RATES:

        raise ValidationError('Invalid loan type.')

    if (
        not isinstance(amount, Decimal)
        or not amount.is_finite()
        or amount < Decimal('1000.00')
        or amount > Decimal('5000000.00')
        or amount != money(amount)
    ):

        raise ValidationError('Invalid loan amount.')

    if not 6 <= tenure_months <= 360:

        raise ValidationError('Invalid loan tenure.')

    rate = LOAN_INTEREST_RATES[loan_type]

    emi, installments = build_schedule(
        amount,
        rate,
        tenure_months
    )

    return Loan.objects.create(
        customer=customer,
        account=account,
        loan_type=loan_type,
        loan_amount=amount,
        interest_rate=rate,
        tenure_months=tenure_months,
        monthly_installment=emi,
        total_amount_payable=sum(
            installments,
            Decimal('0.00')
        ),
        purpose=purpose,
        status='pending'
    )


# ADMIN APPROVAL

@transaction.atomic
def approve_loan(loan_id):

    loan = Loan.objects.select_for_update().get(
        pk=loan_id
    )

    if loan.status != 'pending':

        raise ValidationError(
            'Only pending loans can be approved.'
        )

    if not loan.customer.is_kyc_verified:

        raise ValidationError(
            'Customer KYC is not verified.'
        )

    loan.status = 'approved'
    loan.approved_at = timezone.now()

    loan.save(update_fields=[
        'status',
        'approved_at',
        'updated_at'
    ])

    return loan


# ADMIN REJECTION

@transaction.atomic
def reject_loan(loan_id):

    loan = Loan.objects.select_for_update().get(
        pk=loan_id
    )

    if loan.status != 'pending':

        raise ValidationError(
            'Only pending loans can be rejected.'
        )

    loan.status = 'rejected'

    loan.save(update_fields=[
        'status',
        'updated_at'
    ])

    return loan


# LOAN DISBURSEMENT

@transaction.atomic
def disburse_loan(loan_id):

    loan = Loan.objects.select_for_update().get(
        pk=loan_id
    )

    if loan.status != 'approved':

        raise ValidationError(
            'Only approved loans can be disbursed.'
        )

    if LoanPayment.objects.filter(loan=loan).exists():

        raise ValidationError(
            'A repayment schedule already exists.'
        )

    account = Account.objects.select_for_update().get(
        pk=loan.account_id
    )

    if (
        account.customer_id != loan.customer_id
        or account.status != 'active'
        or account.account_type not in ['savings', 'current']
        or not loan.customer.is_kyc_verified
    ):

        raise ValidationError(
            'Loan account is not eligible.'
        )

    if account.balance + loan.loan_amount > MAX_BALANCE:

        raise ValidationError(
            'Maximum account balance exceeded.'
        )

    emi, installments = build_schedule(
        loan.loan_amount,
        loan.interest_rate,
        loan.tenure_months
    )

    account.balance += loan.loan_amount

    account.save(update_fields=[
        'balance',
        'updated_at'
    ])

    Transaction.objects.create(
        transaction_id=generate_transaction_id(),
        account=account,
        transaction_type='loan_disbursement',
        amount=loan.loan_amount,
        balance_after=account.balance,
        status='completed',
        description=f'Loan #{loan.pk} disbursement',
        reference_number=generate_reference_number(),
        from_account='',
        to_account=account.account_number
    )

    today = timezone.localdate()

    payments = []

    for index, amount in enumerate(
        installments,
        start=1
    ):

        payments.append(
            LoanPayment(
                loan=loan,
                amount=amount,
                due_date=add_months(today, index),
                payment_date=None,
                is_paid=False
            )
        )

    LoanPayment.objects.bulk_create(payments)

    loan.monthly_installment = emi

    loan.total_amount_payable = sum(
        installments,
        Decimal('0.00')
    )

    loan.status = 'active'
    loan.disbursed_at = timezone.now()

    loan.save(update_fields=[
        'monthly_installment',
        'total_amount_payable',
        'status',
        'disbursed_at',
        'updated_at'
    ])

    return loan


# EMI REPAYMENT

@transaction.atomic
def pay_loan_emi(user, loan_id, payment_id):

    loan = Loan.objects.select_for_update().filter(
        pk=loan_id,
        customer__user=user
    ).first()

    if loan is None:

        raise ValidationError('Invalid loan.')

    if loan.status not in ['active', 'disbursed']:

        raise ValidationError(
            'This loan is not active.'
        )

    if not loan.customer.is_kyc_verified:

        raise ValidationError(
            'Complete your KYC verification first.'
        )

    payment = LoanPayment.objects.select_for_update().filter(
        pk=payment_id,
        loan=loan
    ).first()

    if payment is None or payment.is_paid:

        raise ValidationError(
            'Invalid or already paid installment.'
        )

    next_payment = LoanPayment.objects.filter(
        loan=loan,
        is_paid=False
    ).order_by('due_date', 'pk').first()

    if next_payment is None or next_payment.pk != payment.pk:

        raise ValidationError(
            'Pay the earliest unpaid installment first.'
        )

    account = Account.objects.select_for_update().get(
        pk=loan.account_id
    )

    if (
        account.customer_id != loan.customer_id
        or account.status != 'active'
        or account.account_type not in ['savings', 'current']
    ):

        raise ValidationError(
            'Bank account is not eligible.'
        )

    if account.balance < payment.amount:

        raise ValidationError(
            'Insufficient balance to pay EMI.'
        )

    account.balance -= payment.amount

    account.save(update_fields=[
        'balance',
        'updated_at'
    ])

    txn = Transaction.objects.create(
        transaction_id=generate_transaction_id(),
        account=account,
        transaction_type='loan_repayment',
        amount=payment.amount,
        balance_after=account.balance,
        status='completed',
        description=f'EMI payment for Loan #{loan.pk}',
        reference_number=generate_reference_number(),
        from_account=account.account_number,
        to_account=''
    )

    payment.is_paid = True
    payment.payment_date = timezone.localdate()
    payment.transaction = txn

    payment.save(update_fields=[
        'is_paid',
        'payment_date',
        'transaction',
        'updated_at'
    ])

    if not LoanPayment.objects.filter(
        loan=loan,
        is_paid=False
    ).exists():

        loan.status = 'closed'
        loan.closed_at = timezone.now()

        loan.save(update_fields=[
            'status',
            'closed_at',
            'updated_at'
        ])

    return payment
