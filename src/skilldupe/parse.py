"""Tolerant SKILL.md frontmatter parser (stdlib only).

We only need scalar fields (name, description), so instead of a full YAML
parser this handles the shapes real SKILL.md files use:

    ---
    name: deploy
    description: Deploy the app to production
    ---

    ---
    name: "quoted-name"
    description: >
      A folded, multi-line
      description.
    ---

Unknown keys, nested maps, lists and malformed lines are ignored rather
than raising — a broken skill file should never crash the audit.
"""

from __future__ import annotations

import re
from pathlib import Path

_KEY_RE = re.compile(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$")
_BLOCK_SCALARS = {"|", ">", "|-", ">-", "|+", ">+"}


def _unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        inner = value[1:-1]
        if value[0] == '"':
            inner = inner.replace('\\"', '"').replace("\\\\", "\\")
        else:
            inner = inner.replace("''", "'")
        return inner.strip()
    return value


def parse_frontmatter(text: str) -> dict[str, str]:
    """Extract top-level scalar fields from YAML frontmatter, if present."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}

    fields: dict[str, str] = {}
    i = 1
    while i < len(lines):
        line = lines[i]
        if line.strip() in ("---", "..."):
            break
        match = _KEY_RE.match(line)
        if not match:
            i += 1
            continue
        key, value = match.group(1), match.group(2).strip()

        if value in _BLOCK_SCALARS:
            # Block scalar: collect following indented lines.
            folded = value.startswith(">")
            parts: list[str] = []
            i += 1
            while i < len(lines) and (lines[i].startswith((" ", "\t")) or not lines[i].strip()):
                if lines[i].strip() in ("---", "..."):
                    break
                parts.append(lines[i].strip())
                i += 1
            fields[key] = (" " if folded else "\n").join(p for p in parts if p).strip()
            continue

        # Plain scalar, possibly wrapped onto indented continuation lines.
        parts = [value] if value else []
        i += 1
        while i < len(lines) and lines[i].startswith((" ", "\t")) and lines[i].strip():
            if _KEY_RE.match(lines[i].strip()) and not parts:
                break
            parts.append(lines[i].strip())
            i += 1
        joined = " ".join(parts).strip()
        if joined:
            fields[key] = _unquote(joined)
    return fields


def read_skill_fields(path: Path) -> dict[str, str]:
    """Read frontmatter fields from a SKILL.md file; {} on any problem."""
    try:
        # Frontmatter lives at the top; cap the read so a huge file is cheap.
        with path.open("r", encoding="utf-8", errors="replace") as fh:
            text = fh.read(65536)
    except OSError:
        return {}
    try:
        return parse_frontmatter(text)
    except Exception:  # never let one bad file break the audit
        return {}
