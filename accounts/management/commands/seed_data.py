
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from accounts.models import (
    Customer,
    Account,
    Transaction,
    Loan,
    LoanPayment,
    FixedDeposit,
    Beneficiary,
    Branch,
)


User = get_user_model()


# Calculate monthly loan installment
def calculate_emi(principal, annual_rate, months):

    monthly_rate = annual_rate / Decimal('1200')

    if monthly_rate == 0:
        emi = principal / months
    else:
        factor = (Decimal('1') + monthly_rate) ** months

        emi = (
            principal * monthly_rate * factor
        ) / (factor - Decimal('1'))

    return emi.quantize(
        Decimal('0.01'),
        rounding=ROUND_HALF_UP
    )


class Command(BaseCommand):

    help = 'Create sample banking data for BankSphere'

    @transaction.atomic
    def handle(self, *args, **options):

        # Allow sample data only in development mode
        if not settings.DEBUG:
            raise CommandError(
                'Run this command only in local development.'
            )

        self.stdout.write(
            'Creating BankSphere sample data...'
        )

        today = timezone.localdate()

        # ==========================================
        # 1. CREATE BANK BRANCHES
        # ==========================================

        branches = [
            {
                'branch_code': 'BSHYD001',
                'name': 'BankSphere Hyderabad',
                'address': 'Hyderabad, Telangana',
                'phone': '9000000101',
                'email': 'hyderabad@example.com',
                'manager': 'Ramesh Kumar',
            },
            {
                'branch_code': 'BSHYD002',
                'name': 'BankSphere Gachibowli',
                'address': 'Gachibowli, Hyderabad',
                'phone': '9000000102',
                'email': 'gachibowli@example.com',
                'manager': 'Anita Sharma',
            },
        ]

        for data in branches:

            Branch.objects.get_or_create(
                branch_code=data['branch_code'],
                defaults=data,
            )

        self.stdout.write(
            self.style.SUCCESS('Branches ready.')
        )

        # ==========================================
        # 2. CREATE USERS AND CUSTOMERS
        # ==========================================

        customer_data = [
            {
                'username': 'demo_rahul',
                'first_name': 'Rahul',
                'last_name': 'Sharma',
                'email': 'rahul@example.com',
                'customer_id': 'CUST001',
                'phone': '9000000001',
                'address': 'Hyderabad, Telangana',
                'date_of_birth': date(2000, 5, 15),
                'gender': 'male',
                'occupation': 'Software Engineer',
                'annual_income': Decimal('800000.00'),
            },
            {
                'username': 'demo_priya',
                'first_name': 'Priya',
                'last_name': 'Reddy',
                'email': 'priya@example.com',
                'customer_id': 'CUST002',
                'phone': '9000000002',
                'address': 'Secunderabad, Telangana',
                'date_of_birth': date(2001, 8, 20),
                'gender': 'female',
                'occupation': 'Data Analyst',
                'annual_income': Decimal('650000.00'),
            },
            {
                'username': 'demo_arjun',
                'first_name': 'Arjun',
                'last_name': 'Kumar',
                'email': 'arjun@example.com',
                'customer_id': 'CUST003',
                'phone': '9000000003',
                'address': 'Kukatpally, Hyderabad',
                'date_of_birth': date(1998, 3, 10),
                'gender': 'male',
                'occupation': 'Business Owner',
                'annual_income': Decimal('1200000.00'),
            },
        ]

        customers = {}

        for data in customer_data:

            user, user_created = User.objects.get_or_create(
                username=data['username'],
                defaults={
                    'first_name': data['first_name'],
                    'last_name': data['last_name'],
                    'email': data['email'],
                    'is_staff': False,
                    'is_superuser': False,
                }
            )

            if user_created:
                user.set_unusable_password()
                user.save(update_fields=['password'])

            customer, created = Customer.objects.get_or_create(
                customer_id=data['customer_id'],
                defaults={
                    'user': user,
                    'phone': data['phone'],
                    'address': data['address'],
                    'date_of_birth': data['date_of_birth'],
                    'gender': data['gender'],
                    'occupation': data['occupation'],
                    'annual_income': data['annual_income'],
                    'is_kyc_verified': True,
                }
            )

            if customer.user_id != user.pk:
                raise CommandError(
                    'Sample customer ID already belongs '
                    'to another user.'
                )

            customers[data['customer_id']] = customer

        self.stdout.write(
            self.style.SUCCESS('Customers ready.')
        )

        # ==========================================
        # 3. CREATE BANK ACCOUNTS
        # ==========================================

        account_data = [
            {
                'account_number': 'BS100001',
                'customer': customers['CUST001'],
                'account_type': 'savings',
                'interest_rate': Decimal('4.50'),
                'opening_balance': Decimal('25000.00'),
            },
            {
                'account_number': 'BS100002',
                'customer': customers['CUST002'],
                'account_type': 'savings',
                'interest_rate': Decimal('4.50'),
                'opening_balance': Decimal('15000.00'),
            },
            {
                'account_number': 'BS100003',
                'customer': customers['CUST003'],
                'account_type': 'current',
                'interest_rate': Decimal('0.00'),
                'opening_balance': Decimal('50000.00'),
            },
            {
                'account_number': 'BSFD0001',
                'customer': customers['CUST003'],
                'account_type': 'fixed',
                'interest_rate': Decimal('7.00'),
                'opening_balance': Decimal('100000.00'),
            },
        ]

        accounts = {}

        for data in account_data:

            account, created = Account.objects.get_or_create(
                account_number=data['account_number'],
                defaults={
                    'customer': data['customer'],
                    'account_type': data['account_type'],
                    'balance': Decimal('0.00'),
                    'status': 'active',
                    'interest_rate': data['interest_rate'],
                }
            )

            if (
                account.customer_id != data['customer'].pk
                or account.account_type != data['account_type']
            ):
                raise CommandError(
                    'Sample account number is already in use.'
                )

            if created:

                account.balance = data['opening_balance']

                account.save(
                    update_fields=['balance', 'updated_at']
                )

                Transaction.objects.create(
                    transaction_id=(
                        'DEMO-DEP-' + account.account_number
                    ),
                    account=account,
                    transaction_type='deposit',
                    amount=data['opening_balance'],
                    balance_after=account.balance,
                    status='completed',
                    description='Sample opening deposit',
                    reference_number=(
                        'DEMO-OPEN-' + account.account_number
                    ),
                    to_account=account.account_number,
                )

            accounts[data['account_number']] = account

        self.stdout.write(
            self.style.SUCCESS('Accounts and deposits ready.')
        )

        # ==========================================
        # 4. CREATE SAMPLE FUND TRANSFER
        # ==========================================

        transfer_reference = 'DEMO-TRANSFER-001'

        if not Transaction.objects.filter(
            reference_number=transfer_reference
        ).exists():

            sender = Account.objects.select_for_update().get(
                account_number='BS100001'
            )

            receiver = Account.objects.select_for_update().get(
                account_number='BS100002'
            )

            amount = Decimal('5000.00')

            if sender.status != 'active':
                raise CommandError('Sender account is inactive.')

            if receiver.status != 'active':
                raise CommandError('Receiver account is inactive.')

            if sender.balance < amount:
                raise CommandError('Insufficient sample balance.')

            sender.balance -= amount
            receiver.balance += amount

            sender.save(
                update_fields=['balance', 'updated_at']
            )

            receiver.save(
                update_fields=['balance', 'updated_at']
            )

            Transaction.objects.create(
                transaction_id='DEMO-TRF-001-DR',
                account=sender,
                transaction_type='transfer',
                amount=amount,
                balance_after=sender.balance,
                status='completed',
                description='Sample transfer debit',
                reference_number=transfer_reference,
                from_account=sender.account_number,
                to_account=receiver.account_number,
            )

            Transaction.objects.create(
                transaction_id='DEMO-TRF-001-CR',
                account=receiver,
                transaction_type='transfer',
                amount=amount,
                balance_after=receiver.balance,
                status='completed',
                description='Sample transfer credit',
                reference_number=transfer_reference,
                from_account=sender.account_number,
                to_account=receiver.account_number,
            )

        self.stdout.write(
            self.style.SUCCESS('Sample transfer ready.')
        )

        # ==========================================
        # 5. CREATE LOAN APPLICATION
        # ==========================================

        principal = Decimal('100000.00')
        annual_rate = Decimal('10.50')
        tenure = 12

        emi = calculate_emi(
            principal,
            annual_rate,
            tenure
        )

        Loan.objects.get_or_create(
            customer=customers['CUST001'],
            account=accounts['BS100001'],
            purpose='DEMO: Personal loan application',
            defaults={
                'loan_type': 'personal',
                'loan_amount': principal,
                'interest_rate': annual_rate,
                'tenure_months': tenure,
                'monthly_installment': emi,
                'total_amount_payable': emi * tenure,
                'status': 'pending',
            }
        )

        # Create an active education loan

        active_principal = Decimal('60000.00')
        active_emi = Decimal('5000.00')

        active_loan, loan_created = Loan.objects.get_or_create(
            customer=customers['CUST002'],
            account=accounts['BS100002'],
            purpose='DEMO: Active education loan',
            defaults={
                'loan_type': 'education',
                'loan_amount': active_principal,
                'interest_rate': Decimal('0.00'),
                'tenure_months': 12,
                'monthly_installment': active_emi,
                'total_amount_payable': active_principal,
                'status': 'active',
                'approved_at': timezone.now(),
                'disbursed_at': timezone.now(),
            }
        )

        if loan_created:

            loan_account = Account.objects.select_for_update().get(
                pk=active_loan.account_id
            )

            if loan_account.status != 'active':
                raise CommandError(
                    'Loan account must be active.'
                )

            loan_account.balance += active_principal

            loan_account.save(
                update_fields=['balance', 'updated_at']
            )

            Transaction.objects.create(
                transaction_id='DEMO-LOAN-DISB-001',
                account=loan_account,
                transaction_type='loan_disbursement',
                amount=active_principal,
                balance_after=loan_account.balance,
                status='completed',
                description='Sample education loan disbursement',
                reference_number='DEMO-LOAN-001',
                to_account=loan_account.account_number,
            )

            # Create 12 sample monthly installments

            for month in range(1, 13):

                LoanPayment.objects.create(
                    loan=active_loan,
                    amount=active_emi,
                    due_date=today + timedelta(days=30 * month),
                    payment_date=None,
                    is_paid=False,
                )

        self.stdout.write(
            self.style.SUCCESS('Loans and payments ready.')
        )

        # ==========================================
        # 6. CREATE FIXED DEPOSIT
        # ==========================================

        FixedDeposit.objects.get_or_create(
            customer=customers['CUST003'],
            account=accounts['BSFD0001'],
            defaults={
                'deposit_amount': Decimal('100000.00'),
                'interest_rate': Decimal('7.00'),
                'tenure_months': 12,
                'maturity_amount': Decimal('107000.00'),
                'maturity_date': today + timedelta(days=365),
                'is_matured': False,
            }
        )

        self.stdout.write(
            self.style.SUCCESS('Fixed deposit ready.')
        )

        # ==========================================
        # 7. CREATE BENEFICIARIES
        # ==========================================

        Beneficiary.objects.get_or_create(
            customer=customers['CUST001'],
            beneficiary_account=accounts['BS100002'],
            defaults={'nickname': 'Priya'}
        )

        Beneficiary.objects.get_or_create(
            customer=customers['CUST002'],
            beneficiary_account=accounts['BS100001'],
            defaults={'nickname': 'Rahul'}
        )

        self.stdout.write(
            self.style.SUCCESS('Beneficiaries ready.')
        )

        # ==========================================
        # 8. DISPLAY DATABASE SUMMARY
        # ==========================================

        self.stdout.write('')
        self.stdout.write('DATABASE SUMMARY')
        self.stdout.write('-------------------------')

        self.stdout.write(
            f'Customers: {Customer.objects.count()}'
        )

        self.stdout.write(
            f'Accounts: {Account.objects.count()}'
        )

        self.stdout.write(
            f'Transactions: {Transaction.objects.count()}'
        )

        self.stdout.write(
            f'Loans: {Loan.objects.count()}'
        )

        self.stdout.write(
            f'Loan Payments: {LoanPayment.objects.count()}'
        )

        self.stdout.write(
            f'Fixed Deposits: {FixedDeposit.objects.count()}'
        )

        self.stdout.write(
            f'Beneficiaries: {Beneficiary.objects.count()}'
        )

        self.stdout.write(
            f'Branches: {Branch.objects.count()}'
        )

        self.stdout.write('')

        self.stdout.write(
            self.style.SUCCESS(
                'BankSphere sample data created successfully!'
            )
        )
