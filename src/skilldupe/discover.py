"""Find installed skills across agents, scopes and operating systems.

A skill is a folder containing SKILL.md. Locations checked (personal =
under your home directory, project = under the project directory):

    Claude Code   ~/.claude/skills, .claude/skills,
                  ~/.claude/plugins/**/skills (plugin scope)
    Codex         ~/.agents/skills, .agents/skills
                  (note: ~/.codex/skills is NOT a Codex skill root)
    Cursor        ~/.cursor/skills, .cursor/skills (searched recursively),
                  plus the shared ~/.agents/skills / .agents/skills
    Gemini CLI    ~/.muse/skills, .muse/skills,
                  plus the shared ~/.agents/skills / .agents/skills alias

The shared ``.agents/skills`` root is read by Codex, Cursor and Gemini
CLI at once, so one physical folder there is attributed to all three
agents instead of being counted once per agent. Skills are
de-duplicated by resolved path (symlinks included); when the same
folder is reachable through several roots, the agent attributions are
merged.

Plus any extra directories passed with --path. Read-only: we only ever
open SKILL.md files to read their frontmatter.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .parse import read_skill_fields

# Agents that read the shared .agents/skills root.
SHARED_AGENTS = ("Codex", "Cursor", "Gemini CLI")


@dataclass
class Skill:
    name: str
    description: str
    agents: tuple[str, ...]  # every agent that loads this folder
    scope: str  # personal | project | plugin | extra
    path: Path  # path to the SKILL.md file

    @property
    def agent(self) -> str:
        """Display label, e.g. 'Codex/Cursor/Gemini CLI' for shared roots."""
        return "/".join(self.agents)

    @property
    def normalized_name(self) -> str:
        return self.name.strip().lower().replace("_", "-").replace(" ", "-")


def _add(
    skill_md: Path,
    agents: tuple[str, ...],
    scope: str,
    out: list[Skill],
    seen: dict[Path, Skill],
) -> None:
    try:
        resolved = skill_md.resolve()
    except OSError:
        resolved = skill_md
    existing = seen.get(resolved)
    if existing is not None:
        # Same physical folder via another root: merge attributions
        # instead of counting the skill twice (or against itself).
        merged = tuple(dict.fromkeys(existing.agents + agents))
        if merged != existing.agents:
            existing.agents = merged
        return
    fields = read_skill_fields(skill_md)
    name = (fields.get("name") or skill_md.parent.name).strip()
    description = (fields.get("description") or "").strip()
    skill = Skill(name=name, description=description, agents=agents, scope=scope, path=skill_md)
    seen[resolved] = skill
    out.append(skill)


def _skills_in(
    root: Path,
    agents: tuple[str, ...],
    scope: str,
    out: list[Skill],
    seen: dict[Path, Skill],
    recursive: bool = False,
) -> None:
    """Collect <root>/*/SKILL.md skills (any depth if recursive)."""
    if recursive:
        # Cursor walks its skills root recursively, so category
        # subfolders like skills/shipping/deploy/SKILL.md are valid.
        try:
            found = sorted(root.rglob("SKILL.md"))
        except OSError:
            return
        for skill_md in found:
            if skill_md.parent != root:
                _add(skill_md, agents, scope, out, seen)
        return
    try:
        children = sorted(root.iterdir())
    except OSError:
        return
    for child in children:
        skill_md = child / "SKILL.md"
        if child.is_dir() and skill_md.is_file():
            _add(skill_md, agents, scope, out, seen)


def _plugin_skills(home: Path, out: list[Skill], seen: dict[Path, Skill]) -> None:
    """Claude Code plugin skills: ~/.claude/plugins/**/skills/*/SKILL.md."""
    plugins = home / ".claude" / "plugins"
    if not plugins.is_dir():
        return
    try:
        for skill_md in sorted(plugins.rglob("SKILL.md")):
            # Only count skills that live in a skills/ directory, which is
            # where plugin bundles put them.
            if skill_md.parent.parent.name == "skills":
                _add(skill_md, ("Claude Code",), "plugin", out, seen)
    except OSError:
        return


def discover(
    home: Path,
    project: Path | None = None,
    extra_paths: list[Path] | None = None,
) -> list[Skill]:
    """Scan all known skill locations. Missing directories are skipped."""
    skills: list[Skill] = []
    seen: dict[Path, Skill] = {}

    # (agents, root, recursive) — shared .agents/skills first so its
    # multi-agent attribution is the one recorded for those folders.
    personal = [
        (("Claude Code",), home / ".claude" / "skills", False),
        (SHARED_AGENTS, home / ".agents" / "skills", False),
        (("Cursor",), home / ".cursor" / "skills", True),
        (("Gemini CLI",), home / ".gemini" / "skills", False),
    ]
    for agents, root, recursive in personal:
        _skills_in(root, agents, "personal", skills, seen, recursive)
    _plugin_skills(home, skills, seen)

    if project is not None:
        project_roots = [
            (("Claude Code",), project / ".claude" / "skills", False),
            (SHARED_AGENTS, project / ".agents" / "skills", False),
            (("Cursor",), project / ".cursor" / "skills", True),
            (("Gemini CLI",), project / ".gemini" / "skills", False),
        ]
        for agents, root, recursive in project_roots:
            _skills_in(root, agents, "project", skills, seen, recursive)

    for extra in extra_paths or []:
        if (extra / "SKILL.md").is_file():
            _add(extra / "SKILL.md", ("extra",), "extra", skills, seen)
        _skills_in(extra, ("extra",), "extra", skills, seen)
        _skills_in(extra / "skills", ("extra",), "extra", skills, seen)

    return skills
