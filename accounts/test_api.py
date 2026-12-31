from datetime import date
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import Client

from rest_framework.test import APITestCase
from rest_framework import status

from .models import (
    Customer,
    Account,
    Transaction,
    Beneficiary,
)

from .services import (
    process_money_transaction,
    process_fund_transfer,
)


class BankingAPITests(APITestCase):

    @classmethod
    def setUpTestData(cls):

        cls.user1 = User.objects.create_user(
            username='test_rahul',
            password='TestBank@12345'
        )

        cls.user2 = User.objects.create_user(
            username='test_priya',
            password='TestBank@12345'
        )

        cls.customer1 = Customer.objects.create(
            user=cls.user1,
            customer_id='TEST001',
            phone='9000000001',
            address='Hyderabad',
            date_of_birth=date(2000, 1, 1),
            gender='male',
            occupation='Engineer',
            annual_income=Decimal('500000.00'),
            is_kyc_verified=True
        )

        cls.customer2 = Customer.objects.create(
            user=cls.user2,
            customer_id='TEST002',
            phone='9000000002',
            address='Hyderabad',
            date_of_birth=date(2000, 1, 1),
            gender='female',
            occupation='Engineer',
            annual_income=Decimal('500000.00'),
            is_kyc_verified=True
        )

        cls.account1 = Account.objects.create(
            customer=cls.customer1,
            account_number='BS900001',
            account_type='savings',
            balance=Decimal('1000.00'),
            status='active'
        )

        cls.account2 = Account.objects.create(
            customer=cls.customer2,
            account_number='BS900002',
            account_type='savings',
            balance=Decimal('1000.00'),
            status='active'
        )

        cls.transaction1 = Transaction.objects.create(
            transaction_id='TESTTXN001',
            account=cls.account1,
            transaction_type='deposit',
            amount=Decimal('1000.00'),
            balance_after=Decimal('1000.00'),
            status='completed',
            description='Test deposit'
        )

        cls.transaction2 = Transaction.objects.create(
            transaction_id='TESTTXN002',
            account=cls.account2,
            transaction_type='deposit',
            amount=Decimal('1000.00'),
            balance_after=Decimal('1000.00'),
            status='completed',
            description='Test deposit'
        )

        cls.beneficiary = Beneficiary.objects.create(
            customer=cls.customer1,
            beneficiary_account=cls.account2,
            nickname='Priya'
        )

    # TEST 1: Authentication required

    def test_unauthenticated_access(self):

        response = self.client.get('/api/accounts/')

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN
        )

    # TEST 2: Customer login

    def test_customer_login(self):

        logged_in = self.client.login(
            username='test_rahul',
            password='TestBank@12345'
        )

        self.assertTrue(logged_in)

    # TEST 3: Customer profile

    def test_customer_profile(self):

        self.client.force_login(self.user1)

        response = self.client.get('/api/profile/')

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data['customer_id'],
            'TEST001'
        )

        self.assertNotIn('password', response.data)

    # TEST 4: Account ownership

    def test_account_list(self):

        self.client.force_login(self.user1)

        response = self.client.get('/api/accounts/')

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data['count'], 1)

        self.assertEqual(
            response.data['results'][0]['account_number'],
            'BS900001'
        )

    # TEST 5: Prevent access to another account

    def test_other_customer_account_blocked(self):

        self.client.force_login(self.user1)

        response = self.client.get(
            f'/api/accounts/{self.account2.pk}/'
        )

        self.assertEqual(response.status_code, 404)

    # TEST 6: Transaction ownership

    def test_transaction_list(self):

        self.client.force_login(self.user1)

        response = self.client.get('/api/transactions/')

        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.data['count'], 1)

        self.assertEqual(
            response.data['results'][0]['transaction_id'],
            'TESTTXN001'
        )

    # TEST 7: Prevent access to another transaction

    def test_other_customer_transaction_blocked(self):

        self.client.force_login(self.user1)

        response = self.client.get(
            f'/api/transactions/{self.transaction2.pk}/'
        )

        self.assertEqual(response.status_code, 404)

    # TEST 8: Protected API endpoints

    def test_customer_endpoints(self):

        self.client.force_login(self.user1)

        endpoints = [
            '/api/loans/',
            '/api/loan-payments/',
            '/api/fixed-deposits/',
            '/api/beneficiaries/',
        ]

        for endpoint in endpoints:

            with self.subTest(endpoint=endpoint):

                response = self.client.get(endpoint)

                self.assertEqual(response.status_code, 200)

    # TEST 9: Prevent direct balance modification

    def test_direct_balance_modification_blocked(self):

        self.client.force_login(self.user1)

        response = self.client.patch(
            f'/api/accounts/{self.account1.pk}/',
            {'balance': '999999.00'},
            format='json'
        )

        self.assertEqual(response.status_code, 405)

        self.account1.refresh_from_db()

        self.assertEqual(
            self.account1.balance,
            Decimal('1000.00')
        )

    # TEST 10: Deposit functionality

    def test_deposit(self):

        process_money_transaction(
            self.user1,
            self.account1.account_number,
            Decimal('500.00'),
            'deposit',
            'Test deposit'
        )

        self.account1.refresh_from_db()

        self.assertEqual(
            self.account1.balance,
            Decimal('1500.00')
        )

    # TEST 11: Withdrawal functionality

    def test_withdrawal(self):

        process_money_transaction(
            self.user1,
            self.account1.account_number,
            Decimal('200.00'),
            'withdrawal',
            'Test withdrawal'
        )

        self.account1.refresh_from_db()

        self.assertEqual(
            self.account1.balance,
            Decimal('800.00')
        )

    # TEST 12: Insufficient balance validation

    def test_insufficient_balance(self):

        with self.assertRaises(
            (ValueError, ValidationError)
        ):

            process_money_transaction(
                self.user1,
                self.account1.account_number,
                Decimal('5000.00'),
                'withdrawal',
                'Invalid withdrawal'
            )

        self.account1.refresh_from_db()

        self.assertEqual(
            self.account1.balance,
            Decimal('1000.00')
        )

    # TEST 13: Fund transfer functionality

    def test_fund_transfer(self):

        process_fund_transfer(
            self.user1,
            self.account1.pk,
            self.beneficiary.pk,
            Decimal('250.00'),
            'Test transfer'
        )

        self.account1.refresh_from_db()
        self.account2.refresh_from_db()

        self.assertEqual(
            self.account1.balance,
            Decimal('750.00')
        )

        self.assertEqual(
            self.account2.balance,
            Decimal('1250.00')
        )

        self.assertEqual(
            Transaction.objects.filter(
                transaction_type='transfer',
                status='completed'
            ).count(),
            2
        )

    # TEST 14: CSRF protection

    def test_csrf_protection(self):

        client = Client(enforce_csrf_checks=True)

        client.force_login(self.user1)

        response = client.post(
            f'/accounts/{self.account1.account_number}/deposit/',
            {'amount': '100.00'}
        )

        self.assertEqual(response.status_code, 403)

    # TEST 15: Block users without customer profiles

    def test_non_customer_access(self):

        user = User.objects.create_user(
            username='non_customer',
            password='TestBank@12345'
        )

        self.client.force_login(user)

        response = self.client.get('/api/accounts/')

        self.assertEqual(response.status_code, 403)

    # TEST 16: Sensitive response caching protection

    def test_private_cache_control(self):

        self.client.force_login(self.user1)

        response = self.client.get('/api/accounts/')

        self.assertIn('no-store', response['Cache-Control'])