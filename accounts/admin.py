
from django.contrib import admin

from .models import (
    Customer,
    Account,
    Transaction,
    Loan,
    LoanPayment,
    FixedDeposit,
    Beneficiary,
    Branch,
)


# ==================================================
# ADMIN SITE CUSTOMIZATION
# ==================================================

admin.site.site_header = "BankSphere Administration"
admin.site.site_title = "BankSphere Admin"
admin.site.index_title = "Banking Management Dashboard"


# ==================================================
# 1. CUSTOMER ADMIN
# ==================================================

@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):

    list_display = (
        'customer_id',
        'full_name',
        'phone',
        'occupation',
        'is_kyc_verified',
        'created_at',
    )

    search_fields = (
        'customer_id',
        'user__username',
        'user__first_name',
        'user__last_name',
        'user__email',
        'phone',
    )

    list_filter = (
        'is_kyc_verified',
        'gender',
        'created_at',
    )

    readonly_fields = (
        'created_at',
        'updated_at',
    )

    list_per_page = 20

    fieldsets = (
        ('User Information', {
            'fields': (
                'user',
                'customer_id',
            )
        }),

        ('Personal Information', {
            'fields': (
                'phone',
                'address',
                'date_of_birth',
                'gender',
            )
        }),

        ('Employment Information', {
            'fields': (
                'occupation',
                'annual_income',
            )
        }),

        ('KYC Information', {
            'fields': (
                'is_kyc_verified',
            )
        }),

        ('Record Information', {
            'fields': (
                'created_at',
                'updated_at',
            )
        }),
    )

    @admin.display(description='Customer Name')
    def full_name(self, obj):
        return obj.user.get_full_name() or obj.user.username


# ==================================================
# 2. ACCOUNT ADMIN
# ==================================================

@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):

    list_display = (
        'account_number',
        'customer',
        'account_type',
        'balance',
        'status',
        'interest_rate',
        'opening_date',
    )

    search_fields = (
        'account_number',
        'customer__customer_id',
        'customer__user__first_name',
        'customer__user__last_name',
    )

    list_filter = (
        'account_type',
        'status',
        'opening_date',
    )

    readonly_fields = (
        'balance',
        'opening_date',
        'created_at',
        'updated_at',
    )

    list_per_page = 20

    autocomplete_fields = ('customer',)

    def has_delete_permission(self, request, obj=None):
        return False


# ==================================================
# 3. TRANSACTION ADMIN
# ==================================================

@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):

    list_display = (
        'transaction_id',
        'account',
        'transaction_type',
        'amount',
        'balance_after',
        'status',
        'created_at',
    )

    search_fields = (
        'transaction_id',
        'account__account_number',
        'reference_number',
        'from_account',
        'to_account',
    )

    list_filter = (
        'transaction_type',
        'status',
        'created_at',
    )

    date_hierarchy = 'created_at'

    list_per_page = 25

    readonly_fields = (
        'transaction_id',
        'account',
        'transaction_type',
        'amount',
        'balance_after',
        'status',
        'description',
        'reference_number',
        'from_account',
        'to_account',
        'created_at',
        'updated_at',
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


# ==================================================
# 4. LOAN ADMIN
# ==================================================

@admin.register(Loan)
class LoanAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'customer',
        'loan_type',
        'loan_amount',
        'interest_rate',
        'tenure_months',
        'monthly_installment',
        'status',
    )

    search_fields = (
        'customer__customer_id',
        'customer__user__first_name',
        'customer__user__last_name',
        'account__account_number',
    )

    list_filter = (
        'loan_type',
        'status',
        'created_at',
    )

    readonly_fields = (
        'status',
        'approved_at',
        'disbursed_at',
        'closed_at',
        'created_at',
        'updated_at',
    )

    autocomplete_fields = (
        'customer',
        'account',
    )

    list_per_page = 20

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


# ==================================================
# 5. LOAN PAYMENT ADMIN
# ==================================================

@admin.register(LoanPayment)
class LoanPaymentAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'loan',
        'amount',
        'due_date',
        'payment_date',
        'is_paid',
    )

    search_fields = (
        'loan__customer__customer_id',
        'loan__customer__user__username',
    )

    list_filter = (
        'is_paid',
        'due_date',
        'payment_date',
    )

    readonly_fields = (
        'created_at',
        'updated_at',
    )

    list_per_page = 20

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


# ==================================================
# 6. FIXED DEPOSIT ADMIN
# ==================================================

@admin.register(FixedDeposit)
class FixedDepositAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'customer',
        'deposit_amount',
        'interest_rate',
        'tenure_months',
        'maturity_amount',
        'maturity_date',
        'is_matured',
    )

    search_fields = (
        'customer__customer_id',
        'customer__user__username',
        'account__account_number',
    )

    list_filter = (
        'is_matured',
        'start_date',
        'maturity_date',
    )

    readonly_fields = (
        'start_date',
        'created_at',
        'updated_at',
    )

    list_per_page = 20

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


# ==================================================
# 7. BENEFICIARY ADMIN
# ==================================================

@admin.register(Beneficiary)
class BeneficiaryAdmin(admin.ModelAdmin):

    list_display = (
        'nickname',
        'customer',
        'beneficiary_account',
        'created_at',
    )

    search_fields = (
        'nickname',
        'customer__customer_id',
        'beneficiary_account__account_number',
    )

    autocomplete_fields = (
        'customer',
        'beneficiary_account',
    )

    readonly_fields = ('created_at',)

    list_per_page = 20


# ==================================================
# 8. BRANCH ADMIN
# ==================================================

@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):

    list_display = (
        'branch_code',
        'name',
        'manager',
        'phone',
        'email',
    )

    search_fields = (
        'branch_code',
        'name',
        'manager',
        'address',
    )

    readonly_fields = (
        'created_at',
        'updated_at',
    )

    list_per_page = 20

from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from django.db import DatabaseError

from .models import Loan, LoanPayment

from .loan_services import (
    approve_loan,
    reject_loan,
    disburse_loan
)


if admin.site.is_registered(Loan):
    admin.site.unregister(Loan)

if admin.site.is_registered(LoanPayment):
    admin.site.unregister(LoanPayment)


class LoanPaymentInline(admin.TabularInline):

    model = LoanPayment

    extra = 0

    can_delete = False

    fields = (
        'due_date',
        'amount',
        'is_paid',
        'payment_date',
        'transaction'
    )

    readonly_fields = fields

    def has_add_permission(self, request, obj=None):

        return False


@admin.register(Loan)
class LoanManagementAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'customer',
        'loan_type',
        'loan_amount',
        'interest_rate',
        'tenure_months',
        'monthly_installment',
        'status',
        'created_at'
    )

    list_filter = (
        'status',
        'loan_type',
        'created_at'
    )

    search_fields = (
        'customer__customer_id',
        'customer__user__username',
        'account__account_number'
    )

    readonly_fields = (
        'customer',
        'account',
        'loan_type',
        'loan_amount',
        'interest_rate',
        'tenure_months',
        'monthly_installment',
        'total_amount_payable',
        'purpose',
        'status',
        'approved_at',
        'disbursed_at',
        'closed_at',
        'created_at',
        'updated_at'
    )

    inlines = [LoanPaymentInline]

    actions = [
        'approve_selected_loans',
        'reject_selected_loans',
        'disburse_selected_loans'
    ]

    def has_add_permission(self, request):

        return False

    def has_delete_permission(self, request, obj=None):

        return False

    def execute_loan_action(
        self,
        request,
        queryset,
        service,
        action_name
    ):

        success_count = 0

        for loan in queryset:

            try:

                service(loan.pk)

                success_count += 1

            except ValidationError as error:

                self.message_user(
                    request,
                    f'Loan #{loan.pk}: '
                    f'{" ".join(error.messages)}',
                    level=messages.ERROR
                )

            except DatabaseError:

                self.message_user(
                    request,
                    f'Loan #{loan.pk}: Database operation failed.',
                    level=messages.ERROR
                )

        if success_count:

            self.message_user(
                request,
                f'{success_count} loan(s) {action_name}.',
                level=messages.SUCCESS
            )

    @admin.action(
        description='Approve selected loans',
        permissions=['change']
    )
    def approve_selected_loans(self, request, queryset):

        self.execute_loan_action(
            request,
            queryset,
            approve_loan,
            'approved'
        )

    @admin.action(
        description='Reject selected loans',
        permissions=['change']
    )
    def reject_selected_loans(self, request, queryset):

        self.execute_loan_action(
            request,
            queryset,
            reject_loan,
            'rejected'
        )

    @admin.action(
        description='Disburse selected approved loans',
        permissions=['change']
    )
    def disburse_selected_loans(self, request, queryset):

        self.execute_loan_action(
            request,
            queryset,
            disburse_loan,
            'disbursed'
        )


@admin.register(LoanPayment)
class LoanPaymentManagementAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'loan',
        'amount',
        'due_date',
        'payment_date',
        'is_paid'
    )

    list_filter = (
        'is_paid',
        'due_date'
    )

    search_fields = (
        'loan__customer__customer_id',
        'loan__customer__user__username'
    )

    readonly_fields = (
        'loan',
        'amount',
        'due_date',
        'payment_date',
        'is_paid',
        'transaction',
        'created_at',
        'updated_at'
    )

    def has_add_permission(self, request):

        return False

    def has_delete_permission(self, request, obj=None):

        return False

from django.contrib import admin
from .models import FixedDeposit


if admin.site.is_registered(FixedDeposit):

    admin.site.unregister(FixedDeposit)


@admin.register(FixedDeposit)
class FixedDepositManagementAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'customer',
        'account',
        'deposit_amount',
        'interest_rate',
        'tenure_months',
        'maturity_amount',
        'start_date',
        'maturity_date',
        'is_matured'
    )

    list_filter = (
        'is_matured',
        'start_date',
        'maturity_date'
    )

    search_fields = (
        'customer__customer_id',
        'customer__user__username',
        'account__account_number'
    )

    readonly_fields = (
        'customer',
        'account',
        'deposit_amount',
        'interest_rate',
        'tenure_months',
        'maturity_amount',
        'start_date',
        'maturity_date',
        'is_matured',
        'created_at',
        'updated_at'
    )

    def has_add_permission(self, request):

        return False

    def has_delete_permission(self, request, obj=None):

        return False
