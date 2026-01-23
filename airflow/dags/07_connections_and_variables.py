import pendulum
from airflow import DAG
from airflow.models import Variable
from airflow.providers.standard.operators.python import PythonOperator, PythonVirtualenvOperator
from airflow.providers.postgres.hooks.postgres import PostgresHook

def get_data(api_key: str, date_str: str) -> dict:
    import os
    from twelvedata import TDClient
    
    print(f"Using API Key: {api_key[:3]}***")
    print(f"Fetching data for date: {date_str}")
    
    td = TDClient(apikey=api_key)
    
    try:
        ts = td.exchange_rate(symbol="USD/EUR", date=date_str)
        return ts.as_json()
    except Exception as e:
        print(f"Error fetching data: {e}")
        raise e

def save_data_to_db(data: dict) -> None:
    print("Saving data to Postgres...")
    
    if not data:
        raise ValueError("No data received from API")

    pg_hook = PostgresHook(postgres_conn_id="postgres_external")
    
    sql = """
        INSERT INTO exchange_rates (symbol, rate, timestamp)
        VALUES (%s, %s, to_timestamp(%s));
    """
    
    pg_hook.run(sql, parameters=(
        data['symbol'], 
        data['rate'], 
        data['timestamp']
    ))
    print("Data saved successfully.")

with DAG(
    dag_id="07_connections_and_variables",
    schedule=None,
    start_date=pendulum.datetime(2025, 1, 1, tz="UTC"),
    catchup=False,
    tags=["lab", "postgres", "variables"]
) as dag:

    api_key = Variable.get("TWELVEDATA_API_KEY")

    get_data_op = PythonVirtualenvOperator(
        task_id="get_data",
        python_callable=get_data,
        requirements=["twelvedata"],
        op_kwargs={
            "api_key": api_key, 
            "date_str": "{{ logical_date }}" 
        },
        system_site_packages=False,
    )

    save_data_op = PythonOperator(
        task_id="save_data_to_db",
        python_callable=save_data_to_db,
        op_kwargs={"data": get_data_op.output},
    )

    get_data_op >> save_data_op