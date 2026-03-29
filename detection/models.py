from django.db import models
from django.contrib.auth.models import User

class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    phone_number = models.CharField(max_length=20, blank=True)
    default_location = models.CharField(max_length=255, default="Local City, Local Country")
    registered_device = models.CharField(max_length=100, default="Browser")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} Profile"

class Transaction(models.Model):
    TRANSACTION_TYPES = (
        ('Deposit', 'Deposit'),
        ('Withdrawal', 'Withdrawal'),
        ('Transfer', 'Transfer'),
    )
    STATUS_CHOICES = (
        ('Normal', 'Normal'),
        ('Suspicious', 'Suspicious'),
        ('Fraud', 'Fraud'),
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    timestamp = models.DateTimeField(auto_now_add=True)
    device = models.CharField(max_length=100)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    location = models.CharField(max_length=255)
    fraud_risk_score = models.IntegerField(default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Normal')
    
    # Store ML and rule specific info
    ml_probability = models.FloatField(default=0.0)
    rule_score = models.IntegerField(default=0)

    def __str__(self):
        return f"TXN-{self.id} | {self.user.username} | {self.amount} | {self.status}"

class DeviceLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    ip_address = models.GenericIPAddressField()
    device = models.CharField(max_length=100)
    location = models.CharField(max_length=255)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.device} at {self.timestamp}"

class FraudAlert(models.Model):
    transaction = models.OneToOneField(Transaction, on_delete=models.CASCADE)
    alert_message = models.TextField()
    is_resolved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Alert for TXN-{self.transaction.id}"
