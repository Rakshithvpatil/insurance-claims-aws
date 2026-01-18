"""
Triggers Glue job execution
"""

import boto3
import time

glue = boto3.client('glue')
job_name = 'insurance-claims-etl'

print(f"🚀 Starting: {job_name}")
print("⏳ Running on AWS Glue servers...")

response = glue.start_job_run(JobName=job_name)
run_id = response['JobRunId']

print(f"📝 Run ID: {run_id}")

# Monitor
while True:
    status = glue.get_job_run(JobName=job_name, RunId=run_id)
    state = status['JobRun']['JobRunState']
    
    print(f"Status: {state}")
    
    if state in ['SUCCEEDED', 'FAILED', 'STOPPED']:
        if state == 'SUCCEEDED':
            print("\n✅ JOB COMPLETE!")
        else:
            print(f"\n❌ JOB {state}")
        break
    
    time.sleep(30)
