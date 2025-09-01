#!/usr/bin/env python3
"""Test script to verify MCP server is working correctly"""

from crewai_tools import MCPServerAdapter
from mcp import StdioServerParameters
import os

# Disable telemetry
os.environ["OTEL_SDK_DISABLED"] = "true"
os.environ["CREWAI_TELEMETRY_OPT_OUT"] = "true"

def test_mcp_connection():
    """Test the MCP server connection and list available tools"""
    
    print("🧪 Testing MCP Server Connection...")
    print("=" * 60)
    
    # Configure server parameters
    server_params = StdioServerParameters(
        command="python",
        args=["mcp_server/mcp_server.py"],
        env=os.environ.copy(),
    )
    
    try:
        print("📡 Attempting to connect to MCP server...")
        
        with MCPServerAdapter(server_params) as mcp_tools:
            tools_list = list(mcp_tools)
            
            print("\n✅ Successfully connected!")
            print(f"📋 Found {len(tools_list)} tools:\n")
            
            for i, tool in enumerate(tools_list, 1):
                print(f"{i}. {tool.name}")
                print(f"   Description: {tool.description}")
                print(f"   Arguments: {getattr(tool, 'args_schema', 'N/A')}")
                print()
            
            # Test a simple tool
            print("\n🔧 Testing 'intro' tool...")
            intro_tool = next((t for t in tools_list if t.name == "intro"), None)
            if intro_tool:
                result = intro_tool.run()
                print(f"Result: {result}")
            else:
                print("❌ 'intro' tool not found!")
                
    except Exception as e:
        print(f"\n❌ Error connecting to MCP server: {e}")
        print("\nTroubleshooting:")
        print("1. Make sure mcp_server.py is in the mcp_server/ folder")
        print("2. Check that all dependencies are installed")
        print("3. Try running the server manually: python mcp_server/mcp_server.py")
        
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_mcp_connection()