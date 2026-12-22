"""Plain-text helpers for consumers that are not a terminal (LLMs via MCP, scripts)."""

import html
import re
from typing import Any

_HTML_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"[ \t]+")


def strip_html(text: str | None) -> str:
    if not text:
        return ""
    return _WS_RE.sub(" ", html.unescape(_HTML_TAG_RE.sub("", str(text)))).strip()


def editor_to_text(content: Any) -> str:
    """Converts EditorJS content (newsletters, posts) to compact markdown-ish text."""
    blocks = getattr(content, "blocks", None) or []
    lines: list[str] = []
    for block in blocks:
        btype = (block.type or "").lower()
        data = block.data or {}
        if btype == "paragraph":
            text = strip_html(data.get("text"))
            if text:
                lines.append(text)
        elif btype == "header":
            level = int(data.get("level", 2) or 2)
            lines.append(f"{'#' * min(max(level, 1), 6)} {strip_html(data.get('text'))}")
        elif btype == "list":
            ordered = data.get("style") == "ordered"
            for idx, item in enumerate(data.get("items", []), 1):
                if isinstance(item, dict):  # nested-list plugin format
                    item = item.get("content", "")
                lines.append(f"{idx}. {strip_html(item)}" if ordered else f"- {strip_html(item)}")
        elif btype == "quote":
            text = strip_html(data.get("text"))
            caption = strip_html(data.get("caption"))
            lines.append(f"> {text}" + (f" — {caption}" if caption else ""))
        elif btype == "table":
            for row in data.get("content", []) or []:
                lines.append(" | ".join(strip_html(c) for c in row))
        elif btype == "image":
            caption = strip_html(data.get("caption"))
            if caption:
                lines.append(f"[image: {caption}]")
    return "\n".join(lines)
