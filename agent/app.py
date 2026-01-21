import asyncio
import json
import os

from mcp import Resource
from mcp.types import Prompt

from agent.mcp_client import MCPClient
from agent.dial_client import DialClient
from agent.models.message import Message, Role
from agent.prompts import SYSTEM_PROMPT


# https://remote.mcpservers.org/fetch/mcp
# Pay attention that `fetch` doesn't have resources and prompts

async def main():
    async with MCPClient(mcp_server_url="http://localhost:8005/mcp") as mcp_client:
        resources = await mcp_client.get_resources()
        print(resources)
        tools = await mcp_client.get_tools()
        print(tools)
        dial_client = DialClient(os.getenv("DIAL_API_KEY"), "https://ai-proxy.lab.epam.com", tools, mcp_client)
        messages = [
            Message(role=Role.SYSTEM, content=SYSTEM_PROMPT)
        ]
        prompts = await mcp_client.get_prompts()
        for prompt in prompts:
            print(prompt)
            content = await mcp_client.get_prompt(prompt.name)
            print(content)
            messages.append(
                Message(
                    role=Role.USER,
                    content=f"## Prompt provided by MCP server:\n{prompt.description}\n{content}"
                )
            )
        while True:
            user_input = input("> ").strip()
            if user_input == "exit" or user_input == "quit":
                break
            messages.append(Message(role=Role.USER, content=user_input))
            response = await dial_client.get_completion(messages)
            messages.append(response)
            print(response.content)


if __name__ == "__main__":
    asyncio.run(main())
