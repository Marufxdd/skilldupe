"""Human and JSON reports."""

from __future__ import annotations

import json
from pathlib import Path

from .discover import Skill
from .shadow import ShadowGroup
from .similar import Conflict


def _shorten(display: str, limit: int = 68) -> str:
    """Middle-truncate long paths for terminal display (JSON keeps full paths).

    Keeps the head (~/.claude/plugins) and the tail (…/discord/skills/access/SKILL.md)
    so the parts that distinguish one skill from another stay visible.
    """
    if len(display) <= limit:
        return display
    parts = display.split("/")
    if len(parts) <= 6:
        return display
    for tail in (4, 3):
        short = "/".join(parts[:3] + ["…"] + parts[-tail:])
        if len(short) <= limit:
            return short
    return "/".join(parts[:2] + ["…"] + parts[-3:])


def _display_path(path: Path, home: Path, project: Path | None) -> str:
    try:
        return _shorten("~/" + str(path.relative_to(home)).replace(chr(92), "/"))
    except ValueError:
        pass
    if project is not None:
        try:
            return _shorten("./" + str(path.relative_to(project)).replace(chr(92), "/"))
        except ValueError:
            pass
    return _shorten(str(path).replace(chr(92), "/"))


def _where(skill: Skill, home: Path, project: Path | None) -> str:
    return f"{_display_path(skill.path, home, project)}  [{skill.agent}/{skill.scope}]"


def render_text(
    skills: list[Skill],
    shadowed: list[ShadowGroup],
    conflicts: list[Conflict],
    home: Path,
    project: Path | None,
) -> str:
    lines: list[str] = []
    headline = (
        f"{len(skills)} skills installed · "
        f"{len(conflicts)} conflict{'s' if len(conflicts) != 1 else ''} · "
        f"{len(shadowed)} shadowed"
    )
    lines.append(headline)

    if shadowed:
        lines.append("")
        lines.append("SHADOWED (same name — only one runs)")
        for group in shadowed:
            lines.append(f"  {group.name}  ({group.agent})")
            for skill in group.skills:
                if group.winner is not None and skill is group.winner:
                    label = "runs: "
                elif skill in group.never_runs:
                    label = "never:"
                else:
                    label = "also: "
                lines.append(f"    {label} {_where(skill, home, project)}")
            if group.note:
                lines.append(f"    note: {group.note}")

    if conflicts:
        lines.append("")
        lines.append("CONFLICTS (same job — descriptions overlap)")
        for conflict in conflicts:
            lines.append(f"  {conflict.score:.2f}  {conflict.a.name}  vs  {conflict.b.name}")
            lines.append(f"        {_where(conflict.a, home, project)}")
            lines.append(f"        {_where(conflict.b, home, project)}")

    if not shadowed and not conflicts:
        lines.append("")
        lines.append("No conflicts, no shadowing. Your skills are not fighting. ✓")
    else:
        lines.append("")
        lines.append(
            "Similarity is a heuristic based on name+description — "
            "review flagged pairs before deleting anything."
        )
    return "\n".join(lines)


def render_json(
    skills: list[Skill],
    shadowed: list[ShadowGroup],
    conflicts: list[Conflict],
    threshold: float,
) -> str:
    def skill_dict(s: Skill) -> dict:
        return {
            "name": s.name,
            "description": s.description,
            "agent": s.agent,
            "scope": s.scope,
            "path": str(s.path),
        }

    payload = {
        "summary": {
            "skills": len(skills),
            "conflicts": len(conflicts),
            "shadowed": len(shadowed),
            "threshold": threshold,
        },
        "skills": [skill_dict(s) for s in skills],
        "shadowed": [
            {
                "agent": g.agent,
                "name": g.name,
                "winner": str(g.winner.path) if g.winner else None,
                "never_runs": [str(s.path) for s in g.never_runs],
                "note": g.note,
                "skills": [skill_dict(s) for s in g.skills],
            }
            for g in shadowed
        ],
        "conflicts": [
            {"score": round(c.score, 4), "a": skill_dict(c.a), "b": skill_dict(c.b)}
            for c in conflicts
        ],
    }
    return json.dumps(payload, indent=2)
