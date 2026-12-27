"""Subprocess entry for tests/test_mcp_stdio.py: serve a fake context on stdio."""

from mcp_support import make_context

from luatgt.mcp.stdio import serve

if __name__ == "__main__":
    serve(make_context())
