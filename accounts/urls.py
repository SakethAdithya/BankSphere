
from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [

    path('', views.home, name='home'),

    path('register/', views.register_view, name='register'),

    path('login/', views.login_view, name='login'),

    path('logout/', views.logout_view, name='logout'),

    path('dashboard/', views.dashboard_view, name='dashboard'),

    # BANK ACCOUNTS

    path(
        'accounts/',
        views.account_list_view,
        name='account_list'
    ),

    path(
        'accounts/create/',
        views.create_account_view,
        name='create_account'
    ),

    path(
        'accounts/<str:account_number>/deposit/',
        views.deposit_view,
        name='deposit'
    ),

    path(
        'accounts/<str:account_number>/withdraw/',
        views.withdraw_view,
        name='withdraw'
    ),

    path(
        'accounts/<str:account_number>/',
        views.account_detail_view,
        name='account_detail'
    ),

    # BENEFICIARIES

    path(
        'beneficiaries/',
        views.beneficiary_list_view,
        name='beneficiary_list'
    ),

    path(
        'beneficiaries/add/',
        views.add_beneficiary_view,
        name='add_beneficiary'
    ),

    path(
        'beneficiaries/<int:beneficiary_id>/remove/',
        views.remove_beneficiary_view,
        name='remove_beneficiary'
    ),

    # FUND TRANSFERS

    path(
        'transfer/',
        views.fund_transfer_view,
        name='fund_transfer'
    ),

    path(
        'transfer/success/<str:transaction_id>/',
        views.transfer_success_view,
        name='transfer_success'
    ),

]
