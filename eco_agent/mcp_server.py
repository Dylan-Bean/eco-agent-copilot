"""DSH-compatible MCP stdio adapter. No credentials or model implied."""
import os
from mcp.server.fastmcp import FastMCP
from .core import Library
from .methods import cards,execute

mcp=FastMCP("eco_agent")
ROOT=os.getenv("ECO_WORKSPACE","workspace")

def call(method,*args):
    lib=Library(ROOT)
    try: return getattr(lib,method)(*args)
    finally: lib.close()

@mcp.tool()
def index_papers() -> list[dict]:
    """Index the user's local workspace/papers PDF or text files, deduplicate by SHA256."""
    return call("index")

@mcp.tool()
def reading_progress() -> dict:
    """Return completed structured pages and paper counts, not scientific review sign-off."""
    return call("status")

@mcp.tool()
def pending_pages(limit: int=10) -> list[dict]:
    """Locate unread pages; use one paper's full context when interpreting its pages."""
    return call("pending",limit)

@mcp.tool()
def read_page(paper_id: str,page: int) -> dict:
    """Read a single source page. Ask before sending sensitive material to an external model."""
    return call("page",paper_id,page)

@mcp.tool()
def record_page(paper_id: str,page: int,payload: dict) -> dict:
    """Record narrative, concepts and methods with verbatim page quotes. See README schema."""
    return call("record",paper_id,page,payload)

@mcp.tool()
def method_candidates() -> list[dict]:
    """Merge duplicate method names and source references into a draft candidate library."""
    return call("candidates")

@mcp.tool()
def draft_method_card(method_id: str) -> dict:
    """Construct a source-linked candidate card. Implementation and validation remain pending."""
    return call("draft_card",method_id)

@mcp.tool()
def knowledge_search(query: str,top_k: int=5) -> list[dict]:
    """Find evidence-linked concepts/method candidates with transparent lexical ranking."""
    return call("search",query,top_k)

@mcp.tool()
def list_registered_methods() -> list[dict]:
    """Only these tested example or explicitly registered tools are executable."""
    return cards()

@mcp.tool()
def run_registered_method(method_id: str,file: str,column: str) -> dict:
    """Run a known method against a CSV in workspace/data; return result and limitations."""
    return execute(ROOT,method_id,file,column)

if __name__=="__main__": mcp.run(transport="stdio")
