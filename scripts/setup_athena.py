#!/usr/bin/env python3
"""Setup AWS Athena for querying processed data"""
import boto3
import os

athena_bucket = os.environ['ATHENA_BUCKET']
processed_bucket = os.environ['PROCESSED_BUCKET']
region = os.environ.get('AWS_REGION', 'us-east-1')

athena = boto3.client('athena', region_name=region)
s3 = boto3.client('s3', region_name=region)

print("🔍 Setting up AWS Athena (Serverless SQL)...")

# Create workgroup
print("📊 Creating workgroup...")
try:
    athena.create_work_group(
        Name='insurance-analytics',
        Configuration={
            'ResultConfiguration': {
                'OutputLocation': f's3://{athena_bucket}/query-results/'
            }
        },
        Description='Workgroup for insurance claims analytics'
    )
    print("✅ Workgroup created: insurance-analytics")
except athena.exceptions.InvalidRequestException:
    print("ℹ️  Workgroup already exists")

# Create Athena table
print("📋 Creating Athena table...")
create_table_query = f"""
CREATE EXTERNAL TABLE IF NOT EXISTS insurance_claims (
    claim_id STRING,
    policy_id STRING,
    claim_date DATE,
    claim_amount DOUBLE,
    claim_status STRING,
    claim_type STRING,
    processed_date TIMESTAMP
)
STORED AS PARQUET
LOCATION 's3://{processed_bucket}/claims/'
TBLPROPERTIES ('parquet.compression'='SNAPPY');
"""

response = athena.start_query_execution(
    QueryString=create_table_query,
    WorkGroup='insurance-analytics',
    ResultConfiguration={
        'OutputLocation': f's3://{athena_bucket}/query-results/'
    }
)

print(f"✅ Table creation query submitted: {response['QueryExecutionId']}")
print()
print("="*60)
print("✅ ATHENA SETUP COMPLETE")
print("="*60)
print(f"🔗 Console: https://console.aws.amazon.com/athena")
print(f"📊 Workgroup: insurance-analytics")
print(f"📋 Table: insurance_claims")
print(f"💰 Cost: $5/TB scanned (only pay per query)")
print("="*60)
