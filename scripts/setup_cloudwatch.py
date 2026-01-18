#!/usr/bin/env python3
"""Setup CloudWatch monitoring and alarms"""
import boto3
import os
import json

region = os.environ.get('AWS_REGION', 'us-east-1')
cloudwatch = boto3.client('cloudwatch', region_name=region)
logs = boto3.client('logs', region_name=region)

print("📈 Setting up CloudWatch monitoring...")

# Create log group for application logs
print("📋 Creating log groups...")
log_groups = [
    '/aws/insurance/claims-processing',
    '/aws/insurance/etl-pipeline',
    '/aws/insurance/validation'
]

for log_group in log_groups:
    try:
        logs.create_log_group(logGroupName=log_group)
        logs.put_retention_policy(
            logGroupName=log_group,
            retentionInDays=7  # Keep logs for 7 days
        )
        print(f"✅ Log group created: {log_group}")
    except logs.exceptions.ResourceAlreadyExistsException:
        print(f"ℹ️  Log group exists: {log_group}")

# Create metric filter for Lambda errors
print("🔍 Creating metric filter...")
try:
    logs.put_metric_filter(
        logGroupName='/aws/lambda/insurance-claim-validator',
        filterName='LambdaErrors',
        filterPattern='[ERROR]',
        metricTransformations=[{
            'metricName': 'LambdaErrorCount',
            'metricNamespace': 'Insurance/Lambda',
            'metricValue': '1',
            'defaultValue': 0
        }]
    )
    print("✅ Metric filter created: LambdaErrors")
except Exception as e:
    print(f"ℹ️  Metric filter exists or error: {e}")

# Create alarms
print("🚨 Creating CloudWatch alarms...")

alarms = [
    {
        'AlarmName': 'HighValueClaimAlert',
        'ComparisonOperator': 'GreaterThanThreshold',
        'EvaluationPeriods': 1,
        'MetricName': 'ClaimAmount',
        'Namespace': 'Insurance/Claims',
        'Period': 300,
        'Statistic': 'Maximum',
        'Threshold': 50000.0,
        'AlarmDescription': 'Alert when claim exceeds $50,000',
        'Unit': 'None'
    },
    {
        'AlarmName': 'LambdaErrorRate',
        'ComparisonOperator': 'GreaterThanThreshold',
        'EvaluationPeriods': 2,
        'MetricName': 'Errors',
        'Namespace': 'AWS/Lambda',
        'Period': 300,
        'Statistic': 'Sum',
        'Threshold': 5.0,
        'AlarmDescription': 'Alert when Lambda errors exceed 5 in 5 minutes',
        'Dimensions': [
            {
                'Name': 'FunctionName',
                'Value': 'insurance-claim-validator'
            }
        ]
    },
    {
        'AlarmName': 'GlueJobFailures',
        'ComparisonOperator': 'GreaterThanThreshold',
        'EvaluationPeriods': 1,
        'MetricName': 'glue.driver.aggregate.numFailedTasks',
        'Namespace': 'Glue',
        'Period': 300,
        'Statistic': 'Sum',
        'Threshold': 1.0,
        'AlarmDescription': 'Alert when Glue job has failed tasks'
    }
]

for alarm in alarms:
    try:
        cloudwatch.put_metric_alarm(**alarm)
        print(f"✅ Alarm created: {alarm['AlarmName']}")
    except Exception as e:
        print(f"ℹ️  {alarm['AlarmName']}: {str(e)[:50]}")

# Create dashboard
print("📊 Creating CloudWatch dashboard...")

dashboard_body = {
    "widgets": [
        {
            "type": "metric",
            "x": 0,
            "y": 0,
            "width": 12,
            "height": 6,
            "properties": {
                "metrics": [
                    ["AWS/Lambda", "Invocations", {"stat": "Sum", "label": "Lambda Invocations"}],
                    [".", "Errors", {"stat": "Sum", "label": "Lambda Errors"}],
                    [".", "Duration", {"stat": "Average", "label": "Avg Duration (ms)"}]
                ],
                "view": "timeSeries",
                "stacked": False,
                "region": region,
                "title": "Lambda Performance",
                "period": 300
            }
        },
        {
            "type": "metric",
            "x": 12,
            "y": 0,
            "width": 12,
            "height": 6,
            "properties": {
                "metrics": [
                    ["AWS/Glue", "glue.driver.aggregate.numCompletedTasks", {"stat": "Sum"}],
                    [".", "glue.driver.aggregate.numFailedTasks", {"stat": "Sum"}]
                ],
                "view": "timeSeries",
                "stacked": False,
                "region": region,
                "title": "Glue Job Status",
                "period": 300
            }
        },
        {
            "type": "metric",
            "x": 0,
            "y": 6,
            "width": 12,
            "height": 6,
            "properties": {
                "metrics": [
                    ["Insurance/Claims", "ClaimAmount", {"stat": "Sum", "label": "Total Claims $"}],
                    [".", ".", {"stat": "Average", "label": "Avg Claim $"}],
                    [".", ".", {"stat": "Maximum", "label": "Max Claim $"}]
                ],
                "view": "timeSeries",
                "stacked": False,
                "region": region,
                "title": "Claims Analytics",
                "period": 300
            }
        },
        {
            "type": "log",
            "x": 12,
            "y": 6,
            "width": 12,
            "height": 6,
            "properties": {
                "query": f"SOURCE '/aws/lambda/insurance-claim-validator'\n| fields @timestamp, @message\n| filter @message like /ERROR/\n| sort @timestamp desc\n| limit 20",
                "region": region,
                "title": "Recent Lambda Errors",
                "stacked": False
            }
        }
    ]
}

try:
    cloudwatch.put_dashboard(
        DashboardName='InsuranceClaimsDashboard',
        DashboardBody=json.dumps(dashboard_body)
    )
    print("✅ Dashboard created: InsuranceClaimsDashboard")
except Exception as e:
    print(f"ℹ️  Dashboard exists or error: {str(e)[:50]}")

# Create custom metrics script
print("📝 Creating custom metrics helper...")
with open('scripts/publish_metrics.py', 'w') as f:
    f.write('''#!/usr/bin/env python3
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
''')

print()
print("="*60)
print("✅ CLOUDWATCH SETUP COMPLETE")
print("="*60)
print(f"🔗 Console: https://console.aws.amazon.com/cloudwatch")
print(f"📊 Dashboard: InsuranceClaimsDashboard")
print(f"🚨 Alarms: HighValueClaimAlert, LambdaErrorRate, GlueJobFailures")
print(f"📋 Log Groups: {len(log_groups)} created")
print(f"💰 Cost: Free tier 10 custom metrics, then $0.30/metric/month")
print("="*60)
print()
print("View dashboard:")
print(f"https://{region}.console.aws.amazon.com/cloudwatch/home?region={region}#dashboards:name=InsuranceClaimsDashboard")
