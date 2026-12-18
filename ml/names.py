"""Fuzzy team-name matching shared by feature building and prediction."""
from __future__ import annotations

import re
import unicodedata

DROP = {"fc", "afc", "cf", "sc", "ac", "club", "the", "de", "cd", "ca", "if", "fk", "bk", "sv", "vfl", "vfb"}
ALIASES = {
    "utd": "united",
    "man": "manchester",
    "sheff": "sheffield",
    "spurs": "tottenham",
    "wolves": "wolverhampton",
    "wba": "west brom",
    "nott": "nottingham",
    "psg": "paris saint germain",
}


def tokens(name: str) -> list[str]:
    text = unicodedata.normalize("NFD", name).encode("ascii", "ignore").decode().lower().replace("&", " and ")
    text = re.sub(r"[^a-z0-9 ]", " ", text)
    out: list[str] = []
    for token in text.split():
        out.extend(ALIASES.get(token, token).split())
    return [t for t in out if t and t not in DROP and len(t) > 1]


def team_score(a: str, b: str) -> float:
    ta, tb = set(tokens(a)), set(tokens(b))
    if not ta or not tb:
        return 0.0
    if ta == tb:
        return 1.0
    overlap = len(ta & tb) / len(ta | tb)
    joined_a, joined_b = " ".join(sorted(ta)), " ".join(sorted(tb))
    contained = joined_a in joined_b or joined_b in joined_a
    return max(overlap, 0.5 + 0.5 * overlap if contained else overlap)


def match_team(name: str, candidates: list[str], threshold: float = 0.5) -> str:
    scored = sorted(((team_score(name, c), c) for c in candidates), reverse=True)
    return scored[0][1] if scored and scored[0][0] >= threshold else name
