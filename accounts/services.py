
from decimal import Decimal
from uuid import uuid4

from django.db import transaction
from django.core.exceptions import ValidationError

from .models import Account, Transaction


MAX_BALANCE = Decimal('9999999999999.99')
MAX_TRANSACTION = Decimal('1000000.00')


def generate_transaction_id():

    return 'TXN' + uuid4().hex.upper()


def generate_reference_number():

    return 'REF' + uuid4().hex.upper()


@transaction.atomic
def process_money_transaction(
    user,
    account_number,
    amount,
    transaction_type,
    description=''
):

    if (
        not isinstance(amount, Decimal)
        or not amount.is_finite()
        or amount <= 0
        or amount > MAX_TRANSACTION
        or amount != amount.quantize(Decimal('0.01'))
    ):
        raise ValidationError('Invalid transaction amount.')

    if transaction_type not in ['deposit', 'withdrawal']:
        raise ValidationError('Invalid transaction type.')

    try:

        account = Account.objects.select_for_update().get(
            account_number=account_number,
            customer__user=user
        )

    except Account.DoesNotExist:

        raise ValidationError('Bank account not found.')

    if not account.customer.is_kyc_verified:

        raise ValidationError(
            'Complete your KYC verification first.'
        )

    if account.status != 'active':

        raise ValidationError(
            'Transactions are allowed only on active accounts.'
        )

    if account.account_type not in ['savings', 'current']:

        raise ValidationError(
            'This account type does not support direct deposits or withdrawals.'
        )

    if transaction_type == 'deposit':

        new_balance = account.balance + amount

        if new_balance > MAX_BALANCE:

            raise ValidationError(
                'Maximum account balance exceeded.'
            )

        from_account = ''
        to_account = account.account_number

        default_description = 'Demo cash deposit'

    else:

        if amount > account.balance:

            raise ValidationError(
                'Insufficient account balance.'
            )

        new_balance = account.balance - amount

        from_account = account.account_number
        to_account = ''

        default_description = 'Demo cash withdrawal'

    account.balance = new_balance

    account.save(
        update_fields=['balance', 'updated_at']
    )

    transaction_record = Transaction.objects.create(
        transaction_id=generate_transaction_id(),
        account=account,
        transaction_type=transaction_type,
        amount=amount,
        balance_after=new_balance,
        status='completed',
        description=description or default_description,
        reference_number=generate_reference_number(),
        from_account=from_account,
        to_account=to_account
    )

    return transaction_record


from .models import Customer, Beneficiary


# ==========================================
# ADD BENEFICIARY
# ==========================================

@transaction.atomic
def add_beneficiary(user, account_number, nickname):

    customer = Customer.objects.select_for_update().get(
        user=user
    )

    if not customer.is_kyc_verified:

        raise ValidationError(
            'Complete your KYC verification first.'
        )

    try:

        receiver = Account.objects.select_for_update().get(
            account_number=account_number
        )

    except Account.DoesNotExist:

        raise ValidationError(
            'Beneficiary account does not exist.'
        )

    if receiver.status != 'active':

        raise ValidationError(
            'Beneficiary account is not active.'
        )

    if receiver.account_type not in ['savings', 'current']:

        raise ValidationError(
            'This beneficiary account type is not supported.'
        )

    if not receiver.customer.is_kyc_verified:

        raise ValidationError(
            'Beneficiary account is not eligible for transfers.'
        )

    beneficiary, created = Beneficiary.objects.get_or_create(
        customer=customer,
        beneficiary_account=receiver,
        defaults={
            'nickname': nickname
        }
    )

    if not created:

        raise ValidationError(
            'This beneficiary has already been added.'
        )

    return beneficiary


# ==========================================
# FUND TRANSFER SERVICE
# ==========================================

@transaction.atomic
def process_fund_transfer(
    user,
    from_account_id,
    beneficiary_id,
    amount,
    description=''
):

    if (
        not isinstance(amount, Decimal)
        or not amount.is_finite()
        or amount <= 0
        or amount > MAX_TRANSACTION
        or amount != amount.quantize(Decimal('0.01'))
    ):

        raise ValidationError(
            'Invalid transfer amount.'
        )

    customer = Customer.objects.select_for_update().get(
        user=user
    )

    if not customer.is_kyc_verified:

        raise ValidationError(
            'Complete your KYC verification first.'
        )

    try:

        beneficiary = Beneficiary.objects.select_for_update().get(
            pk=beneficiary_id,
            customer=customer
        )

    except Beneficiary.DoesNotExist:

        raise ValidationError(
            'Invalid beneficiary.'
        )

    to_account_id = beneficiary.beneficiary_account_id

    if from_account_id == to_account_id:

        raise ValidationError(
            'Cannot transfer money to the same account.'
        )

    # Lock both accounts in a consistent order.

    locked_accounts = list(
        Account.objects.select_for_update()
        .filter(
            pk__in=[from_account_id, to_account_id]
        )
        .order_by('pk')
    )

    accounts = {
        account.pk: account
        for account in locked_accounts
    }

    sender = accounts.get(from_account_id)
    receiver = accounts.get(to_account_id)

    if sender is None or receiver is None:

        raise ValidationError(
            'Sender or receiver account not found.'
        )

    if sender.customer_id != customer.pk:

        raise ValidationError(
            'Invalid sender account.'
        )

    if sender.status != 'active' or receiver.status != 'active':

        raise ValidationError(
            'Both accounts must be active.'
        )

    if sender.account_type not in ['savings', 'current']:

        raise ValidationError(
            'Sender account type is not supported.'
        )

    if receiver.account_type not in ['savings', 'current']:

        raise ValidationError(
            'Receiver account type is not supported.'
        )

    if not receiver.customer.is_kyc_verified:

        raise ValidationError(
            'Receiver account is not eligible for transfers.'
        )

    if sender.balance < amount:

        raise ValidationError(
            'Insufficient account balance.'
        )

    if receiver.balance + amount > MAX_BALANCE:

        raise ValidationError(
            'Receiver maximum account balance exceeded.'
        )

    # Update both account balances.

    sender.balance -= amount
    receiver.balance += amount

    sender.save(
        update_fields=['balance', 'updated_at']
    )

    receiver.save(
        update_fields=['balance', 'updated_at']
    )

    # Shared reference number for both transaction records.

    reference_number = generate_reference_number()

    # Sender debit record.

    debit_transaction = Transaction.objects.create(
        transaction_id=generate_transaction_id(),
        account=sender,
        transaction_type='transfer',
        amount=amount,
        balance_after=sender.balance,
        status='completed',
        description=(
            description or
            f'Fund transfer to {receiver.account_number}'
        ),
        reference_number=reference_number,
        from_account=sender.account_number,
        to_account=receiver.account_number
    )

    # Receiver credit record.

    Transaction.objects.create(
        transaction_id=generate_transaction_id(),
        account=receiver,
        transaction_type='transfer',
        amount=amount,
        balance_after=receiver.balance,
        status='completed',
        description=(
            description or
            f'Fund transfer from {sender.account_number}'
        ),
        reference_number=reference_number,
        from_account=sender.account_number,
        to_account=receiver.account_number
    )

    return debit_transaction
