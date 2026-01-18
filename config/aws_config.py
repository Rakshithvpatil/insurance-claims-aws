"""AWS Configuration"""
import os

# S3 Buckets
RAW_BUCKET = os.environ.get('RAW_BUCKET', 'insurance-raw-data-rakshith')
PROCESSED_BUCKET = os.environ.get('PROCESSED_BUCKET', 'insurance-processed-data-rakshith')
SCRIPTS_BUCKET = os.environ.get('SCRIPTS_BUCKET', 'insurance-scripts-rakshith')
STAGING_BUCKET = os.environ.get('STAGING_BUCKET', 'insurance-staging-rakshith')

# AWS Settings
AWS_REGION = os.environ.get('AWS_REGION', 'us-east-1')
GLUE_ROLE_NAME = os.environ.get('GLUE_ROLE_NAME', 'AWSGlueServiceRole-Insurance')

# Print config for verification
if __name__ == '__main__':
    print(f"RAW_BUCKET: {RAW_BUCKET}")
    print(f"PROCESSED_BUCKET: {PROCESSED_BUCKET}")
    print(f"SCRIPTS_BUCKET: {SCRIPTS_BUCKET}")
    print(f"STAGING_BUCKET: {STAGING_BUCKET}")
    print(f"AWS_REGION: {AWS_REGION}")
    print(f"GLUE_ROLE_NAME: {GLUE_ROLE_NAME}")
