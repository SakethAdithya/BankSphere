
from decimal import Decimal
from uuid import uuid4

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.db import transaction, IntegrityError
from django.db.models import Sum
from django.shortcuts import render, redirect
from django.views.decorators.http import require_POST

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
# GENERATE UNIQUE CUSTOMER ID
# ==========================================

def generate_customer_id():

    while True:

        customer_id = 'CUST' + uuid4().hex[:12].upper()

        if not Customer.objects.filter(
            customer_id=customer_id
        ).exists():

            return customer_id


# ==========================================
# HOME PAGE
# ==========================================

def home(request):

    return render(
        request,
        'accounts/home.html'
    )


# ==========================================
# CUSTOMER REGISTRATION
# ==========================================

def register_view(request):

    if request.user.is_authenticated:
        return redirect('accounts:dashboard')

    if request.method == 'POST':

        form = CustomerRegistrationForm(request.POST)

        if form.is_valid():

            try:

                with transaction.atomic():

                    # Create Django authentication user
                    user = form.save()

                    # Create banking customer profile
                    customer = Customer.objects.create(
                        user=user,
                        customer_id=generate_customer_id(),
                        phone=form.cleaned_data['phone'],
                        address=form.cleaned_data['address'],
                        date_of_birth=form.cleaned_data[
                            'date_of_birth'
                        ],
                        gender=form.cleaned_data['gender'],
                        occupation=form.cleaned_data[
                            'occupation'
                        ],
                        annual_income=form.cleaned_data[
                            'annual_income'
                        ],
                        is_kyc_verified=False,
                    )

                messages.success(
                    request,
                    f'Registration successful! '
                    f'Your Customer ID is '
                    f'{customer.customer_id}. '
                    f'Please log in to continue.'
                )

                return redirect('accounts:login')

            except IntegrityError:

                form.add_error(
                    None,
                    'Registration could not be completed. '
                    'Please check your details and try again.'
                )

    else:

        form = CustomerRegistrationForm()

    return render(
        request,
        'accounts/register.html',
        {'form': form}
    )


# ==========================================
# CUSTOMER LOGIN
# ==========================================

def login_view(request):

    if request.user.is_authenticated:
        return redirect('accounts:dashboard')

    if request.method == 'POST':

        form = CustomerLoginForm(
            request,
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

            return redirect('accounts:dashboard')

    else:

        form = CustomerLoginForm(request)

    return render(
        request,
        'accounts/login.html',
        {'form': form}
    )


# ==========================================
# CUSTOMER DASHBOARD
# ==========================================

@login_required
def dashboard_view(request):

    customer = Customer.objects.filter(
        user=request.user
    ).first()

    if customer is None:

        messages.warning(
            request,
            'A customer profile is required '
            'to access the banking dashboard.'
        )

        return redirect('accounts:home')

    # Retrieve only the logged-in customer's accounts
    accounts = Account.objects.filter(
        customer=customer
    )

    # Calculate total balance across active accounts
    total_balance = accounts.filter(
        status='active'
    ).aggregate(
        total=Sum('balance')
    )['total'] or Decimal('0.00')

    # Retrieve customer's recent transactions
    recent_transactions = Transaction.objects.filter(
        account__customer=customer
    ).select_related(
        'account'
    ).order_by(
        '-created_at'
    )[:5]

    # Count active loans
    active_loans = Loan.objects.filter(
        customer=customer,
        status='active'
    ).count()

    context = {
        'customer': customer,
        'accounts': accounts,
        'total_balance': total_balance,
        'account_count': accounts.count(),
        'active_loans': active_loans,
        'recent_transactions': recent_transactions,
    }

    return render(
        request,
        'accounts/dashboard.html',
        context
    )


# ==========================================
# CUSTOMER LOGOUT
# ==========================================

@login_required
@require_POST
def logout_view(request):

    logout(request)

    messages.success(
        request,
        'You have been logged out successfully.'
    )

    return redirect('accounts:login')
