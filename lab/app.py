from fastapi import FastAPI
import inference
from training import load_data, train_model, save_model
from api.models.iris import PredictRequest, PredictResponse


app = FastAPI()
try:
    model = inference.load_model("model.joblib")
except FileNotFoundError:
    X, y = load_data()
    model = train_model(X, y)
    save_model(model, "model.joblib")


@app.get("/")
def welcome_root():
    return {"message": "Welcome to the ML API"}


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/predict")
def predict(request: PredictRequest) -> PredictResponse:
    prediction = inference.predict(model, request.dict())
    return PredictResponse(prediction=prediction)


# uv run uvicorn app:app --reload --port=8000
