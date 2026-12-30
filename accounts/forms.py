
import re
from datetime import date
from decimal import Decimal

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import (
    UserCreationForm,
    AuthenticationForm,
)
from django.utils import timezone

from .models import Customer


User = get_user_model()


# ==========================================
# CUSTOMER REGISTRATION FORM
# ==========================================

class CustomerRegistrationForm(UserCreationForm):

    first_name = forms.CharField(
        max_length=150,
        required=True,
        label='First Name'
    )

    last_name = forms.CharField(
        max_length=150,
        required=True,
        label='Last Name'
    )

    email = forms.EmailField(
        required=True,
        label='Email Address'
    )

    phone = forms.CharField(
        max_length=15,
        required=True,
        label='Phone Number'
    )

    address = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 3}),
        required=True,
        label='Residential Address'
    )

    date_of_birth = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date'}),
        required=True,
        label='Date of Birth'
    )

    gender = forms.ChoiceField(
        choices=[('', 'Select Gender')] + Customer.GENDER_CHOICES,
        required=True,
        label='Gender'
    )

    occupation = forms.CharField(
        max_length=100,
        required=False,
        label='Occupation'
    )

    annual_income = forms.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal('0.00'),
        required=False,
        label='Annual Income (INR)'
    )

    class Meta:
        model = User

        fields = (
            'first_name',
            'last_name',
            'username',
            'email',
            'phone',
            'date_of_birth',
            'gender',
            'address',
            'occupation',
            'annual_income',
            'password1',
            'password2',
        )

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        placeholders = {
            'first_name': 'Enter first name',
            'last_name': 'Enter last name',
            'username': 'Choose a username',
            'email': 'Enter email address',
            'phone': 'Enter 10-digit mobile number',
            'address': 'Enter residential address',
            'occupation': 'Enter your occupation',
            'annual_income': 'Enter annual income',
            'password1': 'Create a strong password',
            'password2': 'Confirm your password',
        }

        for name, field in self.fields.items():

            if isinstance(field.widget, forms.Select):
                field.widget.attrs['class'] = 'form-select'
            else:
                field.widget.attrs['class'] = 'form-control'

            if name in placeholders:
                field.widget.attrs['placeholder'] = (
                    placeholders[name]
                )

        self.fields['date_of_birth'].widget.attrs['max'] = (
            timezone.localdate().isoformat()
        )

        self.fields['annual_income'].widget.attrs['step'] = '0.01'

    # Validate email address
    def clean_email(self):

        email = self.cleaned_data['email'].strip().lower()

        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                'An account with this email already exists.'
            )

        return email

    # Validate Indian mobile number
    def clean_phone(self):

        phone = self.cleaned_data['phone'].strip()

        if not re.fullmatch(r'[6-9][0-9]{9}', phone):
            raise forms.ValidationError(
                'Enter a valid 10-digit Indian mobile number.'
            )

        return phone

    # Validate date of birth
    def clean_date_of_birth(self):

        dob = self.cleaned_data['date_of_birth']
        today = timezone.localdate()

        if dob > today:
            raise forms.ValidationError(
                'Date of birth cannot be in the future.'
            )

        age = today.year - dob.year - (
            (today.month, today.day) < (dob.month, dob.day)
        )

        if age < 18:
            raise forms.ValidationError(
                'You must be at least 18 years old to register.'
            )

        return dob

    # Handle optional annual income
    def clean_annual_income(self):

        income = self.cleaned_data.get('annual_income')

        if income is None:
            return Decimal('0.00')

        return income


# ==========================================
# CUSTOMER LOGIN FORM
# ==========================================

class CustomerLoginForm(AuthenticationForm):

    username = forms.CharField(
        widget=forms.TextInput(
            attrs={
                'class': 'form-control',
                'placeholder': 'Enter your username',
                'autofocus': True,
                'autocomplete': 'username',
            }
        )
    )

    password = forms.CharField(
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                'class': 'form-control',
                'placeholder': 'Enter your password',
                'autocomplete': 'current-password',
            }
        )
    )

    def confirm_login_allowed(self, user):

        super().confirm_login_allowed(user)

        if not Customer.objects.filter(user=user).exists():
            raise forms.ValidationError(
                'This account does not have a customer profile.',
                code='no_customer_profile'
            )
from django import forms


class BankAccountCreationForm(forms.Form):

    account_type = forms.ChoiceField(
        choices=[
            ('savings', 'Savings Account'),
            ('current', 'Current Account'),
        ],
        widget=forms.Select(
            attrs={'class': 'form-select'}
        ),
        label='Account Type'
    )

    accept_terms = forms.BooleanField(
        required=True,
        label='I accept the terms of this demonstration banking system.',
        widget=forms.CheckboxInput(
            attrs={'class': 'form-check-input'}
        )
    )
from decimal import Decimal
from django import forms


class MoneyTransactionForm(forms.Form):

    amount = forms.DecimalField(
        max_digits=15,
        decimal_places=2,
        min_value=Decimal('0.01'),
        max_value=Decimal('1000000.00'),
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter amount',
            'step': '0.01',
            'min': '0.01'
        })
    )

    description = forms.CharField(
        max_length=250,
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'placeholder': 'Enter transaction description (optional)',
            'rows': 3
        })
    )
    

from decimal import Decimal
from django import forms

from .models import Account, Beneficiary


class BeneficiaryForm(forms.Form):

    account_number = forms.CharField(
        max_length=20,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter beneficiary account number'
        })
    )

    nickname = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter beneficiary nickname'
        })
    )

    def clean_account_number(self):

        return self.cleaned_data['account_number'].strip().upper()


class FundTransferForm(forms.Form):

    from_account = forms.ModelChoiceField(
        queryset=Account.objects.none(),
        empty_label='Select sender account',
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )

    beneficiary = forms.ModelChoiceField(
        queryset=Beneficiary.objects.none(),
        empty_label='Select beneficiary',
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )

    amount = forms.DecimalField(
        max_digits=15,
        decimal_places=2,
        min_value=Decimal('0.01'),
        max_value=Decimal('1000000.00'),
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter transfer amount',
            'step': '0.01',
            'min': '0.01'
        })
    )

    description = forms.CharField(
        max_length=250,
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'placeholder': 'Enter transfer description',
            'rows': 3
        })
    )

    def __init__(self, *args, customer=None, **kwargs):

        super().__init__(*args, **kwargs)

        if customer is not None:

            self.fields['from_account'].queryset = (
                Account.objects.filter(
                    customer=customer,
                    status='active',
                    account_type__in=['savings', 'current']
                )
            )

            self.fields['beneficiary'].queryset = (
                Beneficiary.objects.filter(
                    customer=customer,
                    beneficiary_account__status='active',
                    beneficiary_account__account_type__in=[
                        'savings', 'current'
                    ]
                ).select_related('beneficiary_account')
            )

        self.fields['from_account'].label_from_instance = (
            lambda account:
            f'{account.account_number} - '
            f'{account.get_account_type_display()} '
            f'(₹{account.balance:,.2f})'
        )

        self.fields['beneficiary'].label_from_instance = (
            lambda beneficiary:
            f'{beneficiary.nickname} - '
            f'{beneficiary.beneficiary_account.account_number}'
        )

    def clean(self):

        cleaned_data = super().clean()

        from_account = cleaned_data.get('from_account')
        beneficiary = cleaned_data.get('beneficiary')

        if from_account and beneficiary:

            if from_account.pk == beneficiary.beneficiary_account_id:

                raise forms.ValidationError(
                    'Sender and receiver accounts must be different.'
                )

        return cleaned_data

class TransactionFilterForm(forms.Form):

    account = forms.ModelChoiceField(
        queryset=Account.objects.none(),
        required=False,
        empty_label='All Accounts',
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )

    transaction_type = forms.ChoiceField(
        choices=[
            ('', 'All Transaction Types'),
            ('deposit', 'Deposit'),
            ('withdrawal', 'Withdrawal'),
            ('transfer', 'Transfer'),
            ('loan_disbursement', 'Loan Disbursement'),
            ('loan_repayment', 'Loan Repayment'),
            ('interest', 'Interest'),
            ('fee', 'Fee'),
        ],
        required=False,
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )

    status = forms.ChoiceField(
        choices=[
            ('', 'All Statuses'),
            ('completed', 'Completed'),
            ('pending', 'Pending'),
            ('failed', 'Failed'),
        ],
        required=False,
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )

    start_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )

    end_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )

    search = forms.CharField(
        required=False,
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search ID, reference or description'
        })
    )

    def __init__(self, *args, customer=None, **kwargs):

        super().__init__(*args, **kwargs)

        if customer is not None:

            self.fields['account'].queryset = (
                Account.objects.filter(
                    customer=customer
                ).order_by('account_number')
            )

        self.fields['account'].label_from_instance = (
            lambda account:
            f'{account.account_number} - '
            f'{account.get_account_type_display()}'
        )

    def clean(self):

        cleaned_data = super().clean()

        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')

        if start_date and end_date:

            if start_date > end_date:

                raise forms.ValidationError(
                    'Start date cannot be after end date.'
                )

        return cleaned_data

from decimal import Decimal
from django import forms
from .models import Account, Loan


class LoanApplicationForm(forms.Form):

    account = forms.ModelChoiceField(
        queryset=Account.objects.none(),
        empty_label='Select Bank Account',
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )

    loan_type = forms.ChoiceField(
        choices=Loan.LOAN_TYPES,
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )

    loan_amount = forms.DecimalField(
        max_digits=15,
        decimal_places=2,
        min_value=Decimal('1000.00'),
        max_value=Decimal('5000000.00'),
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter loan amount',
            'step': '0.01'
        })
    )

    tenure_months = forms.IntegerField(
        min_value=6,
        max_value=360,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter tenure in months'
        })
    )

    purpose = forms.CharField(
        max_length=500,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 4,
            'placeholder': 'Enter loan purpose'
        })
    )

    def __init__(self, *args, customer=None, **kwargs):

        super().__init__(*args, **kwargs)

        if customer is not None:

            self.fields['account'].queryset = (
                Account.objects.filter(
                    customer=customer,
                    status='active',
                    account_type__in=['savings', 'current']
                )
            )

        self.fields['account'].label_from_instance = (
            lambda account:
            f'{account.account_number} - '
            f'{account.get_account_type_display()}'
        )

from decimal import Decimal
from django import forms
from .models import Account


class FixedDepositForm(forms.Form):

    account = forms.ModelChoiceField(
        queryset=Account.objects.none(),
        empty_label='Select Bank Account',
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )

    deposit_amount = forms.DecimalField(
        max_digits=15,
        decimal_places=2,
        min_value=Decimal('1000.00'),
        max_value=Decimal('1000000.00'),
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter deposit amount',
            'step': '0.01'
        })
    )

    tenure_months = forms.ChoiceField(
        choices=[
            ('6', '6 Months'),
            ('12', '1 Year'),
            ('24', '2 Years'),
            ('36', '3 Years'),
            ('60', '5 Years'),
        ],
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )

    accept_terms = forms.BooleanField(
        required=True,
        label='I accept the fixed deposit terms',
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        })
    )

    def __init__(self, *args, customer=None, **kwargs):

        super().__init__(*args, **kwargs)

        if customer is not None:

            self.fields['account'].queryset = (
                Account.objects.filter(
                    customer=customer,
                    status='active',
                    account_type__in=['savings', 'current']
                )
            )

        self.fields['account'].label_from_instance = (
            lambda account:
            f'{account.account_number} - '
            f'Available: Rs. {account.balance:,.2f}'
        )

    def clean_tenure_months(self):

        return int(self.cleaned_data['tenure_months'])
