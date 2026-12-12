"""Same-name shadowing: two skills, one name, only one can run.

Precedence honesty: Claude Code documents that a personal skill
(~/.claude/skills) shadows a project skill (.claude/skills) of the same
name, so for that pairing we name the winner and mark the project skill
as never running. Plugin skills are namespaced by plugin in Claude
Code, so they are listed but not declared dead. For every other agent
the precedence rules are not documented well enough to guess — we say
so instead of inventing a winner.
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


def find_shadowed(skills: list[Skill]) -> list[ShadowGroup]:
    groups: dict[tuple[str, str], list[Skill]] = {}
    for skill in skills:
        groups.setdefault((skill.agent, skill.normalized_name), []).append(skill)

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
        else:
            group.note = f"{agent} precedence is undocumented — one of these wins"
        result.append(group)
    return result
