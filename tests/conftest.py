from pathlib import Path

import pytest


def make_skill(root: Path, folder: str, name: str | None, description: str | None) -> Path:
    """Create <root>/<folder>/SKILL.md with the given frontmatter."""
    skill_dir = root / folder
    skill_dir.mkdir(parents=True, exist_ok=True)
    lines = ["---"]
    if name is not None:
        lines.append(f"name: {name}")
    if description is not None:
        lines.append(f"description: {description}")
    lines += ["---", "", f"# {folder}", "", "Instructions go here."]
    path = skill_dir / "SKILL.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


@pytest.fixture()
def home(tmp_path: Path) -> Path:
    h = tmp_path / "home"
    h.mkdir()
    return h


@pytest.fixture()
def project(tmp_path: Path) -> Path:
    p = tmp_path / "project"
    p.mkdir()
    return p
