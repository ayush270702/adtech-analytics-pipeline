"""Validate Bronze JSON envelopes, quarantine invalid rows, write Silver Parquet and publish to Postgres."""
import os
from pathlib import Path
from pyspark.sql import SparkSession, functions as F, types as T
import psycopg
from dotenv import load_dotenv

load_dotenv()
ROOT = Path(os.getenv("DATA_LAKE_PATH", "./data"))
DSN = dict(dbname=os.getenv("POSTGRES_DB", "media_ads"), user=os.getenv("POSTGRES_USER", "ads_admin"),
           password=os.environ["POSTGRES_PASSWORD"], host=os.getenv("POSTGRES_HOST", "localhost"),
           port=int(os.getenv("POSTGRES_PORT", "5432")))

DATASETS = {
    "ad_daily_performance": {
        "keys": ["ad_id", "report_date"],
        "columns": ["performance_id", "ad_id", "report_date", "impressions", "clicks", "spend",
                    "conversions", "attributed_revenue", "video_views", "source_updated_at"],
        "casts": {"performance_id":"long","ad_id":"long","report_date":"date","impressions":"long",
                  "clicks":"long","spend":"decimal(14,2)","conversions":"long",
                  "attributed_revenue":"decimal(14,2)","video_views":"long"},
        "conflict": "(ad_id,report_date)"
    },
    "ad_audience_performance": {
        "keys": ["ad_id", "audience_id", "report_date"],
        "columns": ["audience_performance_id","ad_id","audience_id","report_date","impressions",
                    "clicks","spend","conversions","source_updated_at"],
        "casts": {"audience_performance_id":"long","ad_id":"long","audience_id":"long","report_date":"date",
                  "impressions":"long","clicks":"long","spend":"decimal(14,2)","conversions":"long"},
        "conflict": "(ad_id,audience_id,report_date)"
    },
    "campaign_daily_budget": {
        "keys": ["campaign_id", "report_date"],
        "columns": ["campaign_budget_id","campaign_id","report_date","allocated_budget","actual_spend","source_updated_at"],
        "casts": {"campaign_budget_id":"long","campaign_id":"long","report_date":"date",
                  "allocated_budget":"decimal(14,2)","actual_spend":"decimal(14,2)"},
        "conflict": "(campaign_id,report_date)"
    }
}

def read_dataset(spark, dataset):
    paths = [str(p) for p in (ROOT / "bronze" / dataset).glob("ingest_date=*/run_id=*/part-*.json")]
    if not paths:
        return None
    raw = spark.read.option("multiLine", False).json(paths)
    return raw.select(F.explode_outer("data").alias("r")).select("r.*")

def publish_rows(dataset, frame):
    spec = DATASETS[dataset]
    columns = spec["columns"]
    with psycopg.connect(**DSN) as conn:
        for row in frame.select(*columns).toLocalIterator():
            values = [row[c] for c in columns]
            placeholders = ",".join(["%s"] * len(columns))
            updates = [c for c in columns if c not in spec["keys"]]
            set_clause = ",".join(f"{c}=EXCLUDED.{c}" for c in updates)
            query = (f"INSERT INTO silver.{dataset} ({','.join(columns)}) VALUES ({placeholders}) "
                     f"ON CONFLICT {spec['conflict']} DO UPDATE SET {set_clause}, processed_at=CURRENT_TIMESTAMP")
            conn.execute(query, values)

def main():
    spark = SparkSession.builder.appName("media-ads-bronze-silver").getOrCreate()
    try:
        for dataset, spec in DATASETS.items():
            raw = read_dataset(spark, dataset)
            if raw is None:
                print(f"Skip {dataset}: no Bronze files")
                continue
            clean = raw
            for column, dtype in spec["casts"].items():
                if column in clean.columns:
                    clean = clean.withColumn(column, F.col(column).cast(dtype))
            valid_condition = None
            for key in spec["keys"]:
                condition = F.col(key).isNotNull()
                valid_condition = condition if valid_condition is None else valid_condition & condition
            for metric in ("impressions","clicks","spend","conversions","attributed_revenue","video_views","allocated_budget","actual_spend"):
                if metric in clean.columns:
                    valid_condition = valid_condition & (F.col(metric).isNull() | (F.col(metric) >= 0))
            valid = clean.filter(valid_condition).dropDuplicates(spec["keys"])
            rejected = clean.filter(~valid_condition)
            silver_path = ROOT / "silver" / dataset
            quarantine_path = ROOT / "quarantine" / dataset
            valid.write.mode("overwrite").parquet(str(silver_path))
            if rejected.limit(1).count():
                rejected.write.mode("append").parquet(str(quarantine_path))
            publish_rows(dataset, valid)
            print(f"{dataset}: silver={valid.count()}, quarantined={rejected.count()}")
    finally:
        spark.stop()

if __name__ == "__main__":
    main()
