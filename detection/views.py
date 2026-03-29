import json
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Count, Sum
from django.utils import timezone
from datetime import timedelta
from django.contrib.admin.views.decorators import staff_member_required

from .models import Transaction, UserProfile, DeviceLog, FraudAlert
from .forms import UserRegistrationForm, TransactionForm
from .utils import get_client_ip, get_location_from_ip, rule_based_fraud_detection, calculate_final_risk
from .services import get_ml_fraud_probability

def home(request):
    return render(request, 'home.html')

def register(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password'])
            user.save()
            UserProfile.objects.create(
                user=user,
                phone_number=form.cleaned_data.get('phone_number'),
                default_location=form.cleaned_data.get('default_location'),
                registered_device=form.cleaned_data.get('registered_device')
            )
            messages.success(request, 'Registration successful. You can log in now.')
            return redirect('login')
    else:
        form = UserRegistrationForm()
    return render(request, 'register.html', {'form': form})

def user_login(request):
    from django.contrib.auth.forms import AuthenticationForm
    if request.method == 'POST':
        form = AuthenticationForm(data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid credentials.')
    else:
        form = AuthenticationForm()
    return render(request, 'login.html', {'form': form})

@login_required
def user_logout(request):
    logout(request)
    return redirect('home')

@login_required
def dashboard(request):
    user = request.user
    profile = getattr(user, 'userprofile', None)
    transactions = Transaction.objects.filter(user=user).select_related('fraudalert').order_by('-timestamp')[:5]
    total_txns = Transaction.objects.filter(user=user).count()
    fraud_txns = Transaction.objects.filter(user=user, status='Fraud').count()
    context = {
        'profile': profile,
        'transactions': transactions,
        'total_txns': total_txns,
        'fraud_txns': fraud_txns
    }
    return render(request, 'dashboard.html', context)

@login_required
def add_transaction(request):
    if request.method == 'POST':
        form = TransactionForm(request.POST)
        if form.is_valid():
            transaction = form.save(commit=False)
            transaction.user = request.user
            
            # 1. IP and Location Tracking
            ip = get_client_ip(request)
            location = get_location_from_ip(ip)
            device = form.cleaned_data.get('device')
            
            transaction.ip_address = ip
            transaction.location = location
            
            # Log Device
            DeviceLog.objects.create(user=request.user, ip_address=ip, device=device, location=location)

            # 2. Rule based engine
            rule_score, reasons = rule_based_fraud_detection(
                user=request.user,
                amount=float(transaction.amount),
                current_ip=ip,
                current_device=device,
                current_location=location
            )
            transaction.rule_score = rule_score

            # 3. Machine Learning engine
            device_changed = getattr(request.user, 'userprofile', None) and request.user.userprofile.registered_device != device
            loc_changed = getattr(request.user, 'userprofile', None) and getattr(request.user.userprofile, 'default_location', '').split(',')[0].strip() != location.split(',')[0].strip()
            
            five_mins_ago = timezone.now() - timedelta(minutes=5)
            recent_tx_count = Transaction.objects.filter(user=request.user, timestamp__gte=five_mins_ago).count()
            
            ml_prob = get_ml_fraud_probability(
                amount=float(transaction.amount),
                device_changed=device_changed,
                location_changed=loc_changed,
                recent_tx_count=recent_tx_count
            )
            transaction.ml_probability = ml_prob

            # 4. Final Risk Scoring
            final_score, status = calculate_final_risk(rule_score, ml_prob)
            transaction.fraud_risk_score = final_score
            transaction.status = status
            
            transaction.save()

            # 5. Alert Triggering
            if status in ['Suspicious', 'Fraud']:
                msg = f"Transaction marked as {status}. Reasons: {', '.join(reasons)}" if reasons else f"Transaction Engine marked as {status}"
                FraudAlert.objects.create(transaction=transaction, alert_message=msg)
                messages.warning(request, f'Transaction submitted. Flagged as {status}!')
            else:
                messages.success(request, 'Transaction successful.')
                
            return redirect('history')
    else:
        form = TransactionForm()
    return render(request, 'add_transaction.html', {'form': form})

@login_required
def transaction_history(request):
    transactions = Transaction.objects.filter(user=request.user).order_by('-timestamp')
    return render(request, 'history.html', {'transactions': transactions})

@login_required
def fraud_alerts(request):
    alerts = FraudAlert.objects.filter(transaction__user=request.user).order_by('-created_at')
    return render(request, 'alerts.html', {'alerts': alerts})

@staff_member_required
def admin_dashboard(request):
    total_txns = Transaction.objects.count()
    total_fraud = Transaction.objects.filter(status='Fraud').count()
    fraud_pct = round((total_fraud / total_txns * 100), 2) if total_txns > 0 else 0
    
    # Simple trends (by day)
    from django.db.models.functions import TruncDate
    trends = Transaction.objects.annotate(date=TruncDate('timestamp')).values('date').annotate(count=Count('id')).order_by('date')
    
    dates = [str(t['date']) for t in trends]
    counts = [t['count'] for t in trends]
    
    recent_frauds = Transaction.objects.filter(status='Fraud').order_by('-timestamp')[:10]
    
    context = {
        'total_txns': total_txns,
        'total_fraud': total_fraud,
        'fraud_pct': fraud_pct,
        'trends_dates': json.dumps(dates),
        'trends_counts': json.dumps(counts),
        'recent_frauds': recent_frauds
    }
    return render(request, 'admin_dashboard.html', context)

@staff_member_required
def export_transactions(request):
    import csv
    from django.http import HttpResponse
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="transactions.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['ID', 'User', 'Amount', 'Type', 'Timestamp', 'Device', 'IP', 'Location', 'Risk Score', 'Status'])
    
    transactions = Transaction.objects.all().select_related('user').order_by('-timestamp')
    for txn in transactions:
        writer.writerow([
            txn.id, txn.user.username, txn.amount, txn.transaction_type,
            txn.timestamp, txn.device, txn.ip_address, txn.location,
            txn.fraud_risk_score, txn.status
        ])
        
    return response
