from datetime import datetime
from airflow import DAG
from airflow.operators.bash import BashOperator
with DAG(dag_id='media_ads_daily_pipeline',start_date=datetime(2026,1,1),schedule='@daily',catchup=False,tags=['media-ads']) as dag:
 extract=BashOperator(task_id='extract_api_to_bronze',bash_command='python /opt/airflow/project/scripts/extract_api.py')
 transform=BashOperator(task_id='bronze_to_silver',bash_command='python /opt/airflow/project/src/processing/silver_job.py')
 extract >> transform
