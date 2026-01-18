#!/usr/bin/env python3
"""Setup SageMaker for ML model training"""
import boto3
import os
import json

region = os.environ.get('AWS_REGION', 'us-east-1')
account_id = boto3.client('sts').get_caller_identity()['Account']
processed_bucket = os.environ['PROCESSED_BUCKET']

sagemaker = boto3.client('sagemaker', region_name=region)
iam = boto3.client('iam', region_name=region)

print("🤖 Setting up Amazon SageMaker...")

# Create SageMaker execution role
print("🔐 Creating IAM role...")
role_name = 'SageMakerInsuranceRole'

trust_policy = {
    "Version": "2012-10-17",
    "Statement": [{
        "Effect": "Allow",
        "Principal": {"Service": "sagemaker.amazonaws.com"},
        "Action": "sts:AssumeRole"
    }]
}

try:
    role = iam.create_role(
        RoleName=role_name,
        AssumeRolePolicyDocument=json.dumps(trust_policy),
        Description='Role for SageMaker insurance ML'
    )
    role_arn = role['Role']['Arn']
    
    # Attach policies
    iam.attach_role_policy(
        RoleName=role_name,
        PolicyArn='arn:aws:iam::aws:policy/AmazonSageMakerFullAccess'
    )
    print(f"✅ Role created: {role_arn}")
except iam.exceptions.EntityAlreadyExistsException:
    role_arn = f"arn:aws:iam::{account_id}:role/{role_name}"
    print(f"ℹ️  Using existing role: {role_arn}")

# Create sample training script
print("📝 Creating sample training script...")
os.makedirs('sagemaker/scripts', exist_ok=True)

with open('sagemaker/scripts/train.py', 'w') as f:
    f.write('''#!/usr/bin/env python3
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
    
    print("\\nModel Performance:")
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
''')

print()
print("="*60)
print("✅ SAGEMAKER SETUP COMPLETE")
print("="*60)
print(f"🔗 Console: https://console.aws.amazon.com/sagemaker")
print(f"🤖 Role: {role_arn}")
print(f"📝 Training script: sagemaker/scripts/train.py")
print(f"💰 Cost: ml.t3.medium ~$0.05/hour")
print("="*60)
print()
print("Next steps:")
print("1. Upload training data to S3")
print("2. Create SageMaker notebook instance OR")
print("3. Run training job from CLI")
print()
print("To create notebook instance:")
print(f"aws sagemaker create-notebook-instance \\")
print(f"  --notebook-instance-name insurance-ml \\")
print(f"  --instance-type ml.t3.medium \\")
print(f"  --role-arn {role_arn}")
