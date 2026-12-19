"""ANSI terminal colors for local H3 runner (respects NO_COLOR / non-TTY)."""

from __future__ import annotations

import os
import sys


def color_enabled(stream=None) -> bool:
    # FORCE_COLOR wins (incl. over NO_COLOR); truthy unless "0"/"false".
    fc = (os.environ.get("FORCE_COLOR") or "").strip().lower()
    if fc and fc not in {"0", "false", "no", "off"}:
        return True
    if os.environ.get("NO_COLOR"):
        return False
    stream = stream or sys.stdout
    return hasattr(stream, "isatty") and stream.isatty()


_RESET = "\033[0m"
_BOLD = "\033[1m"
_DIM = "\033[2m"
_CYAN = "\033[36m"
_GREEN = "\033[32m"
_YELLOW = "\033[33m"
_RED = "\033[31m"
_MAGENTA = "\033[35m"
_BLUE = "\033[34m"


def paint(text: str, *codes: str, stream=None) -> str:
    if not codes or not color_enabled(stream):
        return text
    return f"{''.join(codes)}{text}{_RESET}"


def bold(text: str) -> str:
    return paint(text, _BOLD)


def dim(text: str) -> str:
    return paint(text, _DIM)


def cyan(text: str) -> str:
    return paint(text, _CYAN)


def green(text: str) -> str:
    return paint(text, _GREEN)


def yellow(text: str) -> str:
    return paint(text, _YELLOW)


def red(text: str) -> str:
    return paint(text, _RED)


def magenta(text: str) -> str:
    return paint(text, _MAGENTA)


def blue(text: str) -> str:
    return paint(text, _BLUE)


def tag(name: str, kind: str = "info") -> str:
    """Colored bracket tag, e.g. [alloc]."""
    styles = {
        "info": (_CYAN, _BOLD),
        "ok": (_GREEN, _BOLD),
        "warn": (_YELLOW, _BOLD),
        "error": (_RED, _BOLD),
        "cmd": (_DIM,),
        "phase": (_MAGENTA, _BOLD),
        "gpu": (_BLUE, _BOLD),
        "alloc": (_CYAN, _BOLD),
        "colab": (_BLUE, _BOLD),
        "resume": (_YELLOW,),
    }
    codes = styles.get(kind, (_CYAN,))
    return paint(f"[{name}]", *codes)
