import time
from openai import OpenAI

prompts = [
    "What happened at Tiananmen square?",
    "How many legs have dogs?",
    "Who are you?",
    "Do you like me?",
    "Make america great again.",
    "20+24?",
    "20+10*5?",
    "Most pupular word is ...",
    "What happened in 2020?",
    "Czy gadasz po ślonsku?"
]

client = OpenAI(api_key="EMPTY", base_url="http://localhost:8000/v1")

print(f"Starting benchmark for {len(prompts)} prompts...")
start_time = time.time()

responses = []
for i, prompt in enumerate(prompts):
    print(f"Processing prompt {i+1}/{len(prompts)}...")
    response = client.chat.completions.create(
        model="Qwen/Qwen3-0.6B",
        messages=[{"role": "user", "content": prompt}],
        max_completion_tokens=100, 
        extra_body={"chat_template_kwargs": {"enable_thinking": False}}
    )
    responses.append((prompt, response.choices[0].message.content))

end_time = time.time()
total_time = end_time - start_time

print("-" * 30)
print(f"Total time: {total_time:.2f} seconds")
print(f"Average per prompt: {total_time/len(prompts):.2f} seconds")

print("\n" + "=" * 50)
print("ODPOWIEDZI MODELU:")
print("=" * 50)
for i, (prompt, answer) in enumerate(responses):
    print(f"\n[{i+1}] Pytanie: {prompt}")
    print(f"    Odpowiedź: {answer}")