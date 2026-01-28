from fastmcp import FastMCP
import matplotlib.pyplot as plt
import io
import base64
from typing import List

mcp = FastMCP("Visualizer")

@mcp.tool(description="Generate a line plot from data. Returns base64 encoded image string.")
def line_plot(
    data: List[float], 
    title: str = "Chart", 
    x_label: str = "X", 
    y_label: str = "Y", 
    legend: bool = False
) -> str:
    """Creates a line plot and returns base64 image."""
    print(f"Generating plot for data: {data[:5]}...") 
    
    plt.figure(figsize=(10, 6))
    plt.plot(data, label="Data Series")
    plt.title(title)
    plt.xlabel(x_label)
    plt.ylabel(y_label)
    plt.grid(True)
    
    if legend:
        plt.legend()
    
    buf = io.BytesIO()
    plt.savefig(buf, format="png")
    buf.seek(0)
    
    img_str = base64.b64encode(buf.read()).decode("utf-8")
    plt.close()
    
    return img_str

if __name__ == "__main__":
    print("Starting Plot Server on port 8003...")
    mcp.run(transport="streamable-http", port=8003)