import joblib
from sentence_transformers import SentenceTransformer


sentence_model = SentenceTransformer("api/model/sentence_transformer.model")


def load_model(model_path: str):
    model = joblib.load(model_path)
    return model


def predict(model, input_data: dict) -> str:
    text = input_data["text"]  # convert
    embeddings = sentence_model.encode([text])  # encode
    prediction = model.predict(embeddings)  # estimate
    match prediction[0]:  # translete
        case 0:
            result = "negative"
        case 1:
            result = "neutral"
        case 2:
            result = "positive"
        case _:
            result = "unknown"
    return result
