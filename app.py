from fastapi import FastAPI
import inference
from api.model.sentence_transformers import PredictRequest, PredictResponse


app = FastAPI()
model = inference.load_model("api/model/classifier.joblib")


@app.get("/")
def welcome_root():
    return {"message": "I work"}


@app.post("/predict")
def predict(request: PredictRequest) -> PredictResponse:
    prediction = inference.predict(model, request.model_dump())
    return PredictResponse(prediction=prediction)


# uv run uvicorn app:app --reload --port=8000
