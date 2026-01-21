from contextlib import asynccontextmanager
from typing import Optional, Any

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from mcp.types import CallToolResult, TextContent, GetPromptResult, ReadResourceResult, Resource, TextResourceContents, BlobResourceContents, Prompt
from pydantic import AnyUrl


class MCPClient:
    """Handles MCP server connection and tool execution"""

    def __init__(self, mcp_server_url: str) -> None:
        self.mcp_server_url = mcp_server_url
        self.session: Optional[ClientSession] = None
        self._streams_context = None
        self._session_context = None

    async def __aenter__(self):
        self._streams_context = streamable_http_client(self.mcp_server_url)
        read_stream, write_stream, _ = await self._streams_context.__aenter__()
        self._session_context = ClientSession(read_stream, write_stream)
        self.session = await self._session_context.__aenter__()
        init_result = await self.session.initialize()
        print(init_result)
        return self



    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session and self._session_context:
            await self._session_context.__aexit__(exc_type, exc_val, exc_tb)
        if self._streams_context:
            await self._streams_context.__aexit__(exc_type, exc_val, exc_tb)

    @asynccontextmanager
    async def context(self):
        streams_context = streamable_http_client(self.mcp_server_url)
        async with streams_context as (read_stream, write_stream, _):
            async with ClientSession(read_stream, write_stream) as session:
                self.session = session
                init_result = await self.session.initialize()
                print(init_result)
                yield self
        self.session = None

    async def get_tools(self) -> list[dict[str, Any]]:
        """Get available tools from MCP server"""
        if not self.session:
            raise RuntimeError("MCP client not connected. Call connect() first.")
        result = await self.session.list_tools()
        return [{
            "type": "function",
            "function":
                {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.inputSchema
                }
            } for tool in result.tools
        ]


    async def call_tool(self, tool_name: str, tool_args: dict[str, Any]) -> Any:
        """Call a specific tool on the MCP server"""
        if not self.session:
            raise RuntimeError("MCP client not connected. Call connect() first.")
        tool_result: CallToolResult = await self.session.call_tool(tool_name, tool_args)
        content = tool_result.content[0]
        print(f"    ⚙️: {content}\n")
        if isinstance(content, TextContent):
            return content.text
        else:
            return content

    async def get_resources(self) -> list[Resource]:
        """Get available resources from MCP server"""
        if not self.session:
            raise RuntimeError("MCP client not connected.")
        try:
            return (await self.session.list_resources()).resources
        except Exception as e:
            print(e)
            return []

    async def get_resource(self, uri: AnyUrl) -> str:
        """Get specific resource content"""
        if not self.session:
            raise RuntimeError("MCP client not connected.")
        resource = await self.session.read_resource(uri)
        resource_contents = resource.contents[0]
        match resource_contents:
            case TextResourceContents():
                return resource_contents.text
            case BlobResourceContents():
                return resource_contents.blob

    async def get_prompts(self) -> list[Prompt]:
        """Get available prompts from MCP server"""
        if not self.session:
            raise RuntimeError("MCP client not connected.")
        try:
            return (await self.session.list_prompts()).prompts
        except Exception as e:
            print(e)
            return []

    async def get_prompt(self, name: str) -> str:
        """Get specific prompt content"""
        if not self.session:
            raise RuntimeError("MCP client not connected.")
        content_list = []
        prompt = await self.session.get_prompt(name)
        for message in prompt.messages:
            if not hasattr(message, "content"):
                continue
            match message.content:
                case TextContent():
                    content_list.append(message.content.text)
                case str():
                    content_list.append(message.content)
        return "\n".join(content_list)
