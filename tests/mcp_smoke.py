"""Exercise MCP over real stdio rather than calling tool functions directly."""
import asyncio
import os
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def main():
    with TemporaryDirectory() as d:
        root=Path(d); (root/"papers").mkdir(); (root/"data").mkdir()
        examples=Path(__file__).resolve().parent.parent/"examples"
        shutil.copy(examples/"synthetic-paper.txt",root/"papers")
        shutil.copy(examples/"example_data.csv",root/"data")
        params=StdioServerParameters(command=sys.executable,args=["-m","eco_agent.mcp_server"],
                env={**os.environ,"ECO_WORKSPACE":d})
        async with stdio_client(params) as (r,w):
            async with ClientSession(r,w) as session:
                await session.initialize()
                tools=await session.list_tools()
                names={x.name for x in tools.tools}
                assert {"index_papers","read_page","run_registered_method","method_candidates","draft_method_card"}<=names
                result=await session.call_tool("index_papers",{})
                assert not result.isError
                result=await session.call_tool("reading_progress",{})
                assert not result.isError
                result=await session.call_tool("run_registered_method",{"method_id":"summary_statistics","file":"example_data.csv","column":"value"})
                assert not result.isError
                assert '"mean": 4' in result.content[0].text or '"mean":4' in result.content[0].text
                print("MCP stdio smoke passed:",len(names),"tools")
if __name__=="__main__": asyncio.run(main())
