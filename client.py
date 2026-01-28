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

tools = [
    {
        "type": "function",
        "function": {
            "name": "get_weather_forecast",
            "description": "Get weather forecast for a city.",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "City name"}
                },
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
                "properties": {
                    "query": {"type": "string", "description": "Search query"}
                },
                "required": ["query"]
            }
        }
    }
]

def execute_weather(city):
    """Lokalna implementacja logiki pogodowej (symuluje serwer MCP)"""
    api_key = os.getenv("OPENWEATHER_API_KEY")
    try:
        geo_url = f"http://api.openweathermap.org/geo/1.0/direct?q={city}&limit=1&appid={api_key}"
        geo_data = requests.get(geo_url).json()
        if not geo_data: return f"Error: City {city} not found."
        lat, lon = geo_data[0]['lat'], geo_data[0]['lon']
        
        url = f"http://api.openweathermap.org/data/2.5/forecast?lat={lat}&lon={lon}&units=metric&appid={api_key}"
        data = requests.get(url).json()
        
        text = f"Weather in {city}:\n"
        seen_days = set()
        for item in data.get('list', []):
            day = item['dt_txt'].split(" ")[0]
            if day not in seen_days and "12:00" in item['dt_txt']:
                seen_days.add(day)
                text += f"- {item['dt_txt']}: {item['weather'][0]['description']}, {item['main']['temp']}C\n"
        return text
    except Exception as e:
        return f"Weather Error: {e}"

def execute_search(query):
    api_key = os.getenv("TAVILY_API_KEY")
    try:
        tavily = TavilyClient(api_key=api_key)
        response = tavily.search(query=query, max_results=3, include_answer=True)
        return f"Search Result:\n{response.get('answer', '')}\nSites: {[r['url'] for r in response.get('results', [])]}"
    except Exception as e:
        return f"Search Error: {e}"

def run_chat():
    messages = [
        {"role": "system", "content": "You are a helpful Trip Planner Assistant. Use provided tools to check weather and search for places. Be concise."}
    ]

    print("--- Trip Planner AI (vLLM + Tools) ---")
    print("Type 'quit' to exit.")

    while True:
        user_input = input("\nUser: ")
        if user_input.lower() in ["quit", "exit"]:
            break

        messages.append({"role": "user", "content": user_input})

        response = client.chat.completions.create(
            model="Qwen/Qwen2.5-0.5B-Instruct",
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

                result = "Error: Unknown tool"
                if func_name == "get_weather_forecast":
                    result = execute_weather(args.get("city"))
                elif func_name == "web_search":
                    result = execute_search(args.get("query"))
                
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": str(result)
                })
            
            final_response = client.chat.completions.create(
                model="Qwen/Qwen2.5-0.5B-Instruct",
                messages=messages
            )
            final_msg = final_response.choices[0].message.content
            print(f"AI: {final_msg}")
            messages.append({"role": "assistant", "content": final_msg})
        
        else:
            print(f"AI: {msg.content}")
            messages.append({"role": "assistant", "content": msg.content})

if __name__ == "__main__":
    run_chat()