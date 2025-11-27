#!/bin/bash
# Codex MCP Server Wrapper Script

# Set the OpenAI API key from environment or provide your own
export OPENAI_API_KEY="${OPENAI_API_KEY:-CHANGE_ME_OPENAI_API_KEY}"

# Run Codex MCP server
exec codex mcp serve