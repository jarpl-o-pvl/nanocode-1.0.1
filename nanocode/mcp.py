"""Model Context Protocol (MCP) client helpers for NanoCode."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from .config import config_dir


MCP_PATH = config_dir() / "mcp_servers.json"


def load_servers() -> dict:
    try:
        data = json.loads(MCP_PATH.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
    except (OSError, ValueError):
        pass
    return {"servers": []}


def save_servers(data: dict) -> None:
    MCP_PATH.parent.mkdir(parents=True, exist_ok=True)
    MCP_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def list_servers() -> list[dict]:
    data = load_servers()
    servers = data.get("servers")
    return [s for s in servers if isinstance(s, dict)] if isinstance(servers, list) else []


def call_tool(server: dict, tool_name: str, arguments: dict | None = None) -> dict:
    """Call an MCP tool over stdio. Returns {ok, result, error}."""
    command = server.get("command")
    if not command:
        return {"ok": False, "result": None, "error": "нет команды сервера"}
    args = server.get("args") or []
    if not isinstance(args, list):
        args = []
    try:
        proc = subprocess.run(
            [command, *args],
            input=json.dumps(
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {"name": tool_name, "arguments": arguments or {}},
                }
            )
            + "\n",
            capture_output=True,
            text=True,
            timeout=60,
        )
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "result": None, "error": str(exc)}
    # parse last JSON line
    lines = [line for line in proc.stdout.splitlines() if line.strip()]
    if not lines:
        return {"ok": False, "result": None, "error": proc.stderr.strip() or "пустой ответ"}
    try:
        payload = json.loads(lines[-1])
    except json.JSONDecodeError:
        return {"ok": False, "result": None, "error": "некорректный JSON от сервера"}
    if "error" in payload:
        return {"ok": False, "result": None, "error": str(payload["error"])}
    return {"ok": True, "result": payload.get("result"), "error": None}


def handshake(server: dict) -> dict:
    """Send initialize request to an MCP server."""
    command = server.get("command")
    if not command:
        return {"ok": False, "error": "нет команды сервера"}
    args = server.get("args") or []
    if not isinstance(args, list):
        args = []
    try:
        proc = subprocess.run(
            [command, *args],
            input=json.dumps(
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "initialize",
                    "params": {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {},
                        "clientInfo": {"name": "nanocode", "version": "1.0.1 Beta"},
                    },
                }
            )
            + "\n",
            capture_output=True,
            text=True,
            timeout=30,
        )
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)}
    lines = [line for line in proc.stdout.splitlines() if line.strip()]
    if not lines:
        return {"ok": False, "error": proc.stderr.strip() or "пустой ответ"}
    try:
        payload = json.loads(lines[-1])
    except json.JSONDecodeError:
        return {"ok": False, "error": "некорректный JSON от сервера"}
    return {"ok": True, "result": payload.get("result"), "error": None}


def mcp_text() -> str:
    servers = list_servers()
    if not servers:
        return ""
    lines = ["# MCP-серверы"]
    for s in servers:
        lines.append(f"- {s.get('name', '?')}: {s.get('command', '?')}")
    return "\n".join(lines)
