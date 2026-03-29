import pandas as pd
from django.utils import timezone
from datetime import timedelta
from .models import Transaction

def get_client_ip(request):
    """
    Get client IP address from request.
    """
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip

def get_location_from_ip(ip):
    """
    Mock location detection from IP.
    """
    if ip in ['127.0.0.1', 'localhost', '::1']:
        return 'Local City, Local Country'
    
    hash_val = sum(ord(c) for c in ip)
    if hash_val % 3 == 0:
        return 'New York, USA'
    elif hash_val % 3 == 1:
        return 'London, UK'
    else:
        return 'Tokyo, Japan'

def rule_based_fraud_detection(user, amount, current_ip, current_device, current_location):
    """
    Run rule-based checks and return a score and reasons.
    """
    score = 0
    reasons = []

    # Rule 1: High amount
    if amount > 50000:
        score += 30
        reasons.append("High transaction amount (>50k)")

    # Rule 2: Multiple transactions in short time
    five_mins_ago = timezone.now() - timedelta(minutes=5)
    recent_tx = Transaction.objects.filter(user=user, timestamp__gte=five_mins_ago).count()
    if recent_tx >= 3:
        score += 30
        reasons.append("High transaction frequency")

    # Rule 3: Device change
    user_profile = getattr(user, 'userprofile', None)
    if user_profile and user_profile.registered_device != current_device:
        score += 20
        reasons.append("Device change during transaction")

    # Rule 4: Location mismatch
    if user_profile and user_profile.default_location:
        current_city = current_location.split(',')[0].strip().lower()
        default_city = user_profile.default_location.split(',')[0].strip().lower()
        if current_city != default_city:
            score += 20
            reasons.append("Login from unknown Location")

    return score, reasons

def calculate_final_risk(rule_score, ml_score):
    """
    Calculate risk score (0-100).
    ML score is expected to be a probability between 0 and 1.
    """
    ml_scaled = int(ml_score * 100)
    final_score = int(rule_score * 0.6 + ml_scaled * 0.4)
    if final_score > 100:
        final_score = 100
        
    status = "Normal"
    if 31 <= final_score <= 70:
        status = "Suspicious"
    elif final_score > 70:
        status = "Fraud"
        
    return final_score, status
