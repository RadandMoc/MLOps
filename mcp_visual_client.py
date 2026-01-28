import asyncio
import json
import base64
from contextlib import AsyncExitStack
from openai import OpenAI
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

class MCPManager:
    def __init__(self, servers: dict[str, str]):
        self.servers = servers
        self.clients = {}
        self.tools = []
        self._stack = AsyncExitStack()

    async def __aenter__(self):
        for name, url in self.servers.items():
            read, write, session_id = await self._stack.enter_async_context(streamable_http_client(url))
            session = await self._stack.enter_async_context(ClientSession(read, write))
            await session.initialize()
            tools_resp = await session.list_tools()
            for t in tools_resp.tools:
                self.clients[t.name] = session
                self.tools.append({"type": "function", "function": {"name": t.name, "description": t.description, "parameters": t.inputSchema}})
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self._stack.aclose()

    async def call_tool(self, name: str, args: dict) -> str:
        result = await self.clients[name].call_tool(name, arguments=args)
        return result.content[0].text

async def make_llm_request(prompt: str):
    mcp_servers = {"plot_server": "http://localhost:8003/mcp"}
    vllm_client = OpenAI(api_key="EMPTY", base_url="http://localhost:8000/v1")

    async with MCPManager(mcp_servers) as mcp:
        messages = [
            {"role": "system", "content": "You are a helpful assistant. Use the line_plot tool to visualize data provided by user."},
            {"role": "user", "content": prompt},
        ]

        response = vllm_client.chat.completions.create(
            model="Qwen/Qwen3-0.6B",
            messages=messages,
            tools=mcp.tools,
            tool_choice="auto", 
            max_completion_tokens=500,
            extra_body={"chat_template_kwargs": {"enable_thinking": False}},
        )

        resp_message = response.choices[0].message
        
        if resp_message.tool_calls:
            for tool_call in resp_message.tool_calls:
                func_name = tool_call.function.name
                func_args = json.loads(tool_call.function.arguments)
                
                print(f"Generate plot for args: {func_args}")
                
                base64_image = await mcp.call_tool(func_name, func_args)
                
                try:
                    if len(base64_image) > 100 and " " not in base64_image[:50]:
                        with open("result_plot.png", "wb") as f:
                            f.write(base64.b64decode(base64_image))
                        print("\nSUCCESS! Plot saved as 'result_plot.png'")
                        return "Plot generated and saved."
                    else:
                        print("Result is not a valid image.")
                except Exception as e:
                    print(f"Error saving image: {e}")
                
                return "Tool executed."
        else:
            print("Model did not call the tool. Response:", resp_message.content)

if __name__ == "__main__":
    data_prompt = "Call line_plot function with data=[10, 25, 15, 40, 30] and title='My Sales'."
    asyncio.run(make_llm_request(data_prompt))