import os
import datetime
import pandas as pd
import requests
import pendulum
from airflow.decorators import dag, task
from airflow.operators.python import get_current_context

@dag(
    dag_id="04_backfilling_weather",
    schedule=datetime.timedelta(days=7),      
    start_date=pendulum.datetime(2025, 1, 1, tz="UTC"),
    end_date=pendulum.datetime(2025, 2, 1, tz="UTC"),
    catchup=True,                             
    tags=["lab12", "exercise2"],
)
def backfilling_dag():

    @task()
    def fetch_weekly_forecast() -> list[dict]:
        context = get_current_context()
        start_dt = context["data_interval_start"]
        api_end_dt = start_dt + datetime.timedelta(days=6)

        print(f"Fetching forecast for interval: {start_dt.date()} to {api_end_dt.date()}")

        url = "https://historical-forecast-api.open-meteo.com/v1/forecast"
        
        params = {
            "latitude": 40.7143,
            "longitude": -74.006,
            "start_date": start_dt.strftime("%Y-%m-%d"),
            "end_date": api_end_dt.strftime("%Y-%m-%d"),
            "daily": ["temperature_2m_max", "temperature_2m_min"],
            "timezone": "America/New_York"
        }

        resp = requests.get(url, params=params)
        resp.raise_for_status()
        data = resp.json()
        daily = data.get("daily", {})
        times = daily.get("time", [])
        max_temps = daily.get("temperature_2m_max", [])
        min_temps = daily.get("temperature_2m_min", [])

        results = []
        for t, t_max, t_min in zip(times, max_temps, min_temps):
            results.append({
                "date": t,
                "temp_max": t_max,
                "temp_min": t_min,
                "forecast_run_date": start_dt.strftime("%Y-%m-%d")
            })
        
        return results

    @task()
    def save_to_csv(weather_data: list[dict]):
        if not weather_data:
            return
        
        filename = "weather_forecasts_jan_2025.csv"
        df = pd.DataFrame(weather_data)
        file_exists = os.path.isfile(filename)
        print(f"Appending {len(df)} rows to {filename}")
        df.to_csv(filename, mode='a', header=not file_exists, index=False)

    data = fetch_weekly_forecast()
    save_to_csv(data)

backfilling_dag = backfilling_dag()