# Contributing to skilldupe

Thanks for helping! The most useful contributions are usually:

1. **A new agent/host** — add its skill locations to the `personal` /
   `project_roots` lists in `src/skilldupe/discover.py`, plus a discovery
   test in `tests/test_discover.py`. Please link to the agent's docs for
   the paths in your PR description.
2. **Documented precedence rules** — if an agent documents which scope
   wins a same-name collision, add it to `src/skilldupe/shadow.py` with a
   source link in a comment and a test. We only name a winner when the
   behavior is documented; never guess.
3. **Similarity tuning** — real-world examples of false positives or
   missed conflicts (with the two descriptions) are gold. Open an issue
   with the pair and the score skilldupe gave it.

## Hard rules

- **Standard library only** at runtime. Zero dependencies, always.
- **No network, no telemetry, no API keys.** Nothing leaves the machine.
- **Read-only.** skilldupe reads `SKILL.md` frontmatter only. It must
  never execute skill scripts or modify/delete skills.
- **Honest reporting.** If precedence or behavior is undocumented, say so
  in the output instead of inventing an answer.

## Development

```bash
git clone https://github.com/Marufxdd/skilldupe.git
cd skilldupe
python -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/python -m pytest -q
```

(On Windows, use `.venv\Scripts\pip` and `.venv\Scripts\python`.)

All tests must pass on Linux, Windows and macOS (CI checks all three).
Keep PRs small and focused; one agent or one fix per PR.
