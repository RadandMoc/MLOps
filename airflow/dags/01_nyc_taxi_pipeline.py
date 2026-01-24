import pendulum
from airflow import DAG
from airflow.providers.standard.operators.python import PythonVirtualenvOperator

S3_BUCKET = "mlops-data"
RAW_PATH = "raw"
PROCESSED_PATH = "processed"

def download_data(**kwargs):
    import requests
    import s3fs
    
    s3_opts = {
        "key": "test",
        "secret": "test",
        "client_kwargs": {
            "endpoint_url": "http://localstack:4566",
            "region_name": "us-east-1"
        }
    }
    
    logical_date = kwargs["logical_date"]
    if isinstance(logical_date, str):
        import pendulum
        logical_date = pendulum.parse(logical_date)

    year = logical_date.format("YYYY")
    month = logical_date.format("MM")
    
    url = f"https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_{year}-{month}.parquet"
    print(f"Downloading from {url}...")
    
    response = requests.get(url)
    try:
        response.raise_for_status()
    except Exception:
        print(f"File not found or error for {url}. Skipping (might be future date).")
        return None
    
    s3_path = f"s3://{kwargs['bucket']}/{kwargs['raw_path']}/yellow_tripdata_{year}-{month}.parquet"
    
    fs = s3fs.S3FileSystem(**s3_opts)
    
    print(f"Saving to {s3_path}...")
    with fs.open(s3_path, "wb") as f:
        f.write(response.content)
        
    return s3_path

def process_data(input_path, **kwargs):
    import polars as pl
    import s3fs
    import os
    
    if not input_path:
        print("No input path provided (probably skipped download).")
        return

    s3_opts = {
        "key": "test",
        "secret": "test",
        "client_kwargs": {
            "endpoint_url": "http://localstack:4566",
            "region_name": "us-east-1"
        }
    }
    
    local_input = "/tmp/input_data.parquet"
    print(f"Downloading from {input_path} to {local_input}...")
    
    fs = s3fs.S3FileSystem(**s3_opts)
    try:
        fs.get(input_path, local_input)
    except Exception as e:
        print(f"Error downloading file from S3: {e}")
        raise e

    print(f"Reading local parquet {local_input}...")
    df = pl.read_parquet(local_input)

    processed_df = (
        df.group_by(
            pl.col("tpep_pickup_datetime").dt.date().alias("date")
        )
        .agg(
            pl.count().alias("count")
        )
        .sort("date")
    )
    
    logical_date = kwargs["logical_date"]
    if isinstance(logical_date, str):
        import pendulum
        logical_date = pendulum.parse(logical_date)

    year = logical_date.format("YYYY")
    month = logical_date.format("MM")
    
    output_path = f"s3://{kwargs['bucket']}/{kwargs['processed_path']}/daily_rides_{year}-{month}.parquet"
    local_output = "/tmp/processed_data.parquet"
    
    print(f"Saving processed data locally to {local_output}...")
    processed_df.write_parquet(local_output)
    
    print(f"Uploading to {output_path}...")
    fs.put(local_output, output_path)
    
    print(processed_df.head())
    
    if os.path.exists(local_input):
        os.remove(local_input)
    if os.path.exists(local_output):
        os.remove(local_output)
        
    return output_path

with DAG(
    dag_id="01_nyc_taxi_pipeline",
    start_date=pendulum.datetime(2024, 1, 1, tz="UTC"),
    schedule="@monthly",
    catchup=True, 
    max_active_runs=1,
    tags=["homework", "nyc_taxi", "venv"]
) as dag:
    
    download_op = PythonVirtualenvOperator(
        task_id="download_data",
        python_callable=download_data,
        requirements=["requests", "s3fs", "pendulum"],
        op_kwargs={
            "bucket": S3_BUCKET,
            "raw_path": RAW_PATH,
        },
        system_site_packages=False,
    )
    
    process_op = PythonVirtualenvOperator(
        task_id="process_data",
        python_callable=process_data,
        requirements=["polars", "s3fs", "pyarrow", "pendulum"],
        op_kwargs={
            "input_path": download_op.output,
            "bucket": S3_BUCKET,
            "processed_path": PROCESSED_PATH
        },
        system_site_packages=False,
    )

    download_op >> process_op