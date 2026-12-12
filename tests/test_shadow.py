from pathlib import Path

from skilldupe.discover import Skill
from skilldupe.shadow import find_shadowed


def skill(name: str, agent: str, scope: str) -> Skill:
    return Skill(
        name=name,
        description="d",
        agent=agent,
        scope=scope,
        path=Path(f"/{agent}/{scope}/{name}/SKILL.md"),
    )


def test_claude_personal_shadows_project():
    personal = skill("deploy", "Claude Code", "personal")
    project = skill("deploy", "Claude Code", "project")
    (group,) = find_shadowed([personal, project])
    assert group.winner is personal
    assert group.never_runs == [project]


def test_name_normalization():
    a = skill("Deploy_App", "Claude Code", "personal")
    b = skill("deploy-app", "Claude Code", "project")
    (group,) = find_shadowed([a, b])
    assert group.name == "deploy-app"
    assert group.winner is a


def test_same_name_different_agents_not_shadowed():
    a = skill("deploy", "Claude Code", "personal")
    b = skill("deploy", "Codex", "personal")
    assert find_shadowed([a, b]) == []


def test_undocumented_precedence_names_no_winner():
    a = skill("deploy", "Codex", "personal")
    b = skill("deploy", "Codex", "project")
    (group,) = find_shadowed([a, b])
    assert group.winner is None
    assert group.never_runs == []
    assert "undocumented" in group.note


def test_plugin_not_declared_dead():
    personal = skill("deploy", "Claude Code", "personal")
    project = skill("deploy", "Claude Code", "project")
    plugin = skill("deploy", "Claude Code", "plugin")
    (group,) = find_shadowed([personal, project, plugin])
    assert group.winner is personal
    assert plugin not in group.never_runs


def test_no_duplicates_no_groups():
    skills = [skill("a", "Claude Code", "personal"), skill("b", "Claude Code", "personal")]
    assert find_shadowed(skills) == []
