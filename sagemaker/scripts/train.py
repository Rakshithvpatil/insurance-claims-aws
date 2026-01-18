#!/usr/bin/env python3
"""Insurance Fraud Detection Model Training"""
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, roc_auc_score
import joblib
import argparse
import os

def load_data(data_path):
    """Load training data from S3"""
    df = pd.read_csv(os.path.join(data_path, 'claims.csv'))
    return df

def train(args):
    """Train fraud detection model"""
    print("Loading data...")
    df = load_data(args.train)
    
    # Feature engineering
    df['claim_amount_log'] = np.log1p(df['claim_amount'])
    df['is_high_value'] = (df['claim_amount'] > 50000).astype(int)
    
    # Features and target
    features = ['claim_amount_log', 'is_high_value']
    X = df[features]
    y = df['is_fraud']  # Assuming fraud label exists
    
    # Split data
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )
    
    # Train model
    print("Training model...")
    model = RandomForestClassifier(
        n_estimators=100,
        max_depth=10,
        random_state=42
    )
    model.fit(X_train, y_train)
    
    # Evaluate
    y_pred = model.predict(X_test)
    y_pred_proba = model.predict_proba(X_test)[:, 1]
    
    print("\nModel Performance:")
    print(classification_report(y_test, y_pred))
    print(f"ROC AUC Score: {roc_auc_score(y_test, y_pred_proba):.3f}")
    
    # Save model
    print("Saving model...")
    joblib.dump(model, os.path.join(args.model_dir, 'model.joblib'))
    print("✅ Model saved!")

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--train', type=str, default=os.environ.get('SM_CHANNEL_TRAIN'))
    parser.add_argument('--model-dir', type=str, default=os.environ.get('SM_MODEL_DIR'))
    args = parser.parse_args()
    
    train(args)
