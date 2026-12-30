
from decimal import Decimal, ROUND_HALF_UP

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import Customer, Account, FixedDeposit, Transaction

from .services import (
    generate_transaction_id,
    generate_reference_number,
    MAX_BALANCE
)

from .loan_services import add_months


FD_INTEREST_RATES = {
    6: Decimal('5.50'),
    12: Decimal('6.50'),
    24: Decimal('7.00'),
    36: Decimal('7.25'),
    60: Decimal('7.50'),
}


def calculate_fd_maturity(amount, rate, months):

    amount = Decimal(str(amount))
    rate = Decimal(str(rate))

    # Simple interest calculation.

    interest = (
        amount * rate * Decimal(months)
        / Decimal('1200')
    ).quantize(
        Decimal('0.01'),
        rounding=ROUND_HALF_UP
    )

    maturity_amount = amount + interest

    return interest, maturity_amount


def record_fd_transaction(
    account,
    amount,
    transaction_type,
    description
):

    return Transaction.objects.create(
        transaction_id=generate_transaction_id(),
        account=account,
        transaction_type=transaction_type,
        amount=amount,
        balance_after=account.balance,
        status='completed',
        description=description,
        reference_number=generate_reference_number(),
        from_account=(
            account.account_number
            if transaction_type == 'withdrawal'
            else ''
        ),
        to_account=(
            ''
            if transaction_type == 'withdrawal'
            else account.account_number
        )
    )


@transaction.atomic
def create_fixed_deposit(
    user,
    account_id,
    amount,
    tenure_months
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

    if tenure_months not in FD_INTEREST_RATES:

        raise ValidationError('Invalid deposit tenure.')

    if (
        not isinstance(amount, Decimal)
        or not amount.is_finite()
        or amount < Decimal('1000.00')
        or amount > Decimal('1000000.00')
        or amount != amount.quantize(Decimal('0.01'))
    ):

        raise ValidationError('Invalid deposit amount.')

    if account.balance < amount:

        raise ValidationError(
            'Insufficient account balance.'
        )

    rate = FD_INTEREST_RATES[tenure_months]

    interest, maturity_amount = calculate_fd_maturity(
        amount,
        rate,
        tenure_months
    )

    fd = FixedDeposit.objects.create(
        customer=customer,
        account=account,
        deposit_amount=amount,
        interest_rate=rate,
        tenure_months=tenure_months,
        maturity_amount=maturity_amount,
        maturity_date=add_months(
            timezone.localdate(),
            tenure_months
        ),
        is_matured=False
    )

    account.balance -= amount

    account.save(update_fields=[
        'balance',
        'updated_at'
    ])

    record_fd_transaction(
        account,
        amount,
        'withdrawal',
        f'Fixed Deposit #{fd.pk} principal investment'
    )

    return fd


@transaction.atomic
def redeem_fixed_deposit(user, fd_id):

    customer = Customer.objects.select_for_update().get(
        user=user
    )

    if not customer.is_kyc_verified:

        raise ValidationError(
            'Complete your KYC verification first.'
        )

    fd = FixedDeposit.objects.select_for_update().filter(
        pk=fd_id,
        customer=customer
    ).first()

    if fd is None:

        raise ValidationError('Invalid fixed deposit.')

    if fd.is_matured:

        raise ValidationError(
            'This fixed deposit has already been redeemed.'
        )

    if timezone.localdate() < fd.maturity_date:

        raise ValidationError(
            'Fixed deposit has not reached maturity.'
        )

    account = Account.objects.select_for_update().get(
        pk=fd.account_id
    )

    if (
        account.customer_id != customer.pk
        or account.status != 'active'
        or account.account_type not in ['savings', 'current']
    ):

        raise ValidationError(
            'Linked account is not eligible for redemption.'
        )

    # Only redeem deposits funded through this module.
    # Prevents unfunded legacy sample deposits being credited.

    funded = Transaction.objects.filter(
        account=account,
        transaction_type='withdrawal',
        status='completed',
        amount=fd.deposit_amount,
        description=(
            f'Fixed Deposit #{fd.pk} principal investment'
        )
    ).exists()

    if not funded:

        raise ValidationError(
            'Legacy deposit requires administrator reconciliation.'
        )

    if fd.maturity_amount < fd.deposit_amount:

        raise ValidationError('Invalid maturity amount.')

    if account.balance + fd.maturity_amount > MAX_BALANCE:

        raise ValidationError(
            'Maximum account balance exceeded.'
        )

    interest = fd.maturity_amount - fd.deposit_amount

    # Return original principal.

    account.balance += fd.deposit_amount

    account.save(update_fields=[
        'balance',
        'updated_at'
    ])

    record_fd_transaction(
        account,
        fd.deposit_amount,
        'deposit',
        f'Fixed Deposit #{fd.pk} principal returned'
    )

    # Credit earned interest separately.

    if interest > 0:

        account.balance += interest

        account.save(update_fields=[
            'balance',
            'updated_at'
        ])

        record_fd_transaction(
            account,
            interest,
            'interest',
            f'Fixed Deposit #{fd.pk} maturity interest'
        )

    fd.is_matured = True

    fd.save(update_fields=[
        'is_matured',
        'updated_at'
    ])

    return fd
