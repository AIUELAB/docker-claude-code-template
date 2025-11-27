#!/usr/bin/env python3
"""Test script for News API MCP server functionality."""

import asyncio
import os
from pathlib import Path

from dotenv import load_dotenv

# Load environment variables
env_path = Path(__file__).parent.parent / ".env.mcp"
load_dotenv(env_path)

NEWS_API_KEY = os.getenv("NEWS_API_KEY")

async def test_news_api() -> bool | None:
    """Test News API functionality."""
    print("🗞️  Testing News API MCP Server")
    print("=" * 50)

    if not NEWS_API_KEY:
        print("❌ NEWS_API_KEY not found in environment")
        return False

    print(f"✅ API Key found: {NEWS_API_KEY[:10]}...")

    # Test basic API connectivity
    import aiohttp

    async with aiohttp.ClientSession() as session:
        # Test top headlines endpoint
        url = "https://newsapi.org/v2/top-headlines"
        params = {
            "apiKey": NEWS_API_KEY,
            "country": "jp",
            "pageSize": 5
        }

        try:
            async with session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    print("✅ API Connection successful")
                    print(f"   Total results: {data.get('totalResults', 0)}")
                    print(f"   Articles fetched: {len(data.get('articles', []))}")

                    if data.get('articles'):
                        print("\n📰 Sample Headlines:")
                        for i, article in enumerate(data['articles'][:3], 1):
                            print(f"   {i}. {article.get('title', 'No title')}")

                    return True
                else:
                    print(f"❌ API returned status {response.status}")
                    text = await response.text()
                    print(f"   Response: {text[:200]}")
                    return False

        except Exception as e:
            print(f"❌ Error connecting to News API: {e}")
            return False

async def test_mcp_server() -> bool:
    """Test MCP server functionality."""
    print("\n🔧 Testing MCP Server Configuration")
    print("=" * 50)

    # Check if MCP server directory exists
    mcp_dir = Path(__file__).parent.parent / "mcp-servers" / "news-api-mcp"
    if mcp_dir.exists():
        print(f"✅ MCP server directory found: {mcp_dir}")

        # Check for main script
        main_script = mcp_dir / "src" / "news_api_mcp" / "__main__.py"
        if main_script.exists():
            print(f"✅ Main script found: {main_script}")
        else:
            print("⚠️  Main script not found at expected location")

        # Check pyproject.toml
        pyproject = mcp_dir / "pyproject.toml"
        if pyproject.exists():
            print("✅ pyproject.toml found")

        return True
    else:
        print(f"❌ MCP server directory not found: {mcp_dir}")
        return False

async def main() -> None:
    """Run all tests."""
    print("🚀 News API MCP Server Test Suite")
    print("=" * 50)

    api_test = await test_news_api()
    mcp_test = await test_mcp_server()

    print("\n📊 Test Results Summary")
    print("=" * 50)
    print(f"   News API Connection: {'✅ PASS' if api_test else '❌ FAIL'}")
    print(f"   MCP Server Setup: {'✅ PASS' if mcp_test else '❌ FAIL'}")

    if api_test and mcp_test:
        print("\n✨ All tests passed! News API MCP server is ready to use.")
        print("   Restart Claude to activate the new MCP server.")
    else:
        print("\n⚠️  Some tests failed. Please check the configuration.")

if __name__ == "__main__":
    asyncio.run(main())
