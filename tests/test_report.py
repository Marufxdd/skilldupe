from skilldupe.report import _shorten


def test_short_path_unchanged():
    assert _shorten("~/.claude/skills/deploy/SKILL.md") == "~/.claude/skills/deploy/SKILL.md"


def test_long_marketplace_path_truncated_keeps_distinguishing_tail():
    long = (
        "~/.claude/plugins/marketplaces/claude-plugins-official/"
        "external_plugins/discord/skills/access/SKILL.md"
    )
    short = _shorten(long)
    assert len(short) <= 68
    assert short.startswith("~/.claude/plugins/…/")
    assert short.endswith("discord/skills/access/SKILL.md")


def test_long_synced_hash_path_truncated():
    long = (
        "~/.claude/plugins/synced/ff47523c-512c-4d4a-be2f-b15c742914c8_"
        "85899656-3d27-4ca6-b696-2a4728964435/finance/skills/journal-entry/SKILL.md"
    )
    short = _shorten(long)
    assert len(short) <= 68
    assert "ff47523c" not in short
    assert short.endswith("finance/skills/journal-entry/SKILL.md")
