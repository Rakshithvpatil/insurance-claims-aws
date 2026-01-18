"""
Generates insurance claims data
Uploads directly to S3 - no CloudShell storage used
"""

import pandas as pd
import random
from faker import Faker
from datetime import datetime, timedelta
import boto3
import io
import os

fake = Faker()
s3 = boto3.client('s3')

def generate_claims(num_records=10000):
    """Generate realistic insurance claims"""
    
    print(f"🔄 Generating {num_records:,} insurance claims...")
    
    claims = []
    claim_types = ['Auto', 'Home', 'Health', 'Life', 'Travel']
    statuses = ['Submitted', 'Under Review', 'Approved', 'Rejected', 'Paid']
    
    for i in range(num_records):
        claim_date = datetime.now() - timedelta(days=random.randint(0, 365))
        incident_date = claim_date - timedelta(days=random.randint(0, 30))
        
        claim = {
            'claim_id': f'CLM{str(i+1).zfill(8)}',
            'policy_number': f'POL{random.randint(100000, 999999)}',
            'customer_name': fake.name(),
            'customer_email': fake.email(),
            'customer_phone': fake.phone_number(),
            'claim_type': random.choice(claim_types),
            'claim_date': claim_date.strftime('%Y-%m-%d'),
            'incident_date': incident_date.strftime('%Y-%m-%d'),
            'claim_amount': round(random.uniform(100, 100000), 2),
            'claim_status': random.choice(statuses),
            'fraud_score': round(random.uniform(0, 1), 3),
            'customer_age': random.randint(18, 85),
            'customer_state': fake.state_abbr(),
            'customer_city': fake.city(),
            'customer_zip': fake.zipcode(),
            'description': fake.text(max_nb_chars=200),
            'adjustor_id': f'ADJ{random.randint(1, 50):03d}',
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat()
        }
        claims.append(claim)
    
    df = pd.DataFrame(claims)
    
    print("✅ Data generated in memory")
    print(f"\n📊 Sample Preview:")
    print(df.head())
    print(f"\n📈 Summary Statistics:")
    print(df[['claim_amount', 'fraud_score']].describe())
    
    return df

def upload_to_s3_streaming(df, bucket_name, s3_prefix):
    """
    Stream DataFrame directly to S3
    No disk writes - all in memory!
    """
    
    print(f"\n📤 Uploading to S3 (streaming from memory)...")
    
    # Convert to CSV in memory
    csv_buffer = io.StringIO()
    df.to_csv(csv_buffer, index=False)
    csv_data = csv_buffer.getvalue()
    
    # Create partitioned path
    date_partition = datetime.now().strftime('%Y/%m/%d')
    s3_key = f"{s3_prefix}/{date_partition}/claims_{datetime.now().strftime('%H%M%S')}.csv"
    
    # Upload
    s3.put_object(
        Bucket=bucket_name,
        Key=s3_key,
        Body=csv_data.encode('utf-8'),
        ContentType='text/csv',
        Metadata={
            'source': 'data-generator',
            'record_count': str(len(df)),
            'generated_at': datetime.now().isoformat()
        }
    )
    
    size_mb = len(csv_data) / (1024 * 1024)
    
    print(f"✅ Uploaded successfully!")
    print(f"   Location: s3://{bucket_name}/{s3_key}")
    print(f"   Size: {size_mb:.2f} MB")
    print(f"   Records: {len(df):,}")
    
    return s3_key

if __name__ == "__main__":
    # Get bucket from environment
    raw_bucket = os.environ.get('RAW_BUCKET')
    
    if not raw_bucket:
        print("❌ RAW_BUCKET not set")
        print("💡 Run: source config/buckets.txt")
        exit(1)
    
    # Generate data
    claims_df = generate_claims(10000)
    
    # Upload to S3
    s3_path = upload_to_s3_streaming(
        claims_df,
        raw_bucket,
        'claims/raw'
    )
    
    print("\n" + "="*60)
    print("✅ DATA GENERATION COMPLETE")
    print("="*60)
    print(f"📦 Bucket: {raw_bucket}")
    print(f"📂 Path: {s3_path}")
    print(f"💾 Storage: 100% cloud (S3)")
    print(f"🖥️  CloudShell: 0 MB used")
    print("="*60)
