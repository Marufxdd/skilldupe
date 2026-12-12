"""skilldupe CLI.

Usage:
  skilldupe                 scan your skills, report conflicts + shadowing
  skilldupe --json          machine-readable report
  skilldupe --strict        exit non-zero if anything is flagged (CI gate)
  skilldupe --threshold 0.6 stricter same-job matching
  skilldupe --path DIR      also scan an extra directory (repeatable)
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from . import __version__
from .discover import discover
from .report import render_json, render_text
from .shadow import find_shadowed
from .similar import DEFAULT_THRESHOLD, find_conflicts


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="skilldupe",
        description=(
            "Find agent skills that shadow each other by name or do the "
            "same job, and see which one actually runs."
        ),
    )
    p.add_argument("--json", action="store_true", help="machine-readable JSON output")
    p.add_argument(
        "--strict",
        action="store_true",
        help="exit non-zero when conflicts or shadowing are found (CI gate)",
    )
    p.add_argument(
        "--threshold",
        type=float,
        default=DEFAULT_THRESHOLD,
        metavar="0..1",
        help=f"same-job similarity threshold (default {DEFAULT_THRESHOLD})",
    )
    p.add_argument("--home", help="home directory to scan (default: yours)")
    p.add_argument(
        "--project",
        help="project directory to scan for project skills (default: current directory)",
    )
    p.add_argument(
        "--path",
        action="append",
        default=[],
        metavar="DIR",
        help="extra directory to scan for skills (repeatable)",
    )
    p.add_argument("--version", action="version", version=f"skilldupe {__version__}")
    return p


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if not 0.0 < args.threshold <= 1.0:
        print("skilldupe: --threshold must be between 0 and 1", file=sys.stderr)
        return 2

    home = Path(args.home or os.environ.get("SKILLDUPE_HOME") or Path.home())
    project = Path(args.project) if args.project else Path.cwd()
    extra = [Path(p) for p in args.path]

    skills = discover(home, project, extra)
    if not skills:
        if args.json:
            print(render_json([], [], [], args.threshold))
        else:
            print("No skills found.")
            print(
                "Looked in ~/.claude/skills, ~/.agents/skills "
                "(Codex/Cursor/Gemini), "
                "~/.cursor/skills, ~/.muse/skills and the matching project folders."
            )
            print("Use --path DIR to scan somewhere else.")
        return 0

    shadowed = find_shadowed(skills)
    shadow_pairs: set[frozenset[int]] = set()
    for group in shadowed:
        for i, a in enumerate(group.skills):
            for b in group.skills[i + 1 :]:
                shadow_pairs.add(frozenset((id(a), id(b))))
    conflicts = find_conflicts(skills, threshold=args.threshold, exclude_pairs=shadow_pairs)

    if args.json:
        print(render_json(skills, shadowed, conflicts, args.threshold))
    else:
        print(render_text(skills, shadowed, conflicts, home, project))

    if args.strict and (shadowed or conflicts):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
