from fastmcp import FastMCP
import datetime

mcp = FastMCP("Time Server")

@mcp.tool(description="Get current date in the format 'Year-Month-Day' (YYYY-MM-DD)")
def get_current_date() -> str:
    """Returns the current date."""
    return datetime.date.today().isoformat()

@mcp.tool(description="Get current date and time in ISO 8601 format (YYYY-MM-DDTHH:MM:SS)")
def get_current_datetime() -> str:
    """Returns the current date and time."""
    return datetime.datetime.now().replace(microsecond=0).isoformat()

if __name__ == "__main__":
    print("Starting MCP Time Server on port 8002...")
    mcp.run(transport="streamable-http", port=8002)