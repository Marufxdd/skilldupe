"""Same-job conflict detection via TF-IDF cosine similarity.

Each skill becomes a document of tokens from its name (weighted double,
names are strong job signals) plus its description. Pairs whose cosine
similarity clears the threshold are flagged as doing the same job.

This is a heuristic, not ground truth: it compares how skills describe
themselves, which is exactly what an agent sees when choosing between
them — but two skills can describe similar jobs and still differ where
it matters. The default threshold (0.45) was tuned on synthetic
fixtures so near-duplicates flag and unrelated skills do not.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass

from .discover import Skill

DEFAULT_THRESHOLD = 0.45

_STOPWORDS = {
    "a", "an", "the", "and", "or", "of", "to", "in", "on", "for", "with",
    "when", "use", "using", "used", "uses", "this", "that", "it", "is",
    "are", "be", "by", "at", "as", "from", "into", "your", "you", "if",
    "then", "than", "any", "all", "can", "should", "will", "skill",
    "skills", "agent", "agents", "help", "helps", "user", "users",
    "task", "tasks", "work", "working",
}

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def _stem(token: str) -> str:
    """Crude suffix stripping so deploy/deploys/deploying meet."""
    for suffix in ("ing", "edly", "ed", "es", "s"):
        if token.endswith(suffix) and len(token) - len(suffix) >= 3:
            return token[: -len(suffix)]
    return token


def tokenize(text: str) -> list[str]:
    tokens = []
    for raw in _TOKEN_RE.findall(text.lower()):
        if raw in _STOPWORDS or len(raw) < 3:
            continue
        tokens.append(_stem(raw))
    return tokens


def _document(skill: Skill) -> Counter:
    # Name tokens count double: the name is the strongest job signal.
    tokens = tokenize(skill.name.replace("-", " ").replace("_", " ")) * 2
    tokens += tokenize(skill.description)
    return Counter(tokens)


@dataclass
class Conflict:
    a: Skill
    b: Skill
    score: float


def find_conflicts(
    skills: list[Skill],
    threshold: float = DEFAULT_THRESHOLD,
    exclude_pairs: set[frozenset[int]] | None = None,
) -> list[Conflict]:
    """Pairs with TF-IDF cosine similarity >= threshold, best first.

    exclude_pairs holds id() pairs already reported as shadowing, so the
    same two skills are not reported twice.
    """
    docs = [_document(s) for s in skills]
    n = len(docs)
    if n < 2:
        return []

    doc_freq: Counter = Counter()
    for doc in docs:
        for token in doc:
            doc_freq[token] += 1

    def vector(doc: Counter) -> dict[str, float]:
        vec = {}
        for token, count in doc.items():
            tf = 1.0 + math.log(count)
            idf = math.log((1 + n) / (1 + doc_freq[token])) + 1.0
            vec[token] = tf * idf
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        return {t: v / norm for t, v in vec.items()}

    vectors = [vector(d) for d in docs]
    conflicts: list[Conflict] = []
    for i in range(n):
        for j in range(i + 1, n):
            if exclude_pairs and frozenset((id(skills[i]), id(skills[j]))) in exclude_pairs:
                continue
            small, big = (
                (vectors[i], vectors[j])
                if len(vectors[i]) <= len(vectors[j])
                else (vectors[j], vectors[i])
            )
            score = sum(v * big.get(t, 0.0) for t, v in small.items())
            if score >= threshold:
                conflicts.append(Conflict(a=skills[i], b=skills[j], score=score))
    conflicts.sort(key=lambda c: c.score, reverse=True)
    return conflicts
