from django.contrib import admin
from .models import UserProfile, Transaction, DeviceLog, FraudAlert

admin.site.register(UserProfile)
admin.site.register(Transaction)
admin.site.register(DeviceLog)
admin.site.register(FraudAlert)
