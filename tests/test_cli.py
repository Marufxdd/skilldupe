import json
from pathlib import Path

from conftest import make_skill
from skilldupe.cli import main


def _tree(home: Path, project: Path) -> None:
    make_skill(
        home / ".claude" / "skills",
        "deploy",
        "deploy",
        "Deploy the application to production servers and run migrations",
    )
    make_skill(
        project / ".claude" / "skills",
        "deploy",
        "deploy",
        "Project deploy override that never runs",
    )
    make_skill(
        home / ".agents" / "skills",
        "ship-it",
        "ship-it",
        "Ship the application to production: deploy to servers and run migrations",
    )
    make_skill(
        home / ".claude" / "skills",
        "pdf-extract",
        "pdf-extract",
        "Extract text and tables from PDF documents",
    )


def test_scan_reports_shadow_and_conflict(home: Path, project: Path, capsys):
    _tree(home, project)
    rc = main(["--home", str(home), "--project", str(project)])
    out = capsys.readouterr().out
    assert rc == 0
    assert "4 skills installed" in out
    assert "SHADOWED" in out
    assert "never:" in out
    assert "CONFLICTS" in out
    assert "ship-it" in out


def test_json_shape(home: Path, project: Path, capsys):
    _tree(home, project)
    rc = main(["--home", str(home), "--project", str(project), "--json"])
    payload = json.loads(capsys.readouterr().out)
    assert rc == 0
    assert payload["summary"]["skills"] == 4
    assert payload["summary"]["shadowed"] == 1
    assert payload["summary"]["conflicts"] >= 1
    assert payload["shadowed"][0]["winner"] is not None
    assert len(payload["shadowed"][0]["never_runs"]) == 1
    assert 0 < payload["conflicts"][0]["score"] <= 1


def test_strict_exit_code(home: Path, project: Path, capsys):
    _tree(home, project)
    rc = main(["--home", str(home), "--project", str(project), "--strict"])
    capsys.readouterr()
    assert rc == 1


def test_strict_clean_tree_exits_zero(home: Path, project: Path, capsys):
    make_skill(home / ".claude" / "skills", "pdf", "pdf", "Extract text from PDFs")
    make_skill(home / ".claude" / "skills", "sql", "sql", "Tune Postgres queries")
    rc = main(["--home", str(home), "--project", str(project), "--strict"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "not fighting" in out


def test_empty_state(home: Path, project: Path, capsys):
    rc = main(["--home", str(home), "--project", str(project)])
    out = capsys.readouterr().out
    assert rc == 0
    assert "No skills found" in out


def test_extra_path_flag(home: Path, project: Path, tmp_path: Path, capsys):
    extra = tmp_path / "elsewhere"
    make_skill(extra, "custom", "custom", "A custom skill")
    rc = main(["--home", str(home), "--project", str(project), "--path", str(extra)])
    out = capsys.readouterr().out
    assert rc == 0
    assert "1 skills installed" in out


def test_bad_threshold(home: Path, capsys):
    rc = main(["--home", str(home), "--threshold", "1.5"])
    capsys.readouterr()
    assert rc == 2
