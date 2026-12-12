from pathlib import Path

from conftest import make_skill
from skilldupe.discover import discover


def test_discovers_personal_and_project(home: Path, project: Path):
    make_skill(home / ".claude" / "skills", "deploy", "deploy", "Deploy things")
    make_skill(project / ".claude" / "skills", "review", "review", "Review code")
    make_skill(home / ".codex" / "skills", "test", "test", "Run tests")
    make_skill(home / ".agents" / "skills", "lint", "lint", "Lint code")
    make_skill(home / ".cursor" / "skills", "docs", "docs", "Write docs")
    make_skill(home / ".gemini" / "skills", "plan", "plan", "Plan work")

    skills = discover(home, project)
    by_name = {s.name: s for s in skills}
    # ~/.codex/skills is not a Codex skill root, so "test" is ignored
    assert set(by_name) == {"deploy", "review", "lint", "docs", "plan"}
    assert by_name["deploy"].scope == "personal"
    assert by_name["review"].scope == "project"
    assert by_name["lint"].agents == ("Codex", "Cursor", "Gemini CLI")
    assert by_name["docs"].agent == "Cursor"
    assert by_name["plan"].agent == "Gemini CLI"


def test_name_falls_back_to_folder(home: Path):
    make_skill(home / ".claude" / "skills", "folder-name", None, "No name field")
    (skill,) = discover(home, None)
    assert skill.name == "folder-name"
    assert skill.description == "No name field"


def test_plugin_skills(home: Path):
    make_skill(
        home / ".claude" / "plugins" / "myplugin" / "skills",
        "deploy",
        "deploy",
        "Plugin deploy",
    )
    (skill,) = discover(home, None)
    assert skill.scope == "plugin"
    assert skill.agent == "Claude Code"


def test_extra_path(home: Path, tmp_path: Path):
    extra = tmp_path / "elsewhere"
    make_skill(extra, "custom", "custom", "Custom skill")
    make_skill(extra / "skills", "nested", "nested", "Nested skill")
    skills = discover(home, None, [extra])
    assert {s.name for s in skills} == {"custom", "nested"}
    assert all(s.scope == "extra" for s in skills)


def test_empty_home(home: Path):
    assert discover(home, None) == []


def test_no_double_count_when_project_is_home(home: Path):
    make_skill(home / ".claude" / "skills", "deploy", "deploy", "Deploy")
    skills = discover(home, home)
    assert len(skills) == 1


def test_cursor_recursive_category_folders(home: Path):
    make_skill(home / ".cursor" / "skills" / "shipping", "deploy-staging",
               "deploy-staging", "Deploy staging")
    (skill,) = discover(home, None)
    assert skill.name == "deploy-staging"
    assert skill.agents == ("Cursor",)
