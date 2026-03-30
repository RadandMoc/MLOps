import numpy as np
import onnxruntime as ort
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from tokenizers import Tokenizer
from mangum import Mangum

app = FastAPI()

SENTIMENT_MAP = {0: "negative", 1: "neutral", 2:"positive"}

class PredictRequest(BaseModel):
    text: str

class SentimentApp:
    def __init__(self):
        self.tokenizer = Tokenizer.from_file("model/tokenizer.json")
        self.embedding_session = ort.InferenceSession("model/embeddings.onnx")
        self.classifier_session = ort.InferenceSession("model/classifier.onnx")

    def predict(self, text: str):
        encoded = self.tokenizer.encode(text)
        input_ids = np.array([encoded.ids], dtype=np.int64)
        attention_mask = np.array([encoded.attention_mask], dtype=np.int64)

        emb_inputs = {"input_ids": input_ids, "attention_mask": attention_mask}
        embeddings = self.embedding_session.run(None, emb_inputs)[0]

        clf_input_name = self.classifier_session.get_inputs()[0].name
        clf_inputs = {clf_input_name: embeddings.astype(np.float32)}
        prediction = self.classifier_session.run(None, clf_inputs)[0]

        return SENTIMENT_MAP.get(prediction[0], "unknown")

model_service = SentimentApp()

@app.post("/predict")
async def predict(request: PredictRequest):
    try:
        label = model_service.predict(request.text)
        return {"sentiment": label}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

handler = Mangum(app)
