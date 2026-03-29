from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('add_transaction/', views.add_transaction, name='add_transaction'),
    path('history/', views.transaction_history, name='history'),
    path('alerts/', views.fraud_alerts, name='alerts'),
    path('admin_dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('export/', views.export_transactions, name='export_transactions'),
]
