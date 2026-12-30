
# ==========================================
# PYTHON IMPORTS
# ==========================================

import uuid

from datetime import datetime
from decimal import Decimal


# ==========================================
# DJANGO IMPORTS
# ==========================================

from django.shortcuts import render, redirect

from django.contrib import messages

from django.contrib.auth import login, logout

from django.contrib.auth.decorators import login_required

from django.db import transaction

from django.db.models import Sum

from django.utils import timezone

from django.views.decorators.http import require_POST


# ==========================================
# LOCAL IMPORTS
# ==========================================

from .forms import (
    CustomerRegistrationForm,
    CustomerLoginForm,
)

from .models import (
    Customer,
    Account,
    Transaction,
    Loan,
)


# ==========================================
# 1. HOME PAGE
# ==========================================

def home(request):

    return render(
        request,
        'accounts/home.html'
    )


# ==========================================
# 2. CUSTOMER REGISTRATION
# ==========================================

def register_view(request):

    if request.user.is_authenticated:

        return redirect('accounts:home')

    if request.method == 'POST':

        form = CustomerRegistrationForm(request.POST)

        if form.is_valid():

            with transaction.atomic():

                # Create Django user

                user = form.save(commit=False)

                user.first_name = form.cleaned_data['first_name']

                user.last_name = form.cleaned_data['last_name']

                user.email = form.cleaned_data['email']

                user.save()


                # Generate unique customer ID

                customer_id = (
                    'CUST' + uuid.uuid4().hex[:12].upper()
                )

                while Customer.objects.filter(
                    customer_id=customer_id
                ).exists():

                    customer_id = (
                        'CUST' + uuid.uuid4().hex[:12].upper()
                    )


                # Create customer profile

                Customer.objects.create(

                    user=user,

                    customer_id=customer_id,

                    phone=form.cleaned_data['phone'],

                    date_of_birth=form.cleaned_data['date_of_birth'],

                    gender=form.cleaned_data['gender'],

                    address=form.cleaned_data['address'],

                    occupation=form.cleaned_data['occupation'],

                    annual_income=form.cleaned_data['annual_income'],

                    is_kyc_verified=False,

                )


            messages.success(

                request,

                f'Registration successful! '
                f'Your Customer ID is {customer_id}. '
                f'Please log in to continue.'

            )

            return redirect('accounts:login')

        else:

            messages.error(
                request,
                'Please correct the errors below.'
            )

    else:

        form = CustomerRegistrationForm()

    return render(

        request,

        'accounts/register.html',

        {'form': form}

    )


# ==========================================
# 3. CUSTOMER LOGIN
# ==========================================

def login_view(request):

    if request.user.is_authenticated:

        if Customer.objects.filter(
            user=request.user
        ).exists():

            return redirect('accounts:dashboard')

        if request.user.is_staff:

            return redirect('admin:index')

        return redirect('accounts:home')


    if request.method == 'POST':

        form = CustomerLoginForm(
            request=request,
            data=request.POST
        )

        if form.is_valid():

            user = form.get_user()

            login(request, user)

            messages.success(

                request,

                f'Welcome back, '
                f'{user.first_name or user.username}!'

            )

            if Customer.objects.filter(
                user=user
            ).exists():

                return redirect('accounts:dashboard')

            if user.is_staff:

                return redirect('admin:index')

            return redirect('accounts:home')

        else:

            messages.error(

                request,

                'Invalid username or password.'

            )

    else:

        form = CustomerLoginForm(request=request)

    return render(

        request,

        'accounts/login.html',

        {'form': form}

    )


# ==========================================
# 4. TRANSACTION DIRECTION HELPER
# ==========================================

def get_transaction_direction(txn):

    credit_types = {

        'deposit',

        'transfer_credit',

        'loan_disbursement',

        'interest',

        'interest_credit',

    }

    debit_types = {

        'withdrawal',

        'transfer_debit',

        'loan_repayment',

        'fee',

        'charge',

    }

    if txn.transaction_type in credit_types:

        return 'credit'

    if txn.transaction_type in debit_types:

        return 'debit'


    # Handle fund transfers

    if txn.transaction_type == 'transfer':

        account_number = str(
            txn.account.account_number
        )

        from_account = str(txn.from_account)

        to_account = str(txn.to_account)

        if from_account == account_number:

            return 'debit'

        if to_account == account_number:

            return 'credit'


    # Unknown transaction type

    return None


# ==========================================
# 5. CUSTOMER DASHBOARD
# ==========================================

@login_required(login_url='accounts:login')
def dashboard_view(request):

    # ======================================
    # GET CURRENT CUSTOMER
    # ======================================

    customer = Customer.objects.filter(

        user=request.user

    ).first()

    if customer is None:

        messages.warning(

            request,

            'A customer profile is required '
            'to access the dashboard.'

        )

        if request.user.is_staff:

            return redirect('admin:index')

        return redirect('accounts:home')


    # ======================================
    # CUSTOMER BANK ACCOUNTS
    # ======================================

    accounts = Account.objects.filter(

        customer=customer

    )

    active_accounts = accounts.filter(

        status='active'

    )


    # ======================================
    # TOTAL ACCOUNT BALANCE
    # ======================================

    total_balance = active_accounts.aggregate(

        total=Sum('balance')

    )['total'] or Decimal('0.00')


    # ======================================
    # ACCOUNT COUNTS
    # ======================================

    account_count = accounts.count()

    active_account_count = active_accounts.count()


    # ======================================
    # CUSTOMER TRANSACTIONS
    # ======================================

    transactions = Transaction.objects.filter(

        account__customer=customer

    )

    completed_transactions = transactions.filter(

        status='completed'

    )

    transaction_count = transactions.count()


    # ======================================
    # RECENT FIVE TRANSACTIONS
    # ======================================

    recent_transactions = transactions.select_related(

        'account'

    ).order_by(

        '-created_at', '-pk'

    )[:5]


    # ======================================
    # TOTAL CREDIT AND DEBIT VARIABLES
    # ======================================

    total_credits = Decimal('0.00')

    total_debits = Decimal('0.00')


    # ======================================
    # LAST SIX CALENDAR MONTHS
    # ======================================

    today = timezone.localdate()

    monthly_data = {}

    for offset in range(5, -1, -1):

        month_index = (

            today.year * 12

            + today.month

            - 1

            - offset

        )

        year, month = divmod(month_index, 12)

        month += 1

        month_label = datetime(

            year,

            month,

            1

        ).strftime('%b %Y')

        monthly_data[(year, month)] = {

            'label': month_label,

            'credits': Decimal('0.00'),

            'debits': Decimal('0.00'),

        }


    # ======================================
    # CALCULATE CREDITS AND DEBITS
    # ======================================

    for txn in completed_transactions.select_related(
        'account'
    ).iterator():

        direction = get_transaction_direction(txn)

        amount = abs(txn.amount)

        txn_date = txn.created_at

        if timezone.is_aware(txn_date):

            txn_date = timezone.localtime(txn_date)

        month_key = (

            txn_date.year,

            txn_date.month

        )


        # Incoming money

        if direction == 'credit':

            total_credits += amount

            if month_key in monthly_data:

                monthly_data[month_key]['credits'] += amount


        # Outgoing money

        elif direction == 'debit':

            total_debits += amount

            if month_key in monthly_data:

                monthly_data[month_key]['debits'] += amount


    # ======================================
    # PREPARE CASH FLOW CHART DATA
    # ======================================

    cash_flow_data = {

        'labels': [

            item['label']

            for item in monthly_data.values()

        ],

        'credits': [

            float(item['credits'])

            for item in monthly_data.values()

        ],

        'debits': [

            float(item['debits'])

            for item in monthly_data.values()

        ],

    }


    # ======================================
    # ACCOUNT BALANCE DISTRIBUTION
    # ======================================

    account_distribution = {}

    for account in active_accounts:

        account_type = account.get_account_type_display()

        if account_type not in account_distribution:

            account_distribution[account_type] = Decimal('0.00')

        account_distribution[account_type] += account.balance


    # ======================================
    # PREPARE ACCOUNT DISTRIBUTION CHART
    # ======================================

    account_chart_data = {

        'labels': list(

            account_distribution.keys()

        ),

        'balances': [

            float(balance)

            for balance in account_distribution.values()

        ],

    }


    # ======================================
    # CUSTOMER LOANS
    # ======================================

    loans = Loan.objects.filter(

        customer=customer

    )

    active_loans = loans.filter(

        status='active'

    ).count()


    # ======================================
    # DASHBOARD TEMPLATE CONTEXT
    # ======================================

    context = {

        'customer': customer,

        'accounts': accounts,

        'total_balance': total_balance,

        'account_count': account_count,

        'active_account_count': active_account_count,

        'total_credits': total_credits,

        'total_debits': total_debits,

        'transaction_count': transaction_count,

        'recent_transactions': recent_transactions,

        'loans': loans,

        'active_loans': active_loans,

        'cash_flow_data': cash_flow_data,

        'account_chart_data': account_chart_data,

    }


    # ======================================
    # RENDER DASHBOARD
    # ======================================

    return render(

        request,

        'accounts/dashboard.html',

        context

    )


# ==========================================
# 6. CUSTOMER LOGOUT
# ==========================================

@login_required(login_url='accounts:login')
@require_POST
def logout_view(request):

    logout(request)

    messages.success(

        request,

        'You have been logged out successfully.'

    )

    return redirect('accounts:login')

from decimal import Decimal
from uuid import uuid4

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction, IntegrityError
from django.shortcuts import render, redirect, get_object_or_404

from .models import Customer, Account
from .forms import BankAccountCreationForm


# ==========================================
# GENERATE UNIQUE ACCOUNT NUMBER
# ==========================================

def generate_account_number():

    return 'BS' + uuid4().hex[:16].upper()


# ==========================================
# CUSTOMER BANK ACCOUNTS
# ==========================================

@login_required
def account_list_view(request):

    customer = get_object_or_404(
        Customer,
        user=request.user
    )

    accounts = Account.objects.filter(
        customer=customer
    ).order_by('-created_at')

    context = {
        'customer': customer,
        'accounts': accounts,
    }

    return render(
        request,
        'accounts/account_list.html',
        context
    )


# ==========================================
# CREATE BANK ACCOUNT
# ==========================================

@login_required
def create_account_view(request):

    customer = get_object_or_404(
        Customer,
        user=request.user
    )

    if not customer.is_kyc_verified:

        messages.warning(
            request,
            'Complete your KYC verification before opening an account.'
        )

        return redirect('accounts:account_list')

    form = BankAccountCreationForm(
        request.POST if request.method == 'POST' else None
    )

    if request.method == 'POST' and form.is_valid():

        account_type = form.cleaned_data['account_type']

        interest_rates = {
            'savings': Decimal('4.50'),
            'current': Decimal('0.00'),
        }

        try:

            with transaction.atomic():

                customer = Customer.objects.select_for_update().get(
                    pk=customer.pk
                )

                if not customer.is_kyc_verified:

                    messages.warning(
                        request,
                        'KYC verification is required.'
                    )

                    return redirect('accounts:account_list')

                account = Account.objects.create(
                    customer=customer,
                    account_number=generate_account_number(),
                    account_type=account_type,
                    balance=Decimal('0.00'),
                    status='active',
                    interest_rate=interest_rates[account_type]
                )

            messages.success(
                request,
                'Your bank account has been created successfully!'
            )

            return redirect(
                'accounts:account_detail',
                account_number=account.account_number
            )

        except IntegrityError:

            messages.error(
                request,
                'Unable to create account. Please try again.'
            )

    return render(
        request,
        'accounts/create_account.html',
        {
            'form': form,
            'customer': customer
        }
    )


# ==========================================
# INDIVIDUAL ACCOUNT DETAILS
# ==========================================

@login_required
def account_detail_view(request, account_number):

    account = get_object_or_404(
        Account.objects.select_related('customer'),
        account_number=account_number,
        customer__user=request.user
    )

    recent_transactions = account.transactions.all().order_by(
        '-created_at', '-pk'
    )[:10]

    context = {
        'account': account,
        'customer': account.customer,
        'recent_transactions': recent_transactions,
    }

    return render(
        request,
        'accounts/account_detail.html',
        context
    )

from django.core.exceptions import ValidationError
from django.db import DatabaseError

from .forms import MoneyTransactionForm
from .services import process_money_transaction


# ==========================================
# COMMON MONEY TRANSACTION VIEW
# ==========================================

def money_transaction_view(
    request,
    account_number,
    transaction_type
):

    account = get_object_or_404(
        Account,
        account_number=account_number,
        customer__user=request.user
    )

    if not account.customer.is_kyc_verified:

        messages.error(
            request,
            'Complete your KYC verification first.'
        )

        return redirect(
            'accounts:account_detail',
            account_number=account_number
        )

    if account.status != 'active':

        messages.error(
            request,
            'This bank account is not active.'
        )

        return redirect(
            'accounts:account_detail',
            account_number=account_number
        )

    if account.account_type not in ['savings', 'current']:

        messages.error(
            request,
            'This account type does not support this transaction.'
        )

        return redirect(
            'accounts:account_detail',
            account_number=account_number
        )

    form = MoneyTransactionForm(
        request.POST if request.method == 'POST' else None
    )

    if request.method == 'POST' and form.is_valid():

        try:

            transaction_record = process_money_transaction(
                user=request.user,
                account_number=account_number,
                amount=form.cleaned_data['amount'],
                transaction_type=transaction_type,
                description=form.cleaned_data['description']
            )

            if transaction_type == 'deposit':

                messages.success(
                    request,
                    f'₹{transaction_record.amount:,.2f} deposited successfully!'
                )

            else:

                messages.success(
                    request,
                    f'₹{transaction_record.amount:,.2f} withdrawn successfully!'
                )

            return redirect(
                'accounts:account_detail',
                account_number=account_number
            )

        except ValidationError as error:

            form.add_error(
                None,
                error
            )

        except DatabaseError:

            form.add_error(
                None,
                'Transaction could not be completed. Please try again.'
            )

    account.refresh_from_db()

    context = {
        'account': account,
        'form': form,
        'transaction_type': transaction_type,
        'page_title': (
            'Deposit Money'
            if transaction_type == 'deposit'
            else 'Withdraw Money'
        )
    }

    return render(
        request,
        'accounts/money_transaction.html',
        context
    )


# ==========================================
# DEPOSIT MONEY
# ==========================================

@login_required
def deposit_view(request, account_number):

    return money_transaction_view(
        request,
        account_number,
        'deposit'
    )


# ==========================================
# WITHDRAW MONEY
# ==========================================

@login_required
def withdraw_view(request, account_number):

    return money_transaction_view(
        request,
        account_number,
        'withdrawal'
    )

from django.views.decorators.http import require_POST

from .models import Beneficiary

from .forms import BeneficiaryForm, FundTransferForm

from .services import (
    add_beneficiary,
    process_fund_transfer
)


# ==========================================
# BENEFICIARY LIST
# ==========================================

@login_required
def beneficiary_list_view(request):

    customer = get_object_or_404(
        Customer,
        user=request.user
    )

    beneficiaries = Beneficiary.objects.filter(
        customer=customer
    ).select_related(
        'beneficiary_account',
        'beneficiary_account__customer__user'
    )

    return render(
        request,
        'accounts/beneficiary_list.html',
        {
            'customer': customer,
            'beneficiaries': beneficiaries
        }
    )


# ==========================================
# ADD BENEFICIARY
# ==========================================

@login_required
def add_beneficiary_view(request):

    customer = get_object_or_404(
        Customer,
        user=request.user
    )

    if not customer.is_kyc_verified:

        messages.warning(
            request,
            'Complete your KYC verification first.'
        )

        return redirect(
            'accounts:beneficiary_list'
        )

    form = BeneficiaryForm(
        request.POST if request.method == 'POST' else None
    )

    if request.method == 'POST' and form.is_valid():

        try:

            beneficiary = add_beneficiary(
                user=request.user,
                account_number=form.cleaned_data['account_number'],
                nickname=form.cleaned_data['nickname']
            )

            messages.success(
                request,
                f'{beneficiary.nickname} added successfully!'
            )

            return redirect(
                'accounts:beneficiary_list'
            )

        except ValidationError as error:

            form.add_error(None, error)

        except DatabaseError:

            form.add_error(
                None,
                'Unable to add beneficiary. Please try again.'
            )

    return render(
        request,
        'accounts/add_beneficiary.html',
        {
            'form': form
        }
    )


# ==========================================
# REMOVE BENEFICIARY
# ==========================================

@login_required
@require_POST
def remove_beneficiary_view(request, beneficiary_id):

    beneficiary = get_object_or_404(
        Beneficiary,
        pk=beneficiary_id,
        customer__user=request.user
    )

    nickname = beneficiary.nickname

    beneficiary.delete()

    messages.success(
        request,
        f'{nickname} removed successfully.'
    )

    return redirect(
        'accounts:beneficiary_list'
    )


# ==========================================
# FUND TRANSFER
# ==========================================

@login_required
def fund_transfer_view(request):

    customer = get_object_or_404(
        Customer,
        user=request.user
    )

    if not customer.is_kyc_verified:

        messages.warning(
            request,
            'Complete your KYC verification first.'
        )

        return redirect(
            'accounts:dashboard'
        )

    form = FundTransferForm(
        request.POST if request.method == 'POST' else None,
        customer=customer
    )

    if request.method == 'POST' and form.is_valid():

        try:

            transaction_record = process_fund_transfer(
                user=request.user,
                from_account_id=form.cleaned_data['from_account'].pk,
                beneficiary_id=form.cleaned_data['beneficiary'].pk,
                amount=form.cleaned_data['amount'],
                description=form.cleaned_data['description']
            )

            messages.success(
                request,
                f'₹{transaction_record.amount:,.2f} '
                f'transferred successfully!'
            )

            return redirect(
                'accounts:transfer_success',
                transaction_id=transaction_record.transaction_id
            )

        except ValidationError as error:

            form.add_error(None, error)

        except DatabaseError:

            form.add_error(
                None,
                'Transfer could not be completed. Please try again.'
            )

    return render(
        request,
        'accounts/fund_transfer.html',
        {
            'form': form,
            'customer': customer,
            'has_beneficiaries': (
                form.fields['beneficiary'].queryset.exists()
            ),
            'has_accounts': (
                form.fields['from_account'].queryset.exists()
            )
        }
    )


# ==========================================
# TRANSFER SUCCESS RECEIPT
# ==========================================

@login_required
def transfer_success_view(request, transaction_id):

    transaction_record = get_object_or_404(
        Transaction.objects.select_related('account'),
        transaction_id=transaction_id,
        account__customer__user=request.user,
        transaction_type='transfer',
        status='completed'
    )

    if (
        transaction_record.from_account
        != transaction_record.account.account_number
    ):

        from django.http import Http404

        raise Http404('Transfer receipt not found.')

    return render(
        request,
        'accounts/transfer_success.html',
        {
            'txn': transaction_record
        }
    )

import csv

from django.core.paginator import Paginator
from django.http import HttpResponse
from django.utils import timezone
from django.views.decorators.cache import never_cache

from .forms import TransactionFilterForm

from .statement_services import (
    get_filtered_transactions,
    get_transaction_summary,
    prepare_transaction_rows,
    get_transaction_direction,
    safe_csv_text
)


# ==========================================
# TRANSACTION HISTORY
# ==========================================

@login_required
@never_cache
def transaction_history_view(request):

    customer = get_object_or_404(
        Customer,
        user=request.user
    )

    form = TransactionFilterForm(
        request.GET,
        customer=customer
    )

    if form.is_valid():

        transactions = get_filtered_transactions(
            customer,
            form.cleaned_data
        )

    else:

        transactions = Transaction.objects.none()

    summary = get_transaction_summary(
        transactions
    )

    paginator = Paginator(
        transactions,
        10
    )

    page_obj = paginator.get_page(
        request.GET.get('page')
    )

    rows = prepare_transaction_rows(
        page_obj.object_list
    )

    query_params = request.GET.copy()

    query_params.pop('page', None)

    context = {

        'customer': customer,

        'form': form,

        'rows': rows,

        'page_obj': page_obj,

        'summary': summary,

        'filter_query': query_params.urlencode(),

    }

    return render(
        request,
        'accounts/transaction_history.html',
        context
    )


# ==========================================
# PRINTABLE BANK STATEMENT
# ==========================================

@login_required
@never_cache
def bank_statement_view(request):

    customer = get_object_or_404(
        Customer,
        user=request.user
    )

    form = TransactionFilterForm(
        request.GET,
        customer=customer
    )

    if not form.is_valid():

        messages.error(
            request,
            'Please provide valid statement filters.'
        )

        return redirect(
            'accounts:transaction_history'
        )

    transactions = get_filtered_transactions(
        customer,
        form.cleaned_data
    )

    if transactions.count() > 5000:

        messages.warning(
            request,
            'Select a smaller date range to generate a statement.'
        )

        return redirect(
            'accounts:transaction_history'
        )

    summary = get_transaction_summary(
        transactions
    )

    rows = prepare_transaction_rows(
        transactions
    )

    query_params = request.GET.copy()

    query_params.pop('page', None)

    context = {

        'customer': customer,

        'selected_account': form.cleaned_data.get(
            'account'
        ),

        'start_date': form.cleaned_data.get(
            'start_date'
        ),

        'end_date': form.cleaned_data.get(
            'end_date'
        ),

        'selected_type': form.cleaned_data.get(
            'transaction_type'
        ),

        'selected_status': form.cleaned_data.get(
            'status'
        ),

        'selected_search': form.cleaned_data.get(
            'search'
        ),

        'generated_at': timezone.now(),

        'rows': rows,

        'summary': summary,

        'filter_query': query_params.urlencode(),

    }

    return render(
        request,
        'accounts/bank_statement.html',
        context
    )


# ==========================================
# DOWNLOAD CSV STATEMENT
# ==========================================

@login_required
@never_cache
def download_statement_csv(request):

    customer = get_object_or_404(
        Customer,
        user=request.user
    )

    form = TransactionFilterForm(
        request.GET,
        customer=customer
    )

    if not form.is_valid():

        messages.error(
            request,
            'Invalid statement filters.'
        )

        return redirect(
            'accounts:transaction_history'
        )

    transactions = get_filtered_transactions(
        customer,
        form.cleaned_data
    )

    if transactions.count() > 5000:

        messages.warning(
            request,
            'Select a smaller date range to download your statement.'
        )

        return redirect(
            'accounts:transaction_history'
        )

    filename = (
        f'BankSphere_Statement_'
        f'{timezone.localdate():%Y%m%d}.csv'
    )

    response = HttpResponse(
        content_type='text/csv; charset=utf-8'
    )

    response['Content-Disposition'] = (
        f'attachment; filename="{filename}"'
    )

    # UTF-8 BOM for Microsoft Excel compatibility.

    response.write('\ufeff')

    writer = csv.writer(response)

    writer.writerow([

        'Transaction ID',

        'Date and Time',

        'Account Number',

        'Transaction Type',

        'Description',

        'Reference Number',

        'From Account',

        'To Account',

        'Transaction Amount (INR)',

        'Credit (INR)',

        'Debit (INR)',

        'Balance After (INR)',

        'Status',

    ])

    for txn in transactions.iterator(chunk_size=500):

        direction = get_transaction_direction(txn)

        credit = (
            txn.amount
            if direction == 'credit'
            else Decimal('0.00')
        )

        debit = (
            txn.amount
            if direction == 'debit'
            else Decimal('0.00')
        )

        writer.writerow([

            safe_csv_text(txn.transaction_id),

            timezone.localtime(
                txn.created_at
            ).strftime('%d-%m-%Y %H:%M:%S'),

            safe_csv_text(
                txn.account.account_number
            ),

            safe_csv_text(
                txn.get_transaction_type_display()
            ),

            safe_csv_text(txn.description),

            safe_csv_text(txn.reference_number),

            safe_csv_text(txn.from_account),

            safe_csv_text(txn.to_account),

            f'{txn.amount:.2f}',

            f'{credit:.2f}',

            f'{debit:.2f}',

            f'{txn.balance_after:.2f}',

            safe_csv_text(
                txn.get_status_display()
            ),

        ])

    return response

from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import DatabaseError
from django.db.models import Sum
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from django.views.decorators.cache import never_cache
from django.utils import timezone

from .models import Customer, Loan, LoanPayment
from .forms import LoanApplicationForm

from .loan_services import (
    LOAN_INTEREST_RATES,
    apply_for_loan,
    pay_loan_emi
)


# LOAN LIST

@login_required
@never_cache
def loan_list_view(request):

    customer = get_object_or_404(
        Customer,
        user=request.user
    )

    loans = Loan.objects.filter(
        customer=customer
    ).select_related('account')

    active_loans = loans.filter(
        status__in=['active', 'disbursed']
    )

    total_borrowed = loans.filter(
        status__in=['active', 'disbursed', 'closed']
    ).aggregate(
        total=Sum('loan_amount')
    )['total'] or Decimal('0.00')

    total_paid = LoanPayment.objects.filter(
        loan__customer=customer,
        is_paid=True
    ).aggregate(
        total=Sum('amount')
    )['total'] or Decimal('0.00')

    return render(
        request,
        'accounts/loan_list.html',
        {
            'customer': customer,
            'loans': loans,
            'active_count': active_loans.count(),
            'pending_count': loans.filter(
                status='pending'
            ).count(),
            'total_borrowed': total_borrowed,
            'total_paid': total_paid
        }
    )


# APPLY FOR LOAN

@login_required
@never_cache
def apply_loan_view(request):

    customer = get_object_or_404(
        Customer,
        user=request.user
    )

    if not customer.is_kyc_verified:

        messages.warning(
            request,
            'Complete your KYC verification first.'
        )

        return redirect('accounts:loan_list')

    form = LoanApplicationForm(
        request.POST if request.method == 'POST' else None,
        customer=customer
    )

    if request.method == 'POST' and form.is_valid():

        try:

            loan = apply_for_loan(
                user=request.user,
                account_id=form.cleaned_data['account'].pk,
                loan_type=form.cleaned_data['loan_type'],
                amount=form.cleaned_data['loan_amount'],
                tenure_months=form.cleaned_data['tenure_months'],
                purpose=form.cleaned_data['purpose']
            )

            messages.success(
                request,
                'Loan application submitted successfully!'
            )

            return redirect(
                'accounts:loan_detail',
                loan_id=loan.pk
            )

        except ValidationError as error:

            form.add_error(None, error)

        except DatabaseError:

            form.add_error(
                None,
                'Unable to submit application. Try again.'
            )

    return render(
        request,
        'accounts/apply_loan.html',
        {
            'form': form,
            'interest_rates': {
                key: str(value)
                for key, value in LOAN_INTEREST_RATES.items()
            }
        }
    )


# LOAN DETAILS

@login_required
@never_cache
def loan_detail_view(request, loan_id):

    loan = get_object_or_404(
        Loan.objects.select_related('account'),
        pk=loan_id,
        customer__user=request.user
    )

    payments = LoanPayment.objects.filter(
        loan=loan
    ).order_by('due_date', 'pk')

    total_paid = payments.filter(
        is_paid=True
    ).aggregate(
        total=Sum('amount')
    )['total'] or Decimal('0.00')

    outstanding = payments.filter(
        is_paid=False
    ).aggregate(
        total=Sum('amount')
    )['total'] or Decimal('0.00')

    next_payment = payments.filter(
        is_paid=False
    ).first()

    paid_count = payments.filter(
        is_paid=True
    ).count()

    payment_count = payments.count()

    progress = (
        round(paid_count / payment_count * 100)
        if payment_count else 0
    )

    return render(
        request,
        'accounts/loan_detail.html',
        {
            'loan': loan,
            'payments': payments,
            'total_paid': total_paid,
            'outstanding': outstanding,
            'next_payment': next_payment,
            'paid_count': paid_count,
            'payment_count': payment_count,
            'progress': progress,
            'today': timezone.localdate()
        }
    )


# PAY EMI

@login_required
@require_POST
def pay_emi_view(request, loan_id, payment_id):

    loan = get_object_or_404(
        Loan,
        pk=loan_id,
        customer__user=request.user
    )

    try:

        payment = pay_loan_emi(
            user=request.user,
            loan_id=loan.pk,
            payment_id=payment_id
        )

        messages.success(
            request,
            f'EMI of ₹{payment.amount:,.2f} paid successfully!'
        )

    except ValidationError as error:

        messages.error(
            request,
            ' '.join(error.messages)
        )

    except DatabaseError:

        messages.error(
            request,
            'Payment failed. Please try again.'
        )

    return redirect(
        'accounts:loan_detail',
        loan_id=loan.pk
    )

from decimal import Decimal

from django.http import FileResponse
from django.db.models import Sum
from django.db import DatabaseError
from django.core.exceptions import ValidationError
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST
from django.utils import timezone

from .models import Customer, FixedDeposit

from .forms import (
    FixedDepositForm,
    TransactionFilterForm
)

from .fd_services import (
    FD_INTEREST_RATES,
    create_fixed_deposit,
    redeem_fixed_deposit
)

from .statement_services import (
    get_filtered_transactions
)

from .report_services import (
    generate_pdf_statement,
    generate_excel_statement
)


# FIXED DEPOSIT LIST

@login_required
@never_cache
def fixed_deposit_list_view(request):

    customer = get_object_or_404(
        Customer,
        user=request.user
    )

    deposits = FixedDeposit.objects.filter(
        customer=customer
    ).select_related('account')

    active_deposits = deposits.filter(
        is_matured=False
    )

    total_invested = active_deposits.aggregate(
        total=Sum('deposit_amount')
    )['total'] or Decimal('0.00')

    total_maturity = active_deposits.aggregate(
        total=Sum('maturity_amount')
    )['total'] or Decimal('0.00')

    context = {

        'customer': customer,

        'deposits': deposits,

        'active_count': active_deposits.count(),

        'total_invested': total_invested,

        'total_maturity': total_maturity,

        'total_interest': (
            total_maturity - total_invested
        ),

        'today': timezone.localdate(),

    }

    return render(
        request,
        'accounts/fixed_deposit_list.html',
        context
    )


# CREATE FIXED DEPOSIT

@login_required
@never_cache
def create_fixed_deposit_view(request):

    customer = get_object_or_404(
        Customer,
        user=request.user
    )

    if not customer.is_kyc_verified:

        messages.warning(
            request,
            'Complete your KYC verification first.'
        )

        return redirect(
            'accounts:fixed_deposit_list'
        )

    form = FixedDepositForm(
        request.POST if request.method == 'POST' else None,
        customer=customer
    )

    if request.method == 'POST' and form.is_valid():

        try:

            fd = create_fixed_deposit(
                user=request.user,
                account_id=form.cleaned_data['account'].pk,
                amount=form.cleaned_data['deposit_amount'],
                tenure_months=form.cleaned_data['tenure_months']
            )

            messages.success(
                request,
                'Fixed deposit created successfully!'
            )

            return redirect(
                'accounts:fixed_deposit_detail',
                fd_id=fd.pk
            )

        except ValidationError as error:

            form.add_error(None, error)

        except DatabaseError:

            form.add_error(
                None,
                'Unable to create fixed deposit. Try again.'
            )

    return render(
        request,
        'accounts/create_fixed_deposit.html',
        {
            'form': form,
            'interest_rates': {
                str(key): str(value)
                for key, value in FD_INTEREST_RATES.items()
            }
        }
    )


# FIXED DEPOSIT DETAILS

@login_required
@never_cache
def fixed_deposit_detail_view(request, fd_id):

    fd = get_object_or_404(
        FixedDeposit.objects.select_related('account'),
        pk=fd_id,
        customer__user=request.user
    )

    today = timezone.localdate()

    total_days = max(
        (fd.maturity_date - fd.start_date).days,
        1
    )

    elapsed_days = max(
        (today - fd.start_date).days,
        0
    )

    progress = min(
        round(elapsed_days / total_days * 100),
        100
    )

    context = {

        'fd': fd,

        'interest': (
            fd.maturity_amount - fd.deposit_amount
        ),

        'days_remaining': max(
            (fd.maturity_date - today).days,
            0
        ),

        'progress': progress,

        'can_redeem': (
            not fd.is_matured
            and today >= fd.maturity_date
        ),

    }

    return render(
        request,
        'accounts/fixed_deposit_detail.html',
        context
    )


# REDEEM FIXED DEPOSIT

@login_required
@require_POST
def redeem_fixed_deposit_view(request, fd_id):

    fd = get_object_or_404(
        FixedDeposit,
        pk=fd_id,
        customer__user=request.user
    )

    try:

        redeem_fixed_deposit(
            user=request.user,
            fd_id=fd.pk
        )

        messages.success(
            request,
            f'Fixed deposit redeemed successfully! '
            f'₹{fd.maturity_amount:,.2f} credited.'
        )

    except ValidationError as error:

        messages.error(
            request,
            ' '.join(error.messages)
        )

    except DatabaseError:

        messages.error(
            request,
            'Redemption failed. Please try again.'
        )

    return redirect(
        'accounts:fixed_deposit_detail',
        fd_id=fd.pk
    )


# PDF BANK STATEMENT

@login_required
@never_cache
def download_statement_pdf(request):

    customer = get_object_or_404(
        Customer,
        user=request.user
    )

    form = TransactionFilterForm(
        request.GET,
        customer=customer
    )

    if not form.is_valid():

        messages.error(
            request,
            'Invalid statement filters.'
        )

        return redirect(
            'accounts:transaction_history'
        )

    transactions = get_filtered_transactions(
        customer,
        form.cleaned_data
    )

    if transactions.count() > 5000:

        messages.warning(
            request,
            'Select a smaller date range.'
        )

        return redirect(
            'accounts:transaction_history'
        )

    buffer = generate_pdf_statement(
        customer,
        transactions
    )

    filename = (
        f'BankSphere_Statement_'
        f'{timezone.localdate():%Y%m%d}.pdf'
    )

    return FileResponse(
        buffer,
        as_attachment=True,
        filename=filename,
        content_type='application/pdf'
    )


# EXCEL BANK STATEMENT

@login_required
@never_cache
def download_statement_excel(request):

    customer = get_object_or_404(
        Customer,
        user=request.user
    )

    form = TransactionFilterForm(
        request.GET,
        customer=customer
    )

    if not form.is_valid():

        messages.error(
            request,
            'Invalid statement filters.'
        )

        return redirect(
            'accounts:transaction_history'
        )

    transactions = get_filtered_transactions(
        customer,
        form.cleaned_data
    )

    if transactions.count() > 5000:

        messages.warning(
            request,
            'Select a smaller date range.'
        )

        return redirect(
            'accounts:transaction_history'
        )

    buffer = generate_excel_statement(
        customer,
        transactions
    )

    filename = (
        f'BankSphere_Statement_'
        f'{timezone.localdate():%Y%m%d}.xlsx'
    )

    return FileResponse(
        buffer,
        as_attachment=True,
        filename=filename,
        content_type=(
            'application/vnd.openxmlformats-officedocument.'
            'spreadsheetml.sheet'
        )
    )
