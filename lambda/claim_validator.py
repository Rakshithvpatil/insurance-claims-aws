"""Lambda function to validate insurance claims"""
import json
import boto3
from datetime import datetime

s3 = boto3.client('s3')
sns = boto3.client('sns')

def lambda_handler(event, context):
    """
    Triggered when new claim file uploaded to S3
    Validates claim and sends notification
    """
    
    # Get S3 event details
    bucket = event['Records'][0]['s3']['bucket']['name']
    key = event['Records'][0]['s3']['object']['key']
    
    print(f"Processing: s3://{bucket}/{key}")
    
    try:
        # Download and parse claim file
        obj = s3.get_object(Bucket=bucket, Key=key)
        claim_data = json.loads(obj['Body'].read().decode('utf-8'))
        
        # Validation rules
        validation_results = {
            'claim_id': claim_data.get('claim_id'),
            'timestamp': datetime.utcnow().isoformat(),
            'validations': []
        }
        
        # Rule 1: Claim amount must be positive
        if claim_data.get('claim_amount', 0) <= 0:
            validation_results['validations'].append({
                'rule': 'amount_positive',
                'status': 'FAIL',
                'message': 'Claim amount must be positive'
            })
        else:
            validation_results['validations'].append({
                'rule': 'amount_positive',
                'status': 'PASS'
            })
        
        # Rule 2: Claim amount threshold check
        if claim_data.get('claim_amount', 0) > 50000:
            validation_results['validations'].append({
                'rule': 'high_value_alert',
                'status': 'ALERT',
                'message': f"High-value claim: ${claim_data['claim_amount']}"
            })
        
        # Rule 3: Required fields present
        required_fields = ['claim_id', 'policy_id', 'claim_date', 'claim_amount']
        missing_fields = [f for f in required_fields if not claim_data.get(f)]
        
        if missing_fields:
            validation_results['validations'].append({
                'rule': 'required_fields',
                'status': 'FAIL',
                'message': f"Missing fields: {', '.join(missing_fields)}"
            })
        else:
            validation_results['validations'].append({
                'rule': 'required_fields',
                'status': 'PASS'
            })
        
        # Determine overall status
        failed = any(v['status'] == 'FAIL' for v in validation_results['validations'])
        validation_results['overall_status'] = 'REJECTED' if failed else 'APPROVED'
        
        print(f"Validation result: {validation_results['overall_status']}")
        
        return {
            'statusCode': 200,
            'body': json.dumps(validation_results)
        }
        
    except Exception as e:
        print(f"Error: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }
