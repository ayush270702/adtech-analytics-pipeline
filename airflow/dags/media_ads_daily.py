from datetime import datetime
from airflow import DAG
from airflow.operators.bash import BashOperator
ENV={"POSTGRES_HOST":"host.docker.internal","DATA_LAKE_PATH":"/opt/airflow/project/data","API_BASE_URL":"http://host.docker.internal:8000"}
with DAG(dag_id="media_ads_daily_pipeline",start_date=datetime(2026,1,1),schedule="@daily",catchup=False,default_args={"owner":"data-engineering","retries":1},tags=["media-ads"]) as dag:
 generate=BashOperator(task_id="generate_synthetic_data",bash_command="cd /opt/airflow/project && python -m scripts.generate_demo_data",env=ENV)
 extract=BashOperator(task_id="extract_api_to_bronze",bash_command="cd /opt/airflow/project && python -m scripts.extract_api",env=ENV)
 silver=BashOperator(task_id="bronze_to_silver",bash_command="cd /opt/airflow/project && python -m src.processing.silver_job",env=ENV)
 quality=BashOperator(task_id="source_silver_reconciliation",bash_command="cd /opt/airflow/project && python -m scripts.run_quality_checks",env=ENV)
 gold=BashOperator(task_id="dbt_gold_models",bash_command="cd /opt/airflow/project && dbt build --project-dir dbt",env=ENV)
 anomaly=BashOperator(task_id="detect_spend_anomalies",bash_command="cd /opt/airflow/project && python -m scripts.detect_anomalies",env=ENV)
 generate >> extract >> silver >> quality >> gold >> anomaly
