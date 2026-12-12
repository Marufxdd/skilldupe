"""Find installed skills across agents, scopes and operating systems.

A skill is a folder containing SKILL.md. Locations checked (personal =
under your home directory, project = under the project directory):

    Claude Code   ~/.claude/skills, .claude/skills,
                  ~/.claude/plugins/**/skills (plugin scope)
    Codex         ~/.codex/skills, ~/.agents/skills,
                  .codex/skills, .agents/skills
    Cursor        ~/.cursor/skills, .cursor/skills
    Gemini CLI    ~/.muse/skills, .muse/skills

Plus any extra directories passed with --path. Read-only: we only ever
open SKILL.md files to read their frontmatter.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .parse import read_skill_fields


@dataclass
class Skill:
    name: str
    description: str
    agent: str
    scope: str  # personal | project | plugin | extra
    path: Path  # path to the SKILL.md file

    @property
    def normalized_name(self) -> str:
        return self.name.strip().lower().replace("_", "-").replace(" ", "-")


def _skills_in(root: Path, agent: str, scope: str, out: list[Skill], seen: set[Path]) -> None:
    """Collect <root>/*/SKILL.md skills."""
    try:
        children = sorted(root.iterdir())
    except OSError:
        return
    for child in children:
        skill_md = child / "SKILL.md"
        if child.is_dir() and skill_md.is_file():
            _add(skill_md, agent, scope, out, seen)


def _add(skill_md: Path, agent: str, scope: str, out: list[Skill], seen: set[Path]) -> None:
    try:
        resolved = skill_md.resolve()
    except OSError:
        resolved = skill_md
    if resolved in seen:
        return
    seen.add(resolved)
    fields = read_skill_fields(skill_md)
    name = (fields.get("name") or skill_md.parent.name).strip()
    description = (fields.get("description") or "").strip()
    out.append(Skill(name=name, description=description, agent=agent, scope=scope, path=skill_md))


def _plugin_skills(home: Path, out: list[Skill], seen: set[Path]) -> None:
    """Claude Code plugin skills: ~/.claude/plugins/**/skills/*/SKILL.md."""
    plugins = home / ".claude" / "plugins"
    if not plugins.is_dir():
        return
    try:
        for skill_md in sorted(plugins.rglob("SKILL.md")):
            # Only count skills that live in a skills/ directory, which is
            # where plugin bundles put them.
            if skill_md.parent.parent.name == "skills":
                _add(skill_md, "Claude Code", "plugin", out, seen)
    except OSError:
        return


def discover(
    home: Path,
    project: Path | None = None,
    extra_paths: list[Path] | None = None,
) -> list[Skill]:
    """Scan all known skill locations. Missing directories are skipped."""
    skills: list[Skill] = []
    seen: set[Path] = set()

    personal = [
        ("Claude Code", home / ".claude" / "skills"),
        ("Codex", home / ".codex" / "skills"),
        ("Codex", home / ".agents" / "skills"),
        ("Cursor", home / ".cursor" / "skills"),
        ("Gemini CLI", home / ".gemini" / "skills"),
    ]
    for agent, root in personal:
        _skills_in(root, agent, "personal", skills, seen)
    _plugin_skills(home, skills, seen)

    if project is not None:
        project_roots = [
            ("Claude Code", project / ".claude" / "skills"),
            ("Codex", project / ".codex" / "skills"),
            ("Codex", project / ".agents" / "skills"),
            ("Cursor", project / ".cursor" / "skills"),
            ("Gemini CLI", project / ".gemini" / "skills"),
        ]
        for agent, root in project_roots:
            _skills_in(root, agent, "project", skills, seen)

    for extra in extra_paths or []:
        if (extra / "SKILL.md").is_file():
            _add(extra / "SKILL.md", "extra", "extra", skills, seen)
        _skills_in(extra, "extra", "extra", skills, seen)
        _skills_in(extra / "skills", "extra", "extra", skills, seen)

    return skills
