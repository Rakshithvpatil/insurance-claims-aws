import boto3
import time
import os

athena_bucket = os.environ['ATHENA_BUCKET']
region = os.environ.get('AWS_REGION', 'us-east-1')
athena = boto3.client('athena', region_name=region)

# Ensure workgroup exists
print("🔧 Checking workgroup...")
try:
    athena.get_work_group(WorkGroup='insurance-analytics')
    workgroup = 'insurance-analytics'
    print("✅ Using workgroup: insurance-analytics")
except athena.exceptions.InvalidRequestException:
    print("⚠️  Workgroup not found, creating it...")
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
        workgroup = 'insurance-analytics'
        print("✅ Workgroup created")
    except Exception as e:
        print(f"⚠️  Could not create workgroup: {e}")
        print("ℹ️  Using primary workgroup instead")
        workgroup = 'primary'

def run_query(query_string):
    """Execute Athena query and return results"""
    print(f"📊 Running query...")
    print(f"SQL: {query_string[:100]}...")
    
    response = athena.start_query_execution(
        QueryString=query_string,
        WorkGroup=workgroup,
        ResultConfiguration={
            'OutputLocation': f's3://{athena_bucket}/query-results/'
        }
    )
    
    query_id = response['QueryExecutionId']
    print(f"⏳ Query ID: {query_id}")
    
    # Wait for query to complete
    while True:
        status = athena.get_query_execution(QueryExecutionId=query_id)
        state = status['QueryExecution']['Status']['State']
        
        if state == 'SUCCEEDED':
            print("✅ Query completed!")
            break
        elif state in ['FAILED', 'CANCELLED']:
            reason = status['QueryExecution']['Status'].get('StateChangeReason', 'Unknown')
            print(f"❌ Query {state}: {reason}")
            return None
        
        time.sleep(2)
    
    # Get results
    results = athena.get_query_results(QueryExecutionId=query_id)
    
    # Print results
    print("\n📋 Results:")
    print("-" * 80)
    
    # Headers
    headers = [col['Label'] for col in results['ResultSet']['ResultSetMetadata']['ColumnInfo']]
    print(" | ".join(headers))
    print("-" * 80)
    
    # Data rows (skip first row as it's the header)
    for row in results['ResultSet']['Rows'][1:]:
        values = [field.get('VarCharValue', '') for field in row['Data']]
        print(" | ".join(values))
    
    print("-" * 80)
    print()
    
    return results

# Sample queries
print("🔍 Running sample queries...")

query1 = """
SELECT 
    claim_type,
    COUNT(*) as total_claims,
    ROUND(SUM(claim_amount), 2) as total_amount,
    ROUND(AVG(claim_amount), 2) as avg_amount
FROM insurance_claims
GROUP BY claim_type
ORDER BY total_amount DESC;
"""

query2 = """
SELECT 
    claim_status,
    COUNT(*) as count,
    ROUND(SUM(claim_amount), 2) as total
FROM insurance_claims
GROUP BY claim_status;
"""

query3 = """
SELECT 
    claim_id,
    claim_type,
    claim_amount,
    claim_status,
    claim_date
FROM insurance_claims
ORDER BY claim_amount DESC
LIMIT 10;
"""

print("📈 Query 1: Claims Summary by Type")
run_query(query1)

print("📊 Query 2: Claims by Status")
run_query(query2)

print("🏆 Query 3: Top 10 Claims by Amount")
run_query(query3)

print("="*80)
print("✅ ALL QUERIES COMPLETE")
print("="*80)
print(f"🔗 View in Console: https://console.aws.amazon.com/athena")
print(f"💰 Cost: Queries are free on small datasets")
print("="*80)
