from django import forms
from django.contrib.auth.models import User
from .models import UserProfile, Transaction

class UserRegistrationForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput)
    phone_number = forms.CharField(max_length=20, required=False)
    default_location = forms.CharField(max_length=255, initial="Local City, Local Country")
    registered_device = forms.ChoiceField(choices=[('Mobile', 'Mobile'), ('Laptop', 'Laptop'), ('Tablet', 'Tablet'), ('Browser', 'Browser')], initial='Browser')

    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name', 'password']

class TransactionForm(forms.ModelForm):
    device = forms.ChoiceField(choices=[('Mobile', 'Mobile'), ('Laptop', 'Laptop'), ('Tablet', 'Tablet'), ('Browser', 'Browser')])
    
    class Meta:
        model = Transaction
        fields = ['amount', 'transaction_type', 'device']
