import json
import polars as pl
from openai import OpenAI
from typing import Callable

def read_remote_csv(url: str) -> str:
    """Reads a remote CSV file and returns the first 10 rows as string."""
    try:
        print(f"DEBUG: Downloading CSV from {url}...")
        df = pl.read_csv(url)
        preview = df.head(10)
        return f"Shape: {df.shape}. Content preview:\n{preview}"
    except Exception as e:
        return f"Error reading CSV: {str(e)}"

def read_remote_parquet(url: str) -> str:
    """Reads a remote Parquet file and returns the first 10 rows as string."""
    try:
        print(f"DEBUG: Downloading Parquet from {url}...")
        df = pl.read_parquet(url)
        preview = df.head(4)
        return f"Shape: {df.shape}. Content preview:\n{preview}"
    except Exception as e:
        return f"Error reading Parquet: {str(e)}"


def get_tool_definitions() -> tuple[list[dict], dict[str, Callable]]:
    tool_definitions = [
        {
            "type": "function",
            "function": {
                "name": "read_remote_csv",
                "description": "Reads a remote CSV file from a URL and returns a preview of data.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "url": {
                            "type": "string",
                            "description": "The URL of the CSV file to read.",
                        }
                    },
                    "required": ["url"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "read_remote_parquet",
                "description": "Reads a remote Parquet file from a URL and returns a preview of data.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "url": {
                            "type": "string",
                            "description": "The URL of the Parquet file to read.",
                        }
                    },
                    "required": ["url"],
                },
            },
        },
    ]

    tool_name_to_callable = {
        "read_remote_csv": read_remote_csv,
        "read_remote_parquet": read_remote_parquet,
    }

    return tool_definitions, tool_name_to_callable

def make_llm_request(prompt: str):
    client = OpenAI(api_key="EMPTY", base_url="http://localhost:8000/v1")
    
    messages = [
        {"role": "system", "content": "You are a data analyst. Use provided tools to read files from URLs."},
        {"role": "user", "content": prompt},
    ]

    tool_definitions, tool_name_to_func = get_tool_definitions()

    for i in range(5): 
        response = client.chat.completions.create(
            model="Qwen/Qwen3-0.6B",
            messages=messages,
            tools=tool_definitions,
            tool_choice="auto",
            max_completion_tokens=500, 
            extra_body={"chat_template_kwargs": {"enable_thinking": False}},
        )
        resp_message = response.choices[0].message
        messages.append(resp_message.model_dump())

        if resp_message.tool_calls:
            for tool_call in resp_message.tool_calls:
                func_name = tool_call.function.name
                func_args = json.loads(tool_call.function.arguments)
                
                print(f"--- LLM Decided to call: {func_name} ---")
                
                func = tool_name_to_func[func_name]
                func_result = func(**func_args)

                messages.append({
                    "role": "tool",
                    "content": str(func_result),
                    "tool_call_id": tool_call.id,
                })
        else:
            return resp_message.content

    return "Loop limit reached."

if __name__ == "__main__":

    print("======= CSV =======")
    csv_url = "https://raw.githubusercontent.com/j-adamczyk/ApisTox_dataset/master/outputs/dataset_final.csv"
    print(f"Testing with URL: {csv_url}")
    print("-" * 30)
    prompt = f"Please read the CSV file from this URL: {csv_url} and tell me what are the columns in this dataset?"
    final_answer = make_llm_request(prompt)
    print("\nFINAL ANSWER:\n", final_answer)


    print("======= PARQUET =======")
    par_url = "https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2024-01.parquet"
    print(f"Testing with URL: {par_url}")
    print("-" * 30)
    prompt = f"Please read the Parquet file from this URL: {par_url} and tell me what are the columns in this dataset?"
    final_answer = make_llm_request(prompt)
    print("\nFINAL ANSWER:\n", final_answer)