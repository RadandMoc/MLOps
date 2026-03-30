import os
from settings import settings
import torch
from transformers import AutoTokenizer, AutoModel


class SentenceEmbeddingModel(torch.nn.Module):
    def __init__(self, model):
        super().__init__()
        self.model = model

    def forward(self, input_ids, attention_mask):
        outputs = self.model(input_ids=input_ids, attention_mask=attention_mask)
        last_hidden_state = outputs.last_hidden_state
        mask_expanded = attention_mask.unsqueeze(-1).expand(last_hidden_state.size()).float()
        sum_embeddings = torch.sum(last_hidden_state * mask_expanded, 1)
        sum_mask = torch.clamp(mask_expanded.sum(1), min=1e-9)
        return sum_embeddings / sum_mask

def export_model_to_onnx():
    print(f"Loading model from {settings.sentence_transformer_dir}...")
    base_model = AutoModel.from_pretrained(settings.sentence_transformer_dir)
    tokenizer = AutoTokenizer.from_pretrained(settings.sentence_transformer_dir)

    model = SentenceEmbeddingModel(base_model)
    model.eval()
    
    dummy_text = "Sample input"
    inputs = tokenizer(dummy_text, return_tensors="pt")

    os.makedirs(os.path.dirname(settings.onnx_embedding_model_path), exist_ok=True)

    with torch.no_grad():
        torch.onnx.export(
            model,
            (inputs["input_ids"], inputs.get("attention_mask")),
            settings.onnx_embedding_model_path,
            input_names=["input_ids", "attention_mask"],
            output_names=["sentence_embedding"],
            dynamic_axes={
                "input_ids": {0: "batch_size", 1: "sequence"},
                "attention_mask": {0: "batch_size", 1: "sequence"},
                "sentence_embedding": {0: "batch_size"},
            },
            opset_version=18,
            dynamo=False,
        )

    tokenizer.save_pretrained(os.path.dirname(settings.onnx_tokenizer_path))
    print(f"ONNX model and tokenizer saved to {settings.model_output_dir}")

if __name__ == "__main__":
    export_model_to_onnx()
