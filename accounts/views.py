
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
