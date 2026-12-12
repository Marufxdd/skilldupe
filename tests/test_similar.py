from pathlib import Path

from skilldupe.discover import Skill
from skilldupe.similar import find_conflicts


def skill(name: str, description: str) -> Skill:
    return Skill(
        name=name,
        description=description,
        agents=("Claude Code",),
        scope="personal",
        path=Path(f"/skills/{name}/SKILL.md"),
    )


DEPLOY_A = skill(
    "deploy-app",
    "Deploy the application to production servers, run database migrations "
    "and verify the release health checks pass",
)
DEPLOY_B = skill(
    "ship-it",
    "Ship the application to production: deploy to servers, run migrations "
    "and check release health after deploying",
)
UNRELATED = [
    skill("pdf-extract", "Extract text and tables from PDF documents into markdown"),
    skill("sql-tune", "Analyze slow SQL queries and suggest indexes for Postgres"),
    skill("changelog", "Generate a changelog from git commit history between releases"),
    skill("image-resize", "Resize and compress images for web delivery"),
]


def test_near_duplicates_flagged():
    conflicts = find_conflicts([DEPLOY_A, DEPLOY_B, *UNRELATED])
    pairs = {frozenset((c.a.name, c.b.name)) for c in conflicts}
    assert frozenset(("deploy-app", "ship-it")) in pairs


def test_unrelated_not_flagged():
    assert find_conflicts(UNRELATED) == []


def test_threshold_respected():
    skills = [DEPLOY_A, DEPLOY_B, *UNRELATED]
    assert find_conflicts(skills, threshold=0.99) == []
    assert find_conflicts(skills, threshold=0.10) != []


def test_excluded_pairs_skipped():
    skills = [DEPLOY_A, DEPLOY_B, *UNRELATED]
    excluded = {frozenset((id(DEPLOY_A), id(DEPLOY_B)))}
    conflicts = find_conflicts(skills, exclude_pairs=excluded)
    pairs = {frozenset((c.a.name, c.b.name)) for c in conflicts}
    assert frozenset(("deploy-app", "ship-it")) not in pairs


def test_scores_sorted_descending():
    dupe = skill("deploy-copy", DEPLOY_A.description)
    conflicts = find_conflicts([DEPLOY_A, DEPLOY_B, dupe, *UNRELATED])
    scores = [c.score for c in conflicts]
    assert scores == sorted(scores, reverse=True)
    assert scores[0] > 0.7  # identical description, similar name
