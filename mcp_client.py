# system 
import os, sys
import json
import asyncio
import traceback

# 3rd party
import ollama
from fastmcp import Client

async def main(model:str):
    print(f"Running MCP Client with model: {model}. Type '/quit' to exit.")

    async with Client("http://localhost:8050/sse") as client:
        history = [
            {
                "role": "system", 
                "content": "You are a helpful assistant. Use tools if possible to get the latest information."
            }
        ]

        mcp_tools = await client.list_tools()
        ollama_tools = []

        print("Available tools:")
        for tool in mcp_tools:
            print(f"\t- {tool.name}")
            print(f"\t- {tool.description.split('\n')[0]}")
        print("--- "*20)
        print()
        
        for tool in mcp_tools:
            ollama_tools.append({
                "type": "function", 
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.inputSchema}
            })
        
        while True:
            try:
                user_input = input(">> ").strip()
                if user_input == "/quit":
                    print("Exiting...")
                    break
                elif not user_input:
                    continue

                history.append({"role": "user", "content": user_input})

                response = ollama.chat(model, messages=history, tools=ollama_tools)
                
                # Check if we need to make any functions calls to MCP server.
                if response.message.tool_calls:
                    for tool in response.message.tool_calls:
                        print(f'Calling {tool.function.name}')
                        print(f'\tWith params: {tool.function.arguments}')

                        # call function via MCP server
                        result = await client.call_tool(tool.function.name, tool.function.arguments)
                        
                        # append the results to history as role:tool
                        history.append({
                            'role': 'tool',
                            'content': json.dumps(result, indent=2) if isinstance(result, dict) else str(result),
                            'name': tool.function.name,
                        })

                    # run ollama again to get the final coherent response
                    response = ollama.chat(model, messages=history, tools=ollama_tools)

                # append ollama response
                history.append({
                    'role': 'assistant',
                    'content': response.message.content,
                })
                print(response.message.content)
            except:
                traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main(model='qwen3:4b'))
