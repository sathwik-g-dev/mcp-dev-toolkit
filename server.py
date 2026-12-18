"""
MCP Dev Toolkit - MCP Server Entrypoint (mcp 2.x)

This server provides three categories of tools:
- Database tools (SQLite): list_tables, describe_table, run_readonly_query
- Document tools: search_docs, read_doc
- Data validation tools: validate_json_schema
"""

from mcp.server.mcpserver import MCPServer

# Create the MCP server
mcp = MCPServer("mcp-dev-toolkit")

# Import and register tools
from tools.db_tools import register_db_tools
from tools.doc_tools import register_doc_tools
from tools.data_tools import register_data_tools

register_db_tools(mcp)
register_doc_tools(mcp)
register_data_tools(mcp)


if __name__ == "__main__":
    mcp.run()