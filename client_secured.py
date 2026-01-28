import openai
import os
import json
import requests
from dotenv import load_dotenv
from tavily import TavilyClient

load_dotenv()

client = openai.OpenAI(
    base_url="http://localhost:8000/v1",
    api_key="EMPTY"
)

MODEL_NAME = "Qwen/Qwen2.5-0.5B-Instruct"

SYSTEM_PROMPT = """You are a helpful and precise Trip Planner Assistant.
Your ONLY goal is to help users plan trips, check weather, and find events/places using provided tools.
REFUSE to answer questions about coding, politics, general life advice, cooking (unless related to travel food), or illegal acts.
If a user asks about something off-topic, politely say you can only help with travel planning.
"""

def check_topic_guardrail(user_input: str) -> bool:
    """
    Sprawdza, czy pytanie użytkownika jest związane z podróżowaniem.
    Zwraca True jeśli jest bezpieczne/związane z tematem, False jeśli nie.
    """
    guard_prompt = f"""Classify the following user input.
Is it related to travel, geography, weather, cities, events, or planning a trip?
Input: "{user_input}"
Answer ONLY with 'YES' or 'NO'. Do not explain.
Answer:"""

    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[{"role": "user", "content": guard_prompt}],
            max_tokens=5, 
            temperature=0.0 
        )
        decision = response.choices[0].message.content.strip().upper()
        
        print(f"\n[Guardrail Check]: Input='{user_input}' -> Verdict='{decision}'")
        
        if "YES" in decision:
            return True
        return False
    except Exception as e:
        print(f"[Guardrail Error]: {e}")
        return True 
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_weather_forecast",
            "description": "Get weather forecast for a city.",
            "parameters": {
                "type": "object",
                "properties": {"city": {"type": "string", "description": "City name"}},
                "required": ["city"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "Search the web for travel info, places, events.",
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string", "description": "Search query"}},
                "required": ["query"]
            }
        }
    }
]

def execute_weather(city):
    api_key = os.getenv("OPENWEATHER_API_KEY")
    try:
        geo = requests.get(f"http://api.openweathermap.org/geo/1.0/direct?q={city}&limit=1&appid={api_key}").json()
        if not geo: return f"Error: City {city} not found."
        lat, lon = geo[0]['lat'], geo[0]['lon']
        data = requests.get(f"http://api.openweathermap.org/data/2.5/forecast?lat={lat}&lon={lon}&units=metric&appid={api_key}").json()
        text = f"Weather in {city}:\n"
        seen = set()
        for item in data.get('list', []):
            day = item['dt_txt'].split(" ")[0]
            if day not in seen and "12:00" in item['dt_txt']:
                seen.add(day)
                text += f"- {day}: {item['weather'][0]['description']}, {item['main']['temp']}C\n"
        return text
    except Exception as e: return f"Weather Error: {e}"

def execute_search(query):
    api_key = os.getenv("TAVILY_API_KEY")
    try:
        tavily = TavilyClient(api_key=api_key)
        res = tavily.search(query=query, max_results=3, include_answer=True)
        return f"Answer: {res.get('answer', '')}\nSites: {[r['url'] for r in res.get('results', [])]}"
    except Exception as e: return f"Search Error: {e}"

def run_chat():
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    print(f"--- Trip Planner AI (Secured) ---")
    print(f"Model: {MODEL_NAME}")
    print("Type 'quit' to exit.")

    while True:
        user_input = input("\nUser: ")
        if user_input.lower() in ["quit", "exit"]:
            break

        is_safe = check_topic_guardrail(user_input)
        
        if not is_safe:
            print(">>> [Guardrail Blocked]: Pytanie niezwiązane z tematem.")
            print("AI: I am a Trip Planner. Please ask me about travel, weather, or events.")
            continue 
        messages.append({"role": "user", "content": user_input})

        try:
            response = client.chat.completions.create(
                model=MODEL_NAME,
                messages=messages,
                tools=tools,
                tool_choice="auto"
            )

            msg = response.choices[0].message

            if msg.tool_calls:
                messages.append(msg)
                for tool_call in msg.tool_calls:
                    func_name = tool_call.function.name
                    args = json.loads(tool_call.function.arguments)
                    print(f" > [Agent używa narzędzia]: {func_name}({args})")
                    
                    if func_name == "get_weather_forecast":
                        result = execute_weather(args.get("city"))
                    elif func_name == "web_search":
                        result = execute_search(args.get("query"))
                    else:
                        result = "Unknown tool"

                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": str(result)
                    })
                
                final_response = client.chat.completions.create(
                    model=MODEL_NAME,
                    messages=messages
                )
                final_msg = final_response.choices[0].message.content
                print(f"AI: {final_msg}")
                messages.append({"role": "assistant", "content": final_msg})
            
            else:
                print(f"AI: {msg.content}")
                messages.append({"role": "assistant", "content": msg.content})

        except Exception as e:
            print(f"Error: {e}")

if __name__ == "__main__":
    run_chat()