"""Plugins for NanoCode: load extra Python modules from a plugins directory."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

from .config import config_dir


PLUGINS_DIR = config_dir() / "plugins"
PLUGINS_INDEX = config_dir() / "plugins.json"


def list_plugins() -> list[dict]:
    if not PLUGINS_INDEX.exists():
        return []
    try:
        data = json.loads(PLUGINS_INDEX.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return [p for p in data if isinstance(p, dict)]
    except (OSError, ValueError):
        pass
    return []


def register_plugin(name: str, path: str) -> None:
    plugins = list_plugins()
    plugins = [p for p in plugins if p.get("name") != name]
    plugins.append({"name": name, "path": path})
    PLUGINS_INDEX.parent.mkdir(parents=True, exist_ok=True)
    PLUGINS_INDEX.write_text(json.dumps(plugins, ensure_ascii=False, indent=2), encoding="utf-8")


def load_plugin(name: str) -> object | None:
    for p in list_plugins():
        if p.get("name") != name:
            continue
        path = Path(p.get("path", ""))
        if not path.is_file():
            return None
        spec = importlib.util.spec_from_file_location(name, path)
        if spec is None or spec.loader is None:
            return None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module


def plugins_text() -> str:
    plugins = list_plugins()
    if not plugins:
        return ""
    return "# Плагины\n" + "\n".join(f"- {p.get('name')}: {p.get('path')}" for p in plugins)
