"""MCP streamable-HTTP client - raw JSON-RPC over httpx.

Why not the official `mcp` SDK? Its transport import path moved between
releases (e.g. `streamablehttp_client` disappearing from
`mcp.client.streamable_http`), which breaks installs depending on version.
The wire protocol is small and stable, so we speak it directly:

  POST <mcp url>  {"jsonrpc":"2.0","id":1,"method":"initialize", ...}
        -> response carries the Mcp-Session-Id header (echoed afterwards)
  POST            {"jsonrpc":"2.0","method":"notifications/initialized"}
  POST            {"jsonrpc":"2.0","id":2,"method":"tools/call",
                   "params":{"name": ..., "arguments": {...}}}

Responses arrive either as plain JSON or as an SSE stream - both handled.
Only search tools are ever called here; post_job is not implemented at all.
"""
import json

import httpx

from .config import settings

PROTOCOL = "2025-03-26"
_state = {"session_id": None, "next_id": 1}


def _next_id() -> int:
    i = _state["next_id"]
    _state["next_id"] += 1
    return i


def _headers() -> dict:
    h = {"Content-Type": "application/json",
         "Accept": "application/json, text/event-stream"}
    if _state["session_id"]:
        h["Mcp-Session-Id"] = _state["session_id"]
    return h


def _messages(text: str) -> list[dict]:
    """Parse a response body that is either plain JSON or an SSE stream."""
    out: list[dict] = []
    t = text.strip()
    if not t:
        return out
    try:
        out.append(json.loads(t))
        return out
    except json.JSONDecodeError:
        pass
    for line in t.splitlines():
        if line.startswith("data:"):
            try:
                out.append(json.loads(line[5:].strip()))
            except json.JSONDecodeError:
                continue
    return out


async def _post(payload: dict, timeout: float = 60.0) -> httpx.Response:
    async with httpx.AsyncClient(timeout=timeout) as c:
        r = await c.post(settings.alumnx_mcp_url, headers=_headers(), json=payload)
    sid = r.headers.get("mcp-session-id")
    if sid:
        _state["session_id"] = sid          # remember/update the session
    return r


async def ensure_session() -> None:
    """initialize handshake (once per process, re-run if the session expires)."""
    if _state["session_id"]:
        return
    payload = {
        "jsonrpc": "2.0", "id": _next_id(), "method": "initialize",
        "params": {
            "protocolVersion": PROTOCOL, "capabilities": {},
            "clientInfo": {"name": "alumnx-agent", "version": "1.0"},
        },
    }
    r = await _post(payload)
    r.raise_for_status()
    # initialized notification - required by the spec, best-effort here
    try:
        await _post({"jsonrpc": "2.0", "method": "notifications/initialized"},
                    timeout=15.0)
    except Exception:
        pass


async def _request(method: str, params: dict | None = None) -> dict | None:
    await ensure_session()
    payload = {"jsonrpc": "2.0", "id": _next_id(), "method": method}
    if params is not None:
        payload["params"] = params
    r = await _post(payload)
    if r.status_code in (400, 404) and _state["session_id"]:
        # session likely expired - re-initialize once and retry
        _state["session_id"] = None
        await ensure_session()
        r = await _post(payload)
    r.raise_for_status()
    msgs = _messages(r.text)
    msg = next((m for m in msgs if m.get("id") == payload["id"]), None)
    if msg is None and msgs:
        msg = msgs[-1]
    if msg is None:
        raise RuntimeError("no response from MCP server")
    if "error" in msg:
        raise RuntimeError(str(msg["error"].get("message", "MCP error"))[:200])
    return msg.get("result")


async def list_tools() -> list[str]:
    result = await _request("tools/list") or {}
    return [t.get("name", "") for t in result.get("tools", [])]


async def call_tool(name: str, arguments: dict) -> dict:
    """Call one tool; returns its result dict (content blocks inside).
    Raises RuntimeError on protocol or tool-level errors."""
    result = await _request("tools/call", {"name": name, "arguments": arguments})
    result = result or {}
    if result.get("isError"):
        texts = [b.get("text", "") for b in result.get("content", [])
                 if isinstance(b, dict)]
        raise RuntimeError((texts[0] if texts else "tool error")[:200])
    return result
