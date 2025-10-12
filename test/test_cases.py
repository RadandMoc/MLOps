from fastapi.testclient import TestClient
from app import app, model
import inference

client = TestClient(app)


def test_predict_positive():
    response = client.post(
        "/predict", json={"text": "What a great MLOps lecture, I am very satisfied"}
    )
    assert response.status_code == 200
    json_response = response.json()
    assert "prediction" in json_response
    assert json_response["prediction"] == "positive"


def test_predict_negative():
    response = client.post("/predict", json={"text": "Oh God, please NO!!"})
    assert response.status_code == 200
    json_response = response.json()
    assert "prediction" in json_response
    assert json_response["prediction"] == "negative"


def test_predict_neutral():
    response = client.post("/predict", json={"text": "The fastest car is red."})
    assert response.status_code == 200
    json_response = response.json()
    assert "prediction" in json_response
    assert json_response["prediction"] == "neutral"


def test_predict_empty_input():
    response = client.post("/predict", json={"text": ""})
    assert response.status_code == 422


def test_predict_invalid_input_type():
    response = client.post("/predict", json={"text": 12345})
    assert response.status_code == 422
    json_response = response.json()
    assert "detail" in json_response
    assert json_response["detail"][0]["msg"] == "Input should be a valid string"


def test_load_model_from_file():
    loaded_model = inference.load_model("api/model/classifier.joblib")
    assert loaded_model is not None


def test_inference_logic():
    positive_input = {"text": "What a great MLOps lecture, I am very satisfied"}
    positive_prediction = inference.predict(model, positive_input)
    assert positive_prediction == "positive"

    negative_input = {"text": "Oh God, please NO!!"}
    negative_prediction = inference.predict(model, negative_input)
    assert negative_prediction == "negative"

    neutral_input = {"text": "The fastest car is red."}
    neutral_prediction = inference.predict(model, neutral_input)
    assert neutral_prediction == "neutral"
