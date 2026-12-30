
from django.urls import path
from . import views

app_name = 'accounts'

urlpatterns = [

    path(
        '',
        views.home,
        name='home'
    ),

    path(
        'register/',
        views.register_view,
        name='register'
    ),

    path(
        'login/',
        views.login_view,
        name='login'
    ),

    path(
        'logout/',
        views.logout_view,
        name='logout'
    ),

    path(
        'dashboard/',
        views.dashboard_view,
        name='dashboard'
    ),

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

]
