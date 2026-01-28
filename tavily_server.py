from fastmcp import FastMCP
from tavily import TavilyClient
import os
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("TAVILY_API_KEY")
mcp = FastMCP("Tavily Search Server")

@mcp.tool(description="Search the web for travel information, places, and events.")
def web_search(query: str) -> str:
    """
    Performs a web search using Tavily API.
    Args:
        query: The search query (e.g., 'best restaurants in Krakow', 'events in Paris next week').
    """
    if not API_KEY:
        return "Error: TAVILY_API_KEY not found."

    try:
        tavily = TavilyClient(api_key=API_KEY)
        
        response = tavily.search(query=query, search_depth="basic", max_results=5, include_answer=True)
        
        result_text = f"Search results for '{query}':\n\n"
        
        if response.get('answer'):
             result_text += f"Summary: {response['answer']}\n\n"
        
        for res in response.get('results', []):
            title = res.get('title', 'No title')
            content = res.get('content', 'No content')
            url = res.get('url', '#')
            result_text += f"--- {title} ---\nSource: {url}\n{content}\n\n"
            
        return result_text

    except Exception as e:
        return f"Error performing search: {str(e)}"

if __name__ == "__main__":
    print("Starting Tavily MCP Server on port 8002...")
    mcp.run(transport="streamable-http", port=8002)