import asyncio
import json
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
            try:
                print(f"Connecting to MCP server: {name} at {url}...")
                read, write, session_id = await self._stack.enter_async_context(
                    streamable_http_client(url)
                )
                session = await self._stack.enter_async_context(ClientSession(read, write))
                await session.initialize()

                tools_resp = await session.list_tools()
                for t in tools_resp.tools:
                    self.clients[t.name] = session
                    self.tools.append(
                        {
                            "type": "function",
                            "function": {
                                "name": t.name,
                                "description": t.description,
                                "parameters": t.inputSchema,
                            },
                        }
                    )
                print(f"Loaded tools from {name}: {[t.name for t in tools_resp.tools]}")
            except Exception as e:
                print(f"Failed to connect to {name}: {e}")

        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self._stack.aclose()

    async def call_tool(self, name: str, args: dict) -> str:
        result = await self.clients[name].call_tool(name, arguments=args)
        return result.content[0].text


async def make_llm_request(prompt: str) -> str:
    mcp_servers = {
        "time_server": "http://localhost:8002/mcp",
    }

    vllm_client = OpenAI(api_key="EMPTY", base_url="http://localhost:8000/v1")

    async with MCPManager(mcp_servers) as mcp:
        if not mcp.tools:
            return "No tools loaded. Check if MCP server is running."

        messages = [
            {
                "role": "system",
                "content": "You are a helpful assistant. Use tools if you need to know the current time or date.",
            },
            {"role": "user", "content": prompt},
        ]

        print("-" * 30)
        print(f"Prompt: {prompt}")

        for i in range(10):
            response = vllm_client.chat.completions.create(
                model="Qwen/Qwen3-0.6B",
                messages=messages,
                tools=mcp.tools,
                tool_choice="auto",
                max_completion_tokens=500,
                extra_body={"chat_template_kwargs": {"enable_thinking": False}},
            )

            resp_message = response.choices[0].message
            
            if not resp_message.tool_calls:
                return resp_message.content

            messages.append(resp_message)
            
            for tool_call in resp_message.tool_calls:
                func_name = tool_call.function.name
                func_args = json.loads(tool_call.function.arguments)

                print(f"Model requests tool execution: '{func_name}' with args {func_args}")
                
                func_result = await mcp.call_tool(func_name, func_args)
                print(f"Tool result: {func_result}")

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "name": func_name,
                        "content": str(func_result),
                    }
                )

if __name__ == "__main__":
    # Test 1: Data
    prompt = "What is the date today?"
    response = asyncio.run(make_llm_request(prompt))
    print("Final Response:\n", response)

    print("\n" + "="*30 + "\n")

    # Test 2: Czas
    prompt = "What is the exact time right now?"
    response = asyncio.run(make_llm_request(prompt))
    print("Final Response:\n", response)