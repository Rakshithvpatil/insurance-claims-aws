import sys
from awsglue.transforms import *
from awsglue.utils import getResolvedOptions
from pyspark.context import SparkContext
from awsglue.context import GlueContext
from awsglue.job import Job
from pyspark.sql.functions import *
from datetime import datetime

# Get job parameters
args = getResolvedOptions(sys.argv, [
    'JOB_NAME',
    'RAW_BUCKET',
    'STAGING_BUCKET',
    'PROCESSED_BUCKET'
])

# Initialize Spark context (runs on AWS Glue)
sc = SparkContext()
glueContext = GlueContext(sc)
spark = glueContext.spark_session
job = Job(glueContext)
job.init(args['JOB_NAME'], args)

print("="*80)
print("🚀 INSURANCE ETL - RUNNING ON AWS GLUE CLOUD")
print("="*80)

# Read from S3
input_path = f"s3://{args['RAW_BUCKET']}/claims/raw/*/*/*/*.csv"
print(f"\n📖 Reading: {input_path}")

df = spark.read.csv(input_path, header=True, inferSchema=True)
print(f"✅ Loaded {df.count():,} records")

# Data Quality
print("\n🔍 Data Quality Checks...")
df_clean = df.dropDuplicates(['claim_id']) \
    .filter(col('claim_amount') > 0) \
    .filter(col('claim_amount') < 1000000) \
    .filter(col('fraud_score').between(0, 1))

print(f"✅ Clean records: {df_clean.count():,}")

# Feature Engineering
print("\n🔧 Feature Engineering...")
df_featured = df_clean \
    .withColumn('claim_age_days', datediff(current_date(), col('claim_date'))) \
    .withColumn('claim_severity', 
        when(col('claim_amount') < 1000, 'Low')
        .when(col('claim_amount') < 10000, 'Medium')
        .when(col('claim_amount') < 50000, 'High')
        .otherwise('Critical')) \
    .withColumn('high_risk', 
        when((col('fraud_score') > 0.7) | (col('claim_amount') > 50000), True)
        .otherwise(False)) \
    .withColumn('processing_ts', current_timestamp()) \
    .withColumn('year', year(col('claim_date'))) \
    .withColumn('month', month(col('claim_date')))

print("✅ Features added")

# Write to Staging (Parquet format)
output_path = f"s3://{args['STAGING_BUCKET']}/claims-staged/"
print(f"\n💾 Writing to: {output_path}")

df_featured.write \
    .mode('overwrite') \
    .partitionBy('year', 'month', 'claim_type') \
    .parquet(output_path)

print("✅ Data written to staging")

# Create summary
print("\n📊 Creating summary...")
summary = df_featured.groupBy('claim_type', 'claim_severity') \
    .agg(
        count('*').alias('total_claims'),
        sum('claim_amount').alias('total_amount'),
        avg('claim_amount').alias('avg_amount'),
        sum(when(col('high_risk'), 1).otherwise(0)).alias('high_risk_count')
    )

summary_path = f"s3://{args['PROCESSED_BUCKET']}/summaries/"
summary.write.mode('overwrite').parquet(summary_path)

print("✅ Summary created")

# Fraud alerts
fraud_alerts = df_featured.filter(col('high_risk') == True)
alerts_path = f"s3://{args['PROCESSED_BUCKET']}/fraud-alerts/"
fraud_alerts.write.mode('overwrite').parquet(alerts_path)

print(f"🚨 Generated {fraud_alerts.count()} fraud alerts")

print("\n" + "="*80)
print("✅ ETL JOB COMPLETE")
print("="*80)

job.commit()
