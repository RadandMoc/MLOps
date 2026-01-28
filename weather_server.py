from fastmcp import FastMCP
import requests
import os
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

API_KEY = os.getenv("OPENWEATHER_API_KEY")
BASE_URL = "http://api.openweathermap.org/data/2.5"

mcp = FastMCP("Weather Server")

def get_coordinates(city_name: str):
    url = f"http://api.openweathermap.org/geo/1.0/direct?q={city_name}&limit=1&appid={API_KEY}"
    response = requests.get(url)
    if response.status_code == 200 and response.json():
        data = response.json()[0]
        return data['lat'], data['lon']
    return None, None

@mcp.tool(description="Get weather forecast for up to 5 days. Returns forecast for every 3 hours.")
def get_weather_forecast(city: str) -> str:
    """
    Retrieves 5-day weather forecast (3-hour steps). Use this for short-term planning.
    Args:
        city: Name of the city.
    """
    if not API_KEY:
        return "Error: OPENWEATHER_API_KEY not found."
    
    lat, lon = get_coordinates(city)
    if lat is None:
        return f"Error: Could not find coordinates for city '{city}'."

    url = f"{BASE_URL}/forecast?lat={lat}&lon={lon}&units=metric&appid={API_KEY}"
    
    response = requests.get(url)
    if response.status_code != 200:
        return f"Error fetching forecast: {response.text}"

    data = response.json()
    forecast_text = f"5-day Weather forecast for {city} (3-hour intervals):\n"
    processed_dates = set()
    
    for item in data.get('list', []):
        dt_txt = item.get('dt_txt') 
        date_str = dt_txt.split(" ")[0]
        time_str = dt_txt.split(" ")[1]
        
        if "12:00" in time_str or date_str not in processed_dates:
             if date_str not in processed_dates:
                processed_dates.add(date_str)
             elif "12:00" not in time_str:
                continue 

             temp = item['main']['temp']
             desc = item['weather'][0]['description']
             forecast_text += f"- {dt_txt}: {desc}, Temp: {temp}°C\n"
    
    return forecast_text

@mcp.tool(description="Get daily weather forecast for up to 5 days. Returns description, temp, and rain info.")
def get_daily_forecast(city: str, days: int = 1) -> str:
    """
    Retrieves daily forecast. Use this for short-term planning (up to 5 days).
    Args:
        city: Name of the city.
        days: Number of days to forecast (max 5).
    """
    if not API_KEY:
        return "Error: OPENWEATHER_API_KEY not found."
    
    lat, lon = get_coordinates(city)
    if lat is None:
        return f"Error: Could not find coordinates for city '{city}'."

    cnt = min(days, 5)
    url = f"{BASE_URL}/forecast/daily?lat={lat}&lon={lon}&cnt={cnt}&units=metric&appid={API_KEY}"
    
    response = requests.get(url)
    if response.status_code != 200:
        return f"Error fetching forecast: {response.text}"

    data = response.json()
    forecast_text = f"Weather forecast for {city}:\n"
    
    for day in data.get('list', []):
        date = datetime.fromtimestamp(day['dt']).strftime('%Y-%m-%d')
        desc = day['weather'][0]['description']
        temp_day = day['temp']['day']
        temp_min = day['temp']['min']
        temp_max = day['temp']['max']
        rain = day.get('rain', 0)
        
        forecast_text += (f"- {date}: {desc}, Temp: {temp_day}°C (Min: {temp_min}, Max: {temp_max}), "
                          f"Rain: {rain}mm\n")
    
    return forecast_text

@mcp.tool(description="Get monthly average weather statistics.")
def get_monthly_average(city: str, month: int) -> str:
    """
    Retrieves historical averages.
    """
    if not API_KEY:
        return "Error: OPENWEATHER_API_KEY not found."

    lat, lon = get_coordinates(city)
    if lat is None:
        return f"Error: Could not find coordinates for city '{city}'."
    
    url = f"https://history.openweathermap.org/data/2.5/aggregated/month?lat={lat}&lon={lon}&month={month}&appid={API_KEY}"
    
    response = requests.get(url)
    if response.status_code == 401:
        return "Error: This API key does not support historical data (Paid feature)."
    if response.status_code != 200:
        return f"Error fetching stats: {response.text}"

    data = response.json()
    result = data.get('result', {})
    temp = result.get('temp', {})
    precipitation = result.get('precipitation', {})
    
    return (f"Monthly average for {city} in month {month}:\n"
            f"- Average Temp: {temp.get('mean', 'N/A')} K\n" 
            f"- Record High: {temp.get('record_max', 'N/A')} K\n"
            f"- Record Low: {temp.get('record_min', 'N/A')} K\n"
            f"- Average Precipitation: {precipitation.get('mean', 'N/A')} mm")

if __name__ == "__main__":
    print("Starting MCP Weather Server on port 8001...")
    mcp.run(transport="streamable-http", port=8001)