"""Same-name shadowing: two skills, one name, only one can run.

Precedence honesty, per agent (checked against vendor docs 2026-12-12):

- Claude Code: personal (~/.claude/skills) shadows project
  (.claude/skills); plugin skills are namespaced and may still run.
- Gemini CLI: workspace (project) shadows user (personal); within one
  scope the shared .agents/skills root wins over .muse/skills.
- Codex: duplicates are NOT merged and neither wins — both can appear
  in skill selectors, so the pick is ambiguous. Reported as a
  duplicate, never as one skill shadowing the other.
- Cursor: same-name precedence is not documented; we say so instead
  of inventing a winner.

A folder in the shared .agents/skills root is loaded by Codex, Cursor
and Gemini CLI, so it takes part in each agent's grouping — but a
folder is never reported as colliding with itself.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .discover import Skill


@dataclass
class ShadowGroup:
    agent: str
    name: str  # normalized name shared by the group
    skills: list[Skill]
    winner: Skill | None = None
    note: str = ""
    never_runs: list[Skill] = field(default_factory=list)


def _gemini_rank(skill: Skill) -> tuple[int, int]:
    """Higher wins: project > personal, then .agents > .gemini."""
    scope_rank = {"project": 2, "personal": 1}.get(skill.scope, 0)
    root_rank = 1 if ".agents" in skill.path.parts else 0
    return (scope_rank, root_rank)


def find_shadowed(skills: list[Skill]) -> list[ShadowGroup]:
    groups: dict[tuple[str, str], list[Skill]] = {}
    for skill in skills:
        for agent in skill.agents:
            members = groups.setdefault((agent, skill.normalized_name), [])
            if skill not in members:
                members.append(skill)

    result: list[ShadowGroup] = []
    for (agent, name), members in sorted(groups.items()):
        if len(members) < 2:
            continue
        group = ShadowGroup(agent=agent, name=name, skills=members)
        if agent == "Claude Code":
            personal = [s for s in members if s.scope == "personal"]
            project = [s for s in members if s.scope == "project"]
            plugin = [s for s in members if s.scope == "plugin"]
            if len(personal) == 1 and project:
                group.winner = personal[0]
                group.never_runs = project
                group.note = "personal shadows project in Claude Code"
                if plugin:
                    group.note += "; plugin skills are namespaced and may still run"
            elif plugin and not personal and not project:
                group.note = "plugin skills are namespaced by plugin; check which plugin you invoke"
            else:
                group.note = "precedence for this combination is not documented"
        elif agent == "Gemini CLI":
            ranked = sorted(members, key=_gemini_rank, reverse=True)
            if _gemini_rank(ranked[0]) > _gemini_rank(ranked[1]):
                group.winner = ranked[0]
                group.never_runs = ranked[1:]
                group.note = (
                    "workspace shadows user in Gemini CLI"
                    if ranked[0].scope == "project"
                    else ".agents/skills wins over .muse/skills in Gemini CLI"
                )
            else:
                group.note = "precedence for this combination is not documented"
        elif agent == "Codex":
            group.note = (
                "duplicate in Codex — both are listed and neither wins; "
                "which one runs is ambiguous"
            )
        elif agent == "Cursor":
            group.note = "Cursor precedence is undocumented — keep one copy"
        else:
            group.note = f"{agent} precedence is undocumented — one of these wins"
        result.append(group)
    return result
