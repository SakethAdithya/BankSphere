
from decimal import Decimal

from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator


# ==================================================
# 1. CUSTOMER MODEL
# ==================================================

class Customer(models.Model):

    GENDER_CHOICES = [
        ('male', 'Male'),
        ('female', 'Female'),
        ('other', 'Other'),
        ('not_disclosed', 'Prefer not to say'),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='customer_profile'
    )

    customer_id = models.CharField(
        max_length=20,
        unique=True
    )

    phone = models.CharField(max_length=15)
    address = models.TextField()
    date_of_birth = models.DateField()

    gender = models.CharField(
        max_length=20,
        choices=GENDER_CHOICES
    )

    occupation = models.CharField(
        max_length=100,
        blank=True
    )

    annual_income = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))]
    )

    is_kyc_verified = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} ({self.customer_id})"

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Customer'
        verbose_name_plural = 'Customers'


# ==================================================
# 2. ACCOUNT MODEL
# ==================================================

class Account(models.Model):

    ACCOUNT_TYPES = [
        ('savings', 'Savings Account'),
        ('current', 'Current Account'),
        ('fixed', 'Fixed Deposit'),
        ('recurring', 'Recurring Deposit'),
    ]

    STATUS_CHOICES = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('suspended', 'Suspended'),
        ('closed', 'Closed'),
    ]

    account_number = models.CharField(
        max_length=20,
        unique=True
    )

    customer = models.ForeignKey(
        Customer,
        on_delete=models.PROTECT,
        related_name='accounts'
    )

    account_type = models.CharField(
        max_length=20,
        choices=ACCOUNT_TYPES,
        default='savings'
    )

    balance = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))]
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='active'
    )

    interest_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('4.50'),
        validators=[MinValueValidator(Decimal('0.00'))]
    )

    opening_date = models.DateField(auto_now_add=True)

    closing_date = models.DateField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.account_number} - {self.customer}"

    class Meta:
        ordering = ['-created_at']

        constraints = [
            models.CheckConstraint(
                check=models.Q(balance__gte=0),
                name='account_balance_non_negative'
            )
        ]


# ==================================================
# 3. TRANSACTION MODEL
# ==================================================

class Transaction(models.Model):

    TRANSACTION_TYPES = [
        ('deposit', 'Deposit'),
        ('withdrawal', 'Withdrawal'),
        ('transfer', 'Transfer'),
        ('loan_disbursement', 'Loan Disbursement'),
        ('loan_repayment', 'Loan Repayment'),
        ('interest', 'Interest Credit'),
        ('fee', 'Service Fee'),
    ]

    TRANSACTION_STATUS = [
        ('pending', 'Pending'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
        ('cancelled', 'Cancelled'),
    ]

    transaction_id = models.CharField(
        max_length=50,
        unique=True
    )

    account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        related_name='transactions'
    )

    transaction_type = models.CharField(
        max_length=20,
        choices=TRANSACTION_TYPES
    )

    amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )

    balance_after = models.DecimalField(
        max_digits=15,
        decimal_places=2
    )

    status = models.CharField(
        max_length=20,
        choices=TRANSACTION_STATUS,
        default='pending'
    )

    description = models.TextField()

    reference_number = models.CharField(
        max_length=50,
        blank=True
    )

    from_account = models.CharField(
        max_length=20,
        blank=True
    )

    to_account = models.CharField(
        max_length=20,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.transaction_id} - {self.transaction_type} - {self.amount}"

    class Meta:
        ordering = ['-created_at']

        constraints = [
            models.CheckConstraint(
                check=models.Q(amount__gt=0),
                name='transaction_amount_positive'
            )
        ]


# ==================================================
# 4. LOAN MODEL
# ==================================================

class Loan(models.Model):

    LOAN_TYPES = [
        ('personal', 'Personal Loan'),
        ('home', 'Home Loan'),
        ('auto', 'Auto Loan'),
        ('education', 'Education Loan'),
        ('business', 'Business Loan'),
    ]

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('disbursed', 'Disbursed'),
        ('active', 'Active'),
        ('closed', 'Closed'),
    ]

    customer = models.ForeignKey(
        Customer,
        on_delete=models.PROTECT,
        related_name='loans'
    )

    account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        related_name='loans'
    )

    loan_type = models.CharField(
        max_length=20,
        choices=LOAN_TYPES
    )

    loan_amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )

    interest_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))]
    )

    tenure_months = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    monthly_installment = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    total_amount_payable = models.DecimalField(
        max_digits=15,
        decimal_places=2
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )

    purpose = models.TextField()

    approved_at = models.DateTimeField(
        null=True,
        blank=True
    )

    disbursed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    closed_at = models.DateTimeField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.customer} - {self.get_loan_type_display()} - {self.loan_amount}"

    class Meta:
        ordering = ['-created_at']

        constraints = [
            models.CheckConstraint(
                check=models.Q(loan_amount__gt=0),
                name='loan_amount_positive'
            ),
            models.CheckConstraint(
                check=models.Q(tenure_months__gt=0),
                name='loan_tenure_positive'
            )
        ]


# ==================================================
# 5. LOAN PAYMENT MODEL
# ==================================================

class LoanPayment(models.Model):

    loan = models.ForeignKey(
        Loan,
        on_delete=models.PROTECT,
        related_name='payments'
    )

    amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )

    payment_date = models.DateField(
        null=True,
        blank=True
    )

    due_date = models.DateField()

    is_paid = models.BooleanField(default=False)

    transaction = models.ForeignKey(
        Transaction,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='loan_payments'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.loan} - {self.amount} - {self.due_date}"

    class Meta:
        ordering = ['due_date']

        constraints = [
            models.CheckConstraint(
                check=models.Q(amount__gt=0),
                name='loan_payment_amount_positive'
            )
        ]


# ==================================================
# 6. FIXED DEPOSIT MODEL
# ==================================================

class FixedDeposit(models.Model):

    customer = models.ForeignKey(
        Customer,
        on_delete=models.PROTECT,
        related_name='fixed_deposits'
    )

    account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        related_name='fixed_deposits'
    )

    deposit_amount = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )

    interest_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))]
    )

    tenure_months = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    maturity_amount = models.DecimalField(
        max_digits=15,
        decimal_places=2
    )

    start_date = models.DateField(auto_now_add=True)
    maturity_date = models.DateField()

    is_matured = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.customer} - {self.deposit_amount}"

    class Meta:
        ordering = ['-created_at']

        constraints = [
            models.CheckConstraint(
                check=models.Q(deposit_amount__gt=0),
                name='fixed_deposit_amount_positive'
            ),
            models.CheckConstraint(
                check=models.Q(tenure_months__gt=0),
                name='fixed_deposit_tenure_positive'
            )
        ]


# ==================================================
# 7. BENEFICIARY MODEL
# ==================================================

class Beneficiary(models.Model):

    customer = models.ForeignKey(
        Customer,
        on_delete=models.PROTECT,
        related_name='beneficiaries'
    )

    beneficiary_account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        related_name='beneficiaries'
    )

    nickname = models.CharField(max_length=100)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.nickname} - {self.beneficiary_account.account_number}"

    class Meta:
        ordering = ['-created_at']

        constraints = [
            models.UniqueConstraint(
                fields=['customer', 'beneficiary_account'],
                name='unique_customer_beneficiary'
            )
        ]


# ==================================================
# 8. BANK BRANCH MODEL
# ==================================================

class Branch(models.Model):

    branch_code = models.CharField(
        max_length=20,
        unique=True
    )

    name = models.CharField(max_length=200)
    address = models.TextField()
    phone = models.CharField(max_length=15)
    email = models.EmailField()
    manager = models.CharField(max_length=100)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.branch_code} - {self.name}"

    class Meta:
        ordering = ['name']
        verbose_name = 'Bank Branch'
        verbose_name_plural = 'Bank Branches'
