import torch.cuda
from transformers import pipeline

model = pipeline(
    task="text-generation",
    model="Qwen/Qwen3-0.6B",
    dtype=torch.bfloat16 if torch.cuda.is_available() else torch.float16,
    device="cuda" if torch.cuda.is_available() else "cpu",
)

prompt = "How important is LLMOps on scale 0-10?"
messages = [{"role": "user", "content": prompt}]

messages = model(messages, max_new_tokens=2048)[0]["generated_text"]
content = messages[-1]["content"].strip()
print("Answer:\n", content)
