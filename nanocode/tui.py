"""NanoCode TUI (minimal stub for install). Full version in repo."""
from .repl import run_repl


def run_tui(cfg=None, workspace=None):
    return run_repl(cfg, workspace)
