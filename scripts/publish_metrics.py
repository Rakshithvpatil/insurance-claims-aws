#!/usr/bin/env python3
"""Publish custom metrics to CloudWatch"""
import boto3
from datetime import datetime

cloudwatch = boto3.client('cloudwatch')

def publish_claim_metric(claim_amount, claim_type, claim_status):
    """Publish claim metrics to CloudWatch"""
    cloudwatch.put_metric_data(
        Namespace='Insurance/Claims',
        MetricData=[
            {
                'MetricName': 'ClaimAmount',
                'Value': claim_amount,
                'Unit': 'None',
                'Timestamp': datetime.utcnow(),
                'Dimensions': [
                    {'Name': 'ClaimType', 'Value': claim_type},
                    {'Name': 'ClaimStatus', 'Value': claim_status}
                ]
            },
            {
                'MetricName': 'ClaimCount',
                'Value': 1,
                'Unit': 'Count',
                'Timestamp': datetime.utcnow(),
                'Dimensions': [
                    {'Name': 'ClaimType', 'Value': claim_type}
                ]
            }
        ]
    )
    print(f"✅ Published metrics: ${claim_amount} - {claim_type}")

if __name__ == '__main__':
    # Example usage
    publish_claim_metric(15000, 'AUTO', 'APPROVED')
    publish_claim_metric(8500, 'HOME', 'PENDING')
    publish_claim_metric(55000, 'AUTO', 'APPROVED')  # High value alert
