import pendulum
from airflow.decorators import dag, task
from airflow.providers.postgres.hooks.postgres import PostgresHook

default_args = {
    "owner": "airflow",
    "retries": 1,
    "retry_delay": pendulum.duration(minutes=1),
}

@dag(
    dag_id="02_model_training_pipeline",
    start_date=pendulum.datetime(2024, 1, 1, tz="UTC"),
    schedule=None,
    catchup=False,
    tags=["homework", "mlops", "training"],
    default_args=default_args
)
def model_training_pipeline():
    
    @task.virtualenv(
        requirements=["s3fs", "polars", "scikit-learn", "pandas", "joblib", "pyarrow"],
        system_site_packages=False
    )
    def prepare_datasets():
        """
        Pobiera dane, dzieli na train/test i zapisuje tymczasowo na S3.
        """
        import s3fs
        import polars as pl
        import os
        import shutil

        S3_BUCKET_DATA = "mlops-data"
        PROCESSED_PATH = "processed"
        
        s3_opts = {
            "key": "test",
            "secret": "test",
            "client_kwargs": {"endpoint_url": "http://localstack:4566", "region_name": "us-east-1"}
        }
        fs = s3fs.S3FileSystem(**s3_opts)
        
        glob_path = f"s3://{S3_BUCKET_DATA}/{PROCESSED_PATH}/*.parquet"
        files = fs.glob(glob_path)
        if not files:
            raise ValueError(f"Brak plików danych w {glob_path}!")
            
        print(f"Znaleziono pliki: {files}")
        
        temp_dir = "/tmp/training_data"
        if os.path.exists(temp_dir):
            shutil.rmtree(temp_dir)
        os.makedirs(temp_dir)
        
        dfs = []
        try:
            for i, s3_file in enumerate(files):
                full_s3_path = s3_file if s3_file.startswith("s3://") else f"s3://{s3_file}"
                local_file = f"{temp_dir}/part_{i}.parquet"
                
                print(f"Pobieranie {full_s3_path}...")
                fs.get(full_s3_path, local_file)
                dfs.append(pl.read_parquet(local_file))
            
            full_df = pl.concat(dfs).sort("date")
            
            full_df = full_df.with_columns(pl.col("date").dt.strftime("%Y-%m").alias("month_str"))
            months = full_df["month_str"].unique().sort().to_list()
            
            if len(months) < 2:
                print("Mniej niż 2 miesiące danych. Robię prosty split 80/20.")
                split_idx = int(len(full_df) * 0.8)
                train_df = full_df.slice(0, split_idx)
                test_df = full_df.slice(split_idx, len(full_df) - split_idx)
            else:
                last_month = months[-1]
                print(f"Podział miesięczny. Testowy miesiąc: {last_month}")
                train_df = full_df.filter(pl.col("month_str") != last_month)
                test_df = full_df.filter(pl.col("month_str") == last_month)
            
            print(f"Train size: {len(train_df)}, Test size: {len(test_df)}")
            
            local_train = f"{temp_dir}/train.parquet"
            local_test = f"{temp_dir}/test.parquet"
            
            train_df.write_parquet(local_train)
            test_df.write_parquet(local_test)
            
            s3_train_path = f"s3://{S3_BUCKET_DATA}/temp/train.parquet"
            s3_test_path = f"s3://{S3_BUCKET_DATA}/temp/test.parquet"
            
            print("Wysyłanie zbiorów na S3...")
            fs.put(local_train, s3_train_path)
            fs.put(local_test, s3_test_path)
                
            return {
                "train_path": s3_train_path, 
                "test_path": s3_test_path, 
                "train_size": len(train_df)
            }
        finally:
            if os.path.exists(temp_dir):
                shutil.rmtree(temp_dir)

    @task.virtualenv(
        requirements=["s3fs", "polars", "scikit-learn", "pandas", "joblib", "pyarrow"],
        system_site_packages=False,
        multiple_outputs=True
    )
    def train_model(data_paths: dict, model_type: str, hyperparameters: dict):
        """
        Trenuje model. Pobiera dane lokalnie, trenuje, wysyła model na S3.
        """
        import s3fs
        import polars as pl
        import joblib
        import os
        from sklearn.linear_model import Ridge
        from sklearn.ensemble import RandomForestRegressor
        from sklearn.svm import SVR
        from sklearn.model_selection import GridSearchCV
        from sklearn.metrics import mean_absolute_error

        S3_BUCKET_MODELS = "mlops-models"

        s3_opts = {
            "key": "test",
            "secret": "test",
            "client_kwargs": {"endpoint_url": "http://localstack:4566", "region_name": "us-east-1"}
        }
        fs = s3fs.S3FileSystem(**s3_opts)
        
        local_train = "/tmp/train.parquet"
        local_test = "/tmp/test.parquet"
        
        try:
            print(f"Pobieranie danych treningowych z {data_paths['train_path']}...")
            fs.get(data_paths["train_path"], local_train)
            fs.get(data_paths["test_path"], local_test)
            
            train_df = pl.read_parquet(local_train)
            test_df = pl.read_parquet(local_test)
            
            def prepare_features(df):
                return df.select([
                    pl.col("date").dt.ordinal_day().alias("day_of_year"),
                    pl.col("date").dt.weekday().alias("weekday"),
                    pl.col("count").alias("target")
                ]).to_pandas()

            train_pd = prepare_features(train_df)
            test_pd = prepare_features(test_df)
            
            X_train = train_pd[["day_of_year", "weekday"]]
            y_train = train_pd["target"]
            X_test = test_pd[["day_of_year", "weekday"]]
            y_test = test_pd["target"]
            
            print(f"Trenowanie modelu: {model_type}...")
            model = None
            if model_type == "ridge":
                model = Ridge(**hyperparameters)
                model.fit(X_train, y_train)
            elif model_type == "rf":
                rf = RandomForestRegressor(random_state=42)
                if "param_grid" in hyperparameters:
                    grid = GridSearchCV(rf, hyperparameters["param_grid"], cv=3, scoring="neg_mean_absolute_error")
                    grid.fit(X_train, y_train)
                    model = grid.best_estimator_
                    print(f"Najlepsze parametry RF: {grid.best_params_}")
                else:
                    model = RandomForestRegressor(**hyperparameters, random_state=42)
                    model.fit(X_train, y_train)
            elif model_type == "svm":
                model = SVR(**hyperparameters)
                model.fit(X_train, y_train)
            else:
                raise ValueError(f"Nieznany typ modelu: {model_type}")
                
            preds = model.predict(X_test)
            mae = mean_absolute_error(y_test, preds)
            print(f"Model {model_type} MAE: {mae}")
            
            model_filename = f"model_{model_type}.pkl"
            local_model_path = f"/tmp/{model_filename}"
            joblib.dump(model, local_model_path)
            
            s3_model_path = f"s3://{S3_BUCKET_MODELS}/temp/{model_filename}"
            print(f"Wysyłanie modelu do {s3_model_path}...")
            fs.put(local_model_path, s3_model_path)
            
            return {
                "model_name": model_type,
                "mae": mae,
                "s3_path": s3_model_path,
                "training_set_size": data_paths["train_size"]
            }
        finally:
            if os.path.exists(local_train): os.remove(local_train)
            if os.path.exists(local_test): os.remove(local_test)

    @task.virtualenv(
        requirements=["s3fs"],
        system_site_packages=False
    )
    def select_best_model(results: list):
        import s3fs
        S3_BUCKET_MODELS = "mlops-models"
        
        best_result = min(results, key=lambda x: x["mae"])
        print(f"Najlepszy model: {best_result['model_name']} z MAE: {best_result['mae']}")
        
        s3_opts = {
            "key": "test",
            "secret": "test",
            "client_kwargs": {"endpoint_url": "http://localstack:4566", "region_name": "us-east-1"}
        }
        fs = s3fs.S3FileSystem(**s3_opts)
        
        final_path = f"s3://{S3_BUCKET_MODELS}/best_model.pkl"
        fs.copy(best_result["s3_path"], final_path)
        print(f"Zapisano najlepszy model jako {final_path}")
        
        for res in results:
            if fs.exists(res["s3_path"]):
                fs.rm(res["s3_path"])
                
        return best_result

    @task
    def log_to_postgres(best_model_info, all_results):
        hook = PostgresHook(postgres_conn_id="postgres_ml")
        import datetime
        now = datetime.datetime.now()
        
        for res in all_results:
            sql = """
                INSERT INTO model_performance (training_date, model_name, training_set_size, test_mae)
                VALUES (%s, %s, %s, %s);
            """
            hook.run(sql, parameters=(
                now, 
                res["model_name"], 
                res["training_set_size"], 
                res["mae"]
            ))
            print(f"Zalogowano wynik dla {res['model_name']}")

    data_meta = prepare_datasets()
    
    ridge_res = train_model(
        data_paths=data_meta, 
        model_type="ridge", 
        hyperparameters={"alpha": 1.0}
    )
    
    rf_res = train_model(
        data_paths=data_meta, 
        model_type="rf", 
        hyperparameters={"param_grid": {"n_estimators": [50, 100], "max_depth": [5, 10]}}
    )
    
    svm_res = train_model(
        data_paths=data_meta, 
        model_type="svm", 
        hyperparameters={"kernel": "rbf", "C": 1.0}
    )
    
    all_results = [ridge_res, rf_res, svm_res]
    best_model = select_best_model(all_results)
    log_to_postgres(best_model, all_results)

pipeline = model_training_pipeline()