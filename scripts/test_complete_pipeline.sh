#!/bin/bash

echo "🧪 COMPLETE PIPELINE TEST"
echo "="*60

# Load environment
source ~/insurance-project/setup_env.sh

# 1. Upload test data to S3
echo ""
echo "📤 Step 1: Uploading test claims data..."
cat > /tmp/test_claims.csv << 'DATA'
claim_id,policy_id,claim_date,claim_amount,claim_status,claim_type
CLM001,POL12345,2024-01-15,15000,APPROVED,AUTO
CLM002,POL23456,2024-01-16,8500,PENDING,HOME
CLM003,POL34567,2024-01-17,22000,APPROVED,AUTO
CLM004,POL45678,2024-01-18,5000,REJECTED,HEALTH
CLM005,POL56789,2024-01-19,65000,APPROVED,AUTO
DATA

aws s3 cp /tmp/test_claims.csv s3://$RAW_BUCKET/claims/
echo "✅ Data uploaded to S3"

# 2. Test Lambda validation
echo ""
echo "⚡ Step 2: Testing Lambda validation..."
cat > /tmp/test_claim.json << 'JSON'
{
  "claim_id": "CLM999",
  "policy_id": "POL99999",
  "claim_date": "2024-01-20",
  "claim_amount": 75000,
  "claim_type": "AUTO",
  "claim_status": "PENDING"
}
JSON

aws s3 cp /tmp/test_claim.json s3://$RAW_BUCKET/claims/high_value_test.json
echo "✅ Lambda triggered via S3 upload"

# 3. Run Glue ETL job
echo ""
echo "🔄 Step 3: Running Glue ETL job..."
JOB_RUN_ID=$(aws glue start-job-run \
  --job-name insurance-claims-etl \
  --query 'JobRunId' \
  --output text)

echo "Job Run ID: $JOB_RUN_ID"
echo "⏳ Waiting for job to complete (this may take 2-3 minutes)..."

# Wait for job completion
for i in {1..20}; do
  STATUS=$(aws glue get-job-run \
    --job-name insurance-claims-etl \
    --run-id $JOB_RUN_ID \
    --query 'JobRun.JobRunState' \
    --output text)
  
  echo "  Status: $STATUS (check $i/20)"
  
  if [ "$STATUS" = "SUCCEEDED" ]; then
    echo "✅ Glue job completed successfully!"
    break
  elif [ "$STATUS" = "FAILED" ]; then
    echo "❌ Glue job failed"
    aws glue get-job-run \
      --job-name insurance-claims-etl \
      --run-id $JOB_RUN_ID \
      --query 'JobRun.ErrorMessage'
    break
  fi
  
  sleep 10
done

# 4. Query data with Athena
echo ""
echo "🔍 Step 4: Querying processed data with Athena..."
python3 << 'PYTHON'
import boto3
import time
import os

athena = boto3.client('athena')
athena_bucket = os.environ['ATHENA_BUCKET']

query = """
SELECT 
    claim_type,
    COUNT(*) as total_claims,
    ROUND(SUM(claim_amount), 2) as total_amount
FROM insurance_claims
GROUP BY claim_type
ORDER BY total_amount DESC
LIMIT 5;
"""

response = athena.start_query_execution(
    QueryString=query,
    WorkGroup='insurance-analytics',
    ResultConfiguration={
        'OutputLocation': f's3://{athena_bucket}/query-results/'
    }
)

query_id = response['QueryExecutionId']
print(f"Query ID: {query_id}")

# Wait for query
for _ in range(30):
    status = athena.get_query_execution(QueryExecutionId=query_id)
    state = status['QueryExecution']['Status']['State']
    if state == 'SUCCEEDED':
        break
    time.sleep(2)

if state == 'SUCCEEDED':
    results = athena.get_query_results(QueryExecutionId=query_id)
    print("\n📊 Query Results:")
    for row in results['ResultSet']['Rows']:
        values = [col.get('VarCharValue', '') for col in row['Data']]
        print(" | ".join(values))
else:
    print(f"Query {state}")
PYTHON

# 5. Publish custom metrics
echo ""
echo "📊 Step 5: Publishing custom metrics..."
python3 scripts/publish_metrics.py

# 6. Check CloudWatch logs
echo ""
echo "📋 Step 6: Checking CloudWatch logs..."
echo "Lambda logs (last 5 minutes):"
aws logs tail /aws/lambda/insurance-claim-validator \
  --since 5m \
  --format short 2>/dev/null || echo "No recent logs"

# 7. Check processed data in S3
echo ""
echo "📦 Step 7: Verifying processed data in S3..."
echo "Processed files:"
aws s3 ls s3://$PROCESSED_BUCKET/claims/ --recursive --human-readable | head -5

# Summary
echo ""
echo "="*60
echo "✅ PIPELINE TEST COMPLETE"
echo "="*60
echo ""
echo "🔗 View Results:"
echo "  Glue: https://console.aws.amazon.com/glue/home#/v2/data-catalog/tables"
echo "  Athena: https://console.aws.amazon.com/athena/home"
echo "  Lambda: https://console.aws.amazon.com/lambda/home#/functions/insurance-claim-validator"
echo "  CloudWatch: https://console.aws.amazon.com/cloudwatch/home"
echo ""
echo "📊 Metrics Published:"
echo "  - Claim amounts and counts"
echo "  - Processing duration"
echo "  - Success/failure rates"
echo ""
echo "="*60
