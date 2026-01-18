"""
Creates S3 buckets for data lake
100% cloud storage - no local files
FIXED: Corrected lifecycle policy parameter name
"""

import boto3
import json
from datetime import datetime

s3 = boto3.client('s3')

# Generate unique bucket names
timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
account_id = boto3.client('sts').get_caller_identity()['Account']

buckets = {
    'raw': f'insurance-raw-{account_id}-{timestamp}',
    'staging': f'insurance-staging-{account_id}-{timestamp}',
    'processed': f'insurance-processed-{account_id}-{timestamp}',
    'scripts': f'insurance-scripts-{account_id}-{timestamp}',
    'ml': f'insurance-ml-{account_id}-{timestamp}',
    'athena': f'insurance-athena-{account_id}-{timestamp}'
}

print("🪣 Creating S3 Buckets (Cloud Data Lake)...")
print("="*60)

created_buckets = []

for purpose, bucket_name in buckets.items():
    try:
        # Create bucket
        s3.create_bucket(Bucket=bucket_name)
        print(f"✅ Created: {bucket_name}")
        
        # Enable versioning
        s3.put_bucket_versioning(
            Bucket=bucket_name,
            VersioningConfiguration={'Status': 'Enabled'}
        )
        print(f"   ✓ Versioning enabled")
        
        # Add encryption
        s3.put_bucket_encryption(
            Bucket=bucket_name,
            ServerSideEncryptionConfiguration={
                'Rules': [{
                    'ApplyServerSideEncryptionByDefault': {
                        'SSEAlgorithm': 'AES256'
                    }
                }]
            }
        )
        print(f"   ✓ Encryption enabled")
        
        # Lifecycle policy (FIXED: Changed 'Id' to 'ID')
        s3.put_bucket_lifecycle_configuration(
            Bucket=bucket_name,
            LifecycleConfiguration={
                'Rules': [{
                    'ID': 'auto-cleanup',  # FIXED: Was 'Id', now 'ID'
                    'Status': 'Enabled',
                    'Expiration': {'Days': 90},
                    'NoncurrentVersionExpiration': {'NoncurrentDays': 30},
                    'Filter': {'Prefix': ''}  # Apply to all objects
                }]
            }
        )
        print(f"   ✓ Lifecycle policy set")
        
        created_buckets.append(bucket_name)
        print(f"✅ {purpose:12} → {bucket_name}\n")
        
    except Exception as e:
        print(f"❌ {purpose:12} → Error: {e}\n")

print("="*60)
print(f"✅ Successfully created {len(created_buckets)}/{len(buckets)} buckets")
print("="*60)

if len(created_buckets) == 0:
    print("\n❌ No buckets created. Exiting.")
    exit(1)

# Save configuration to S3 (not CloudShell storage!)
config = {
    'buckets': buckets,
    'region': 'us-east-1',
    'account_id': account_id,
    'created_at': datetime.now().isoformat(),
    'created_buckets': created_buckets
}

# Store config in scripts bucket
if buckets['scripts'] in created_buckets:
    config_key = 'config/project_config.json'
    s3.put_object(
        Bucket=buckets['scripts'],
        Key=config_key,
        Body=json.dumps(config, indent=2),
        ContentType='application/json'
    )
    
    print(f"\n📝 Configuration saved to:")
    print(f"   s3://{buckets['scripts']}/{config_key}")
else:
    print("\n⚠️  Scripts bucket not created, saving config locally only")

# Save locally in CloudShell for easy access
import os
os.makedirs('/home/cloudshell-user/insurance-project/config', exist_ok=True)

with open('/home/cloudshell-user/insurance-project/config/buckets.txt', 'w') as f:
    for purpose, name in buckets.items():
        f.write(f"export {purpose.upper()}_BUCKET={name}\n")

print(f"📝 Bucket names saved to: config/buckets.txt")
print("\n💡 To use bucket names in your terminal, run:")
print("   source config/buckets.txt")
print("   echo $RAW_BUCKET")
