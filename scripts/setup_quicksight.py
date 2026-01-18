import boto3
import os
import time

region = os.environ.get('AWS_REGION', 'us-east-1')
account_id = boto3.client('sts').get_caller_identity()['Account']
athena_bucket = os.environ['ATHENA_BUCKET']

quicksight = boto3.client('quicksight', region_name=region)

print("📊 Setting up Amazon QuickSight...")

# Create data source (Athena)
print("🔌 Creating Athena data source...")

datasource_id = 'insurance-claims-athena'

try:
    response = quicksight.create_data_source(
        AwsAccountId=account_id,
        DataSourceId=datasource_id,
        Name='Insurance Claims (Athena)',
        Type='ATHENA',
        DataSourceParameters={
            'AthenaParameters': {
                'WorkGroup': 'insurance-analytics'
            }
        },
        Permissions=[
            {
                'Principal': f'arn:aws:quicksight:{region}:{account_id}:user/default/{os.environ.get("USER", "Admin")}',
                'Actions': [
                    'quicksight:DescribeDataSource',
                    'quicksight:DescribeDataSourcePermissions',
                    'quicksight:PassDataSource',
                    'quicksight:UpdateDataSource',
                    'quicksight:DeleteDataSource',
                    'quicksight:UpdateDataSourcePermissions'
                ]
            }
        ]
    )
    print(f"✅ Data source created: {datasource_id}")
except quicksight.exceptions.ResourceExistsException:
    print(f"ℹ️  Data source already exists: {datasource_id}")
except Exception as e:
    print(f"⚠️  Error creating data source: {e}")
    print("ℹ️  You may need to enable QuickSight first")
    print(f"🔗 https://quicksight.aws.amazon.com/")

# Create dataset
print("📋 Creating dataset...")

dataset_id = 'insurance-claims-dataset'

try:
    response = quicksight.create_data_set(
        AwsAccountId=account_id,
        DataSetId=dataset_id,
        Name='Insurance Claims Dataset',
        PhysicalTableMap={
            'insurance-claims-table': {
                'RelationalTable': {
                    'DataSourceArn': f'arn:aws:quicksight:{region}:{account_id}:datasource/{datasource_id}',
                    'Schema': 'default',
                    'Name': 'insurance_claims',
                    'InputColumns': [
                        {'Name': 'claim_id', 'Type': 'STRING'},
                        {'Name': 'policy_id', 'Type': 'STRING'},
                        {'Name': 'claim_date', 'Type': 'DATETIME'},
                        {'Name': 'claim_amount', 'Type': 'DECIMAL'},
                        {'Name': 'claim_status', 'Type': 'STRING'},
                        {'Name': 'claim_type', 'Type': 'STRING'}
                    ]
                }
            }
        },
        ImportMode='DIRECT_QUERY',
        Permissions=[
            {
                'Principal': f'arn:aws:quicksight:{region}:{account_id}:user/default/{os.environ.get("USER", "Admin")}',
                'Actions': [
                    'quicksight:DescribeDataSet',
                    'quicksight:DescribeDataSetPermissions',
                    'quicksight:PassDataSet',
                    'quicksight:DescribeIngestion',
                    'quicksight:ListIngestions',
                    'quicksight:UpdateDataSet',
                    'quicksight:DeleteDataSet',
                    'quicksight:CreateIngestion',
                    'quicksight:CancelIngestion',
                    'quicksight:UpdateDataSetPermissions'
                ]
            }
        ]
    )
    print(f"✅ Dataset created: {dataset_id}")
except quicksight.exceptions.ResourceExistsException:
    print(f"ℹ️  Dataset already exists: {dataset_id}")
except Exception as e:
    print(f"⚠️  Error creating dataset: {e}")

print()
print("="*60)
print("✅ QUICKSIGHT SETUP COMPLETE")
print("="*60)
print(f"🔗 Console: https://quicksight.aws.amazon.com/")
print(f"📊 Data Source: {datasource_id}")
print(f"📋 Dataset: {dataset_id}")
print(f"💰 Cost: ~$9/user/month (Standard), pay-per-session available")
print("="*60)
print()
print("Next: Create visualizations in QuickSight console:")
print("1. Go to QuickSight console")
print("2. Click 'New analysis'")
print("3. Select 'Insurance Claims Dataset'")
print("4. Create charts: bar, pie, line graphs")
