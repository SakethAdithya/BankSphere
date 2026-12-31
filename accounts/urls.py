
from django.urls import path, include
from . import views

app_name = 'accounts'

urlpatterns = [

    # AUTHENTICATION

    path('', views.home, name='home'),
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('api/', include('accounts.api_urls')),
    # BANK ACCOUNTS

    path('accounts/',
         views.account_list_view, name='account_list'),

    path('accounts/create/',
         views.create_account_view, name='create_account'),

    path('accounts/<str:account_number>/deposit/',
         views.deposit_view, name='deposit'),

    path('accounts/<str:account_number>/withdraw/',
         views.withdraw_view, name='withdraw'),

    path('accounts/<str:account_number>/',
         views.account_detail_view, name='account_detail'),

    # BENEFICIARIES

    path('beneficiaries/',
         views.beneficiary_list_view, name='beneficiary_list'),

    path('beneficiaries/add/',
         views.add_beneficiary_view, name='add_beneficiary'),

    path('beneficiaries/<int:beneficiary_id>/remove/',
         views.remove_beneficiary_view, name='remove_beneficiary'),

    # FUND TRANSFERS

    path('transfer/',
         views.fund_transfer_view, name='fund_transfer'),

    path('transfer/success/<str:transaction_id>/',
         views.transfer_success_view, name='transfer_success'),

    # TRANSACTIONS AND STATEMENTS

    path('transactions/',
         views.transaction_history_view, name='transaction_history'),

    path('statements/',
         views.bank_statement_view, name='bank_statement'),

    path('statements/download/csv/',
         views.download_statement_csv, name='download_statement_csv'),

    path('statements/download/pdf/',
         views.download_statement_pdf, name='download_statement_pdf'),

    path('statements/download/excel/',
         views.download_statement_excel, name='download_statement_excel'),

    # LOAN MANAGEMENT

    path('loans/',
         views.loan_list_view, name='loan_list'),

    path('loans/apply/',
         views.apply_loan_view, name='apply_loan'),

    path('loans/<int:loan_id>/',
         views.loan_detail_view, name='loan_detail'),

    path('loans/<int:loan_id>/pay/<int:payment_id>/',
         views.pay_emi_view, name='pay_emi'),

    # FIXED DEPOSITS

    path('fixed-deposits/',
         views.fixed_deposit_list_view,
         name='fixed_deposit_list'),

    path('fixed-deposits/create/',
         views.create_fixed_deposit_view,
         name='create_fixed_deposit'),

    path('fixed-deposits/<int:fd_id>/',
         views.fixed_deposit_detail_view,
         name='fixed_deposit_detail'),

    path('fixed-deposits/<int:fd_id>/redeem/',
         views.redeem_fixed_deposit_view,
         name='redeem_fixed_deposit'),

]
