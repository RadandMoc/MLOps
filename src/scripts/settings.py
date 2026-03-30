import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    s3_bucket: str = os.getenv("S3_BUCKET", "mlops-lab11-models-radoslaw-mocarski")
    s3_classifier_key: str = "classifier.joblib"
    s3_model_dir_key: str = "sentence_transformer.model/"
    
    artifacts_dir: str = "artifacts"
    classifier_joblib_path: str = "artifacts/classifier.joblib"
    sentence_transformer_dir: str = "artifacts/sentence_transformer.model"
    
    model_output_dir: str = "model"
    onnx_classifier_path: str = "model/classifier.onnx"
    onnx_embedding_model_path: str = "model/embeddings.onnx"
    onnx_tokenizer_path: str = "model/tokenizer.json"
    
    embedding_dim: int = 384

settings = Settings()
