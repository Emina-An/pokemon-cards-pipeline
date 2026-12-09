import os
import sys
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator

# folder where src/ and data/ are (in Docker it is set in docker-compose.yml)
PROJECT_DIR = os.environ.get("PROJECT_DIR", os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_DIR)

from src.scraper import scrape
from src.cleaner import clean
from src.loader import load

default_args = {
    "owner": "airflow",
    "retries": 2,                         # if a task fails, try 2 more times
    "retry_delay": timedelta(minutes=5),  # wait 5 minutes between tries
}

with DAG(
    dag_id="tcgplayer_pokemon_pipeline",
    description="Scrape Pokemon products from tcgplayer.com, clean them and load into SQLite",
    start_date=datetime(2026, 12, 1),
    schedule="@daily",   # once every 24 hours
    catchup=False,       # do not run for the days that already passed
    max_active_runs=1,
    default_args=default_args,
) as dag:

    scraping = PythonOperator(task_id="scraping", python_callable=scrape)
    cleaning = PythonOperator(task_id="cleaning", python_callable=clean)
    loading = PythonOperator(task_id="loading", python_callable=load)

    scraping >> cleaning >> loading
