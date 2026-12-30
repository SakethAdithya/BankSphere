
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
