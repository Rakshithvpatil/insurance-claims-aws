#!/usr/bin/env python3
"""Deploy Lambda function"""
import boto3
import zipfile
import os
import io
import json

region = os.environ.get('AWS_REGION', 'us-east-1')
account_id = boto3.client('sts').get_caller_identity()['Account']
raw_bucket = os.environ['RAW_BUCKET']

lambda_client = boto3.client('lambda', region_name=region)
iam = boto3.client('iam', region_name=region)

print("⚡ Deploying Lambda function...")

# Create Lambda execution role
print("🔐 Creating IAM role...")
role_name = 'InsuranceClaimValidatorRole'

trust_policy = {
    "Version": "2012-10-17",
    "Statement": [{
        "Effect": "Allow",
        "Principal": {"Service": "lambda.amazonaws.com"},
        "Action": "sts:AssumeRole"
    }]
}

try:
    role = iam.create_role(
        RoleName=role_name,
        AssumeRolePolicyDocument=json.dumps(trust_policy),
        Description='Role for claim validator Lambda'
    )
    role_arn = role['Role']['Arn']
    print(f"✅ Role created: {role_arn}")
    
    # Attach policies
    iam.attach_role_policy(
        RoleName=role_name,
        PolicyArn='arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole'
    )
    iam.attach_role_policy(
        RoleName=role_name,
        PolicyArn='arn:aws:iam::aws:policy/AmazonS3ReadOnlyAccess'
    )
    
    import time
    print("⏳ Waiting for role propagation...")
    time.sleep(10)
    
except iam.exceptions.EntityAlreadyExistsException:
    role_arn = f"arn:aws:iam::{account_id}:role/{role_name}"
    print(f"ℹ️  Using existing role: {role_arn}")

# Create deployment package
print("📦 Creating deployment package...")
zip_buffer = io.BytesIO()
with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zipf:
    zipf.write('lambda/claim_validator.py', 'claim_validator.py')

zip_buffer.seek(0)

# Create/update Lambda function
function_name = 'insurance-claim-validator'

try:
    response = lambda_client.create_function(
        FunctionName=function_name,
        Runtime='python3.9',
        Role=role_arn,
        Handler='claim_validator.lambda_handler',
        Code={'ZipFile': zip_buffer.read()},
        Description='Validates insurance claims in real-time',
        Timeout=30,
        MemorySize=256
    )
    print(f"✅ Function created: {function_name}")
    function_arn = response['FunctionArn']
except lambda_client.exceptions.ResourceConflictException:
    zip_buffer.seek(0)
    response = lambda_client.update_function_code(
        FunctionName=function_name,
        ZipFile=zip_buffer.read()
    )
    print(f"✅ Function updated: {function_name}")
    function_arn = response['FunctionArn']

print()
print("="*60)
print("✅ LAMBDA DEPLOYMENT COMPLETE")
print("="*60)
print(f"⚡ Function: {function_name}")
print(f"🔗 ARN: {function_arn}")
print(f"💰 Cost: Free tier 1M requests/month, then $0.20/1M")
print("="*60)
print()
print("⚠️  Note: S3 trigger setup requires additional permissions")
print("Configure manually in Lambda console if needed:")
print(f"1. Go to Lambda function: {function_name}")
print("2. Add trigger: S3")
print(f"3. Bucket: {raw_bucket}")
print("4. Event type: All object create events")
print("5. Prefix: claims/")
print("6. Suffix: .json")
