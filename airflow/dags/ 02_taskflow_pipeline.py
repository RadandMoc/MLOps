import pandas as pd
import requests
import pendulum
from airflow.decorators import dag, task

@dag(
    dag_id="weather_data_taskflow_api",
    schedule=None,  
    start_date=pendulum.datetime(2025, 1, 1, tz="UTC"),
    catchup=False,
    tags=["lab12", "exercise1"],
)
def weather_dag_etl():
    
    @task()
    def get_data() -> dict:
        print("Fetching data from API")
        url = "https://archive-api.open-meteo.com/v1/archive?latitude=40.7143&longitude=-74.006&start_date=2025-01-01&end_date=2025-12-31&hourly=temperature_2m&timezone=auto"
        resp = requests.get(url)
        resp.raise_for_status()
        data = resp.json()
        return {
            "time": data["hourly"]["time"],
            "temperature": data["hourly"]["temperature_2m"],
        }

    @task()
    def transform(data: dict) -> dict:
        df = pd.DataFrame(data)
        df["temperature"] = df["temperature"].clip(lower=-20, upper=50)
        return df.to_dict(orient="list")

    @task()
    def save_data(data: dict) -> None:
        print("Saving the data")
        df = pd.DataFrame(data)
        df.to_csv("data_taskflow.csv", index=False)

    raw_data = get_data()
    clean_data = transform(raw_data)
    save_data(clean_data)

weather_dag = weather_dag_etl()