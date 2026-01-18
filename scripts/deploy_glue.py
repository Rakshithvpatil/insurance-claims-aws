"""
Deploys ETL job to AWS Glue
"""

import boto3
import json
import os

glue = boto3.client('glue')
iam = boto3.client('iam')
s3 = boto3.client('s3')
sts = boto3.client('sts')

print("🚀 Deploying to AWS Glue...")

# Get buckets from environment
scripts_bucket = os.environ['SCRIPTS_BUCKET']
raw_bucket = os.environ['RAW_BUCKET']
staging_bucket = os.environ['STAGING_BUCKET']
processed_bucket = os.environ['PROCESSED_BUCKET']

account_id = sts.get_caller_identity()['Account']

# Upload script to S3
print("\n📤 Uploading Glue script...")
with open('scripts/glue_etl.py', 'rb') as f:
    s3.put_object(
        Bucket=scripts_bucket,
        Key='glue-jobs/insurance_etl.py',
        Body=f.read()
    )

script_location = f"s3://{scripts_bucket}/glue-jobs/insurance_etl.py"
print(f"✅ Script: {script_location}")

# Create IAM role
print("\n🔐 Creating IAM role...")
role_name = 'InsuranceGlueRole'

trust_policy = {
    "Version": "2012-10-17",
    "Statement": [{
        "Effect": "Allow",
        "Principal": {"Service": "glue.amazonaws.com"},
        "Action": "sts:AssumeRole"
    }]
}

try:
    role = iam.create_role(
        RoleName=role_name,
        AssumeRolePolicyDocument=json.dumps(trust_policy)
    )
    role_arn = role['Role']['Arn']
    
    # Attach policies
    iam.attach_role_policy(
        RoleName=role_name,
        PolicyArn='arn:aws:iam::aws:policy/service-role/AWSGlueServiceRole'
    )
    iam.attach_role_policy(
        RoleName=role_name,
        PolicyArn='arn:aws:iam::aws:policy/AmazonS3FullAccess'
    )
    
    print(f"✅ Role: {role_arn}")
    
    # Wait for role propagation
    import time
    time.sleep(10)
    
except Exception as e:
    if 'EntityAlreadyExists' in str(e):
        role_arn = iam.get_role(RoleName=role_name)['Role']['Arn']
        print(f"ℹ️  Using existing role")
    else:
        raise e

# Create Glue database
print("\n📚 Creating Glue database...")
try:
    glue.create_database(
        DatabaseInput={
            'Name': 'insurance_db',
            'Description': 'Insurance claims database'
        }
    )
    print("✅ Database: insurance_db")
except:
    print("ℹ️  Database exists")

# Create Glue job
print("\n⚙️  Creating Glue job...")
job_name = 'insurance-claims-etl'

try:
    response = glue.create_job(
        Name=job_name,
        Role=role_arn,
        Command={
            'Name': 'glueetl',
            'ScriptLocation': script_location,
            'PythonVersion': '3'
        },
        DefaultArguments={
            '--job-language': 'python',
            '--RAW_BUCKET': raw_bucket,
            '--STAGING_BUCKET': staging_bucket,
            '--PROCESSED_BUCKET': processed_bucket,
            '--TempDir': f"s3://{scripts_bucket}/temp/",
            '--enable-metrics': 'true',
            '--enable-continuous-cloudwatch-log': 'true'
        },
        MaxRetries=1,
        Timeout=60,
        GlueVersion='3.0',
        NumberOfWorkers=2,
        WorkerType='G.1X'
    )
    
    print(f"✅ Job: {job_name}")
    print(f"💰 Cost: ~$0.44/hour (only when running)")
    
except Exception as e:
    if 'AlreadyExists' in str(e):
        print(f"ℹ️  Job exists")
    else:
        raise e

print("\n" + "="*60)
print("✅ DEPLOYMENT COMPLETE")
print("="*60)
print(f"🔗 Console: https://console.aws.amazon.com/glue")
print("="*60)
