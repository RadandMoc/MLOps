import datetime
import json
import os
import pendulum

from airflow import DAG
from airflow.providers.standard.operators.python import PythonOperator, PythonVirtualenvOperator

API_KEY = os.environ.get("TWELVEDATA_API_KEY", "")

def get_data(data_interval_start=None):
    import os
    from twelvedata import TDClient
    import pendulum

    td = TDClient(apikey=os.environ["TWELVEDATA_API_KEY"])

    if isinstance(data_interval_start, str):
        data_interval_start = pendulum.parse(data_interval_start)

    print(f"Fetching data for date: {data_interval_start}")
    
    ts = td.exchange_rate(
        symbol="USD/EUR", 
        date=data_interval_start.isoformat()
    )
    data = ts.as_json()
    return data


def save_data(data: dict) -> None:
    print("Saving the data")
    if not data:
        raise ValueError("No data received")

    with open("data.jsonl", "a+") as file:
        file.write(json.dumps(data))
        file.write("\n")


with DAG(
    dag_id="scheduling_with_venvs",
    start_date=datetime.datetime(2025, 1, 1),
    schedule=datetime.timedelta(minutes=1),
    catchup=False,
) as dag:

    get_data_op = PythonVirtualenvOperator(
        task_id="get_data",
        python_callable=get_data,
        requirements=["twelvedata", "pendulum", "lazy_object_proxy"],
        env_vars={"TWELVEDATA_API_KEY": API_KEY},
        serializer="cloudpickle",
        system_site_packages=False,
        op_kwargs={"data_interval_start": "{{ data_interval_start }}"},
    )

    save_data_op = PythonOperator(
        task_id="save_data",
        python_callable=save_data,
        op_kwargs={"data": get_data_op.output},
    )

    get_data_op >> save_data_op