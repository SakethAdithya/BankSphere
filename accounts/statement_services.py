
from decimal import Decimal

from django.db.models import Q, F, Sum

from .models import Transaction


CREDIT_TYPES = [
    'deposit',
    'interest',
    'loan_disbursement'
]

DEBIT_TYPES = [
    'withdrawal',
    'fee',
    'loan_repayment'
]


def get_filtered_transactions(customer, filters):

    transactions = Transaction.objects.filter(
        account__customer=customer
    ).select_related('account')

    account = filters.get('account')
    transaction_type = filters.get('transaction_type')
    status = filters.get('status')
    start_date = filters.get('start_date')
    end_date = filters.get('end_date')
    search = filters.get('search')

    if account:

        transactions = transactions.filter(
            account=account
        )

    if transaction_type:

        transactions = transactions.filter(
            transaction_type=transaction_type
        )

    if status:

        transactions = transactions.filter(
            status=status
        )

    if start_date:

        transactions = transactions.filter(
            created_at__date__gte=start_date
        )

    if end_date:

        transactions = transactions.filter(
            created_at__date__lte=end_date
        )

    if search:

        transactions = transactions.filter(

            Q(transaction_id__icontains=search) |
            Q(reference_number__icontains=search) |
            Q(description__icontains=search) |
            Q(account__account_number__icontains=search)

        )

    return transactions.order_by(
        '-created_at',
        '-pk'
    )


def get_transaction_direction(txn):

    if txn.status != 'completed':

        return 'neutral'

    if txn.transaction_type in CREDIT_TYPES:

        return 'credit'

    if txn.transaction_type in DEBIT_TYPES:

        return 'debit'

    if txn.transaction_type == 'transfer':

        if txn.from_account == txn.account.account_number:

            return 'debit'

        if txn.to_account == txn.account.account_number:

            return 'credit'

    return 'neutral'


def get_transaction_summary(transactions):

    completed = transactions.filter(
        status='completed'
    )

    credit_condition = (

        Q(transaction_type__in=CREDIT_TYPES) |

        Q(
            transaction_type='transfer',
            to_account=F('account__account_number')
        )

    )

    debit_condition = (

        Q(transaction_type__in=DEBIT_TYPES) |

        Q(
            transaction_type='transfer',
            from_account=F('account__account_number')
        )

    )

    totals = completed.aggregate(

        total_credits=Sum(
            'amount',
            filter=credit_condition
        ),

        total_debits=Sum(
            'amount',
            filter=debit_condition
        )

    )

    total_credits = (
        totals['total_credits'] or Decimal('0.00')
    )

    total_debits = (
        totals['total_debits'] or Decimal('0.00')
    )

    return {

        'total_transactions': transactions.count(),

        'total_credits': total_credits,

        'total_debits': total_debits,

        'net_cash_flow': total_credits - total_debits,

    }


def prepare_transaction_rows(transactions):

    rows = []

    for txn in transactions:

        direction = get_transaction_direction(txn)

        rows.append({

            'txn': txn,

            'direction': direction,

            'credit': (
                txn.amount
                if direction == 'credit'
                else Decimal('0.00')
            ),

            'debit': (
                txn.amount
                if direction == 'debit'
                else Decimal('0.00')
            ),

        })

    return rows


def safe_csv_text(value):

    value = str(value or '')

    if value.lstrip().startswith(
        ('=', '+', '-', '@')
    ) or value.startswith(('\t', '\r', '\n')):

        return "'" + value

    return value
