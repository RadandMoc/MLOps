import boto3
import os
from settings import settings

def download_artifacts():
    s3 = boto3.client("s3")
    os.makedirs(settings.artifacts_dir, exist_ok=True)

    print(f"Downloading {settings.s3_classifier_key}...")
    s3.download_file(settings.s3_bucket, settings.s3_classifier_key, settings.classifier_joblib_path)

    print(f"Downloading {settings.s3_model_dir_key} content...")
    objects = s3.list_objects_v2(Bucket=settings.s3_bucket, Prefix=settings.s3_model_dir_key)
    for obj in objects.get('Contents', []):
        key = obj['Key']
        dest_path = os.path.join("artifacts", key)
        os.makedirs(os.path.dirname(dest_path), exist_ok=True)
        if not key.endswith('/'): 
            s3.download_file(settings.s3_bucket, key, dest_path)

if __name__ == "__main__":
    download_artifacts()
