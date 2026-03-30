import joblib


def load_model(model_path: str):
    model = joblib.load(model_path)
    return model


def predict(model, input_data: dict) -> str:
    feature_order = ["sepal_length", "sepal_width", "petal_length", "petal_width"]
    features = [input_data[feature] for feature in feature_order]
    prediction = model.predict([features])
    return str(prediction[0])
