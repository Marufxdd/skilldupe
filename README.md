# skilldupe

**Your agent skills are fighting. skilldupe shows you which ones — and which one actually runs.**

An Oct 2026 study of ~21,000 repos found nearly **1 in 4 installed skills conflicts with another skill that does the same job**, and a similar skill silently takes **1 in 5 runs** away from the one you intended. Add same-name shadowing (in Claude Code, a personal skill silently shadows your project's skill of the same name) and "why didn't my skill run?" becomes very hard to answer by eye.

skilldupe answers it in one command, statically — no model calls, no API keys, nothing leaves your machine.

![skilldupe demo](docs/demo.svg)

## Quick start

Not on PyPI yet — install from GitHub:

```bash
pipx install git+https://github.com/Marufxdd/skilldupe.git
skilldupe
```

Run it inside a project directory and it also scans that project's skills. Useful flags:

```bash
skilldupe --json           # machine-readable report
skilldupe --strict         # exit non-zero if anything is flagged (CI gate)
skilldupe --threshold 0.6  # stricter same-job matching (default 0.45)
skilldupe --path ~/my-skills   # scan an extra directory (repeatable)
```

## How it works

1. **Discover** — finds `SKILL.md` files in the known locations for each agent and scope (table below), plus any `--path` directories.
2. **Shadow check** — groups skills by name within each agent. Where precedence is documented (Claude Code: personal shadows project), it names the winner and marks the loser as never running. Where precedence is undocumented, it says so instead of guessing.
3. **Same-job check** — TF-IDF cosine similarity over each skill's name + description (the same text your agent sees when choosing). Pairs above the threshold are flagged with a score.

It only reads `SKILL.md` frontmatter (`name`, `description`). It never executes skill scripts, never modifies or deletes anything, and makes no network calls. Python 3.10+ standard library only, zero dependencies.

## Supported agents and scopes

| Agent       | Personal (home)                          | Project              |
|-------------|------------------------------------------|----------------------|
| Claude Code | `~/.claude/skills`, `~/.claude/plugins/**/skills` (plugin) | `.claude/skills` |
| Codex       | `~/.codex/skills`, `~/.agents/skills`    | `.codex/skills`, `.agents/skills` |
| Cursor      | `~/.cursor/skills`                       | `.cursor/skills`     |
| Gemini CLI  | `~/.muse/skills`                       | `.muse/skills`     |

Windows, macOS and Linux paths are all handled. Anything else can be scanned with `--path`.

## Honest limitations

- **Similarity is a heuristic.** It compares how skills *describe* themselves. Two skills can describe similar jobs and still differ where it matters, and a vaguely-worded description can hide a real conflict. Treat flags as "review these", not "delete these". Tune with `--threshold`.
- **Precedence is only documented for Claude Code** (personal > project; plugin skills are namespaced). For Codex, Cursor and Gemini CLI, skilldupe reports the collision but does not invent a winner.
- **Frontmatter only.** If a skill's real behavior lives in its body text or scripts and its description is generic, skilldupe can't see the conflict.
- It reports; it does not merge, rename or delete skills. Fixing is your call.

## Roadmap

- More agents/hosts via community PRs (adding one is a few lines in `discover.py`)
- Optional body-text similarity for skills with weak descriptions
- `--explain` mode showing which shared terms drove a conflict score

## License

MIT
