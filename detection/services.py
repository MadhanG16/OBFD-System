import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
import os
from django.conf import settings

def train_dummy_model():
    """
    Train and save a dummy ML model for fraud detection.
    """
    data = {
        'amount': [1000, 55000, 200, 70000, 1500, 10, 80000, 50, 45000, 100000],
        'device_changed': [0, 1, 0, 1, 0, 0, 1, 0, 0, 1],
        'location_changed': [0, 1, 0, 1, 0, 0, 1, 0, 1, 1],
        'recent_tx_count': [1, 5, 1, 4, 2, 1, 10, 1, 3, 8],
        'is_fraud': [0, 1, 0, 1, 0, 0, 1, 0, 0, 1]
    }
    df = pd.DataFrame(data)
    X = df[['amount', 'device_changed', 'location_changed', 'recent_tx_count']]
    y = df['is_fraud']
    
    model = RandomForestClassifier(n_estimators=10, random_state=42)
    model.fit(X, y)
    
    return model

def get_ml_fraud_probability(amount, device_changed, location_changed, recent_tx_count):
    """
    Predict fraud probability using the trained model.
    """
    model_path = os.path.join(settings.BASE_DIR, 'fraud_model.pkl')
    
    if not os.path.exists(model_path):
        model = train_dummy_model()
        joblib.dump(model, model_path)
    else:
        model = joblib.load(model_path)
        
    X_input = pd.DataFrame({
        'amount': [amount],
        'device_changed': [1 if device_changed else 0],
        'location_changed': [1 if location_changed else 0],
        'recent_tx_count': [recent_tx_count]
    })
    
    prob = model.predict_proba(X_input)[0][1] # Probability of class 1 (Fraud)
    return prob
