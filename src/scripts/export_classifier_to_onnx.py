import joblib
import os
from skl2onnx import convert_sklearn
from skl2onnx.common.data_types import FloatTensorType
from settings import settings

def export_classifier():
    print(f"Loading classifier from {settings.classifier_joblib_path}...")
    classifier = joblib.load(settings.classifier_joblib_path)

    initial_type = [("float_input", FloatTensorType([None, settings.embedding_dim]))]

    print("Converting classifier to ONNX...")
    onnx_model = convert_sklearn(classifier, initial_types=initial_type)

    os.makedirs(os.path.dirname(settings.onnx_classifier_path), exist_ok=True)
    with open(settings.onnx_classifier_path, "wb") as f:
        f.write(onnx_model.SerializeToString())
    print(f"Saved: {settings.onnx_classifier_path}")

if __name__ == "__main__":
    export_classifier()
