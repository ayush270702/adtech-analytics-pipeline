import os
from pathlib import Path
from pyspark.sql import SparkSession,functions as F
def main():
 root=Path(os.getenv('DATA_LAKE_PATH','./data'));source=str(root/'bronze'/'ad_daily_performance'/'**'/'*.json');target=str(root/'silver'/'ad_daily_performance');spark=SparkSession.builder.appName('media-ads-bronze-to-silver').getOrCreate();raw=spark.read.option('multiLine',True).json(source);rows=raw.select(F.explode('data').alias('r')).select('r.*')
 clean=rows.withColumn('report_date',F.to_date('report_date')).withColumn('impressions',F.col('impressions').cast('long')).withColumn('clicks',F.col('clicks').cast('long')).withColumn('spend',F.col('spend').cast('decimal(14,2)')).dropDuplicates(['ad_id','report_date']).filter(F.col('ad_id').isNotNull()&F.col('report_date').isNotNull()).withColumn('processed_at',F.current_timestamp());clean.write.mode('overwrite').parquet(target);print(f'Silver rows: {clean.count()} -> {target}');spark.stop()
if __name__=='__main__':main()
