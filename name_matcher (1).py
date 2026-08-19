"""
Fuzzy matching of text parsed from a results PDF (a "name [+ club]" blob,
or a race-section header) against the database's Skater and Race rows.

Uses rapidfuzz's token_sort_ratio, which tokenizes and alphabetically
sorts before comparing -- so word order in the PDF doesn't matter (e.g.
"de Vries Jan" and "Jan de Vries" score identically). Anything below
CONFIDENT_MATCH_THRESHOLD is treated as "no match" by the callers in
pdf_parser.py, rather than silently accepted -- better to flag it for a
human than to credit the wrong skater with points.
"""
import unicodedata
from dataclasses import dataclass
from typing import Optional

from rapidfuzz import fuzz
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Race, Skater

CONFIDENT_MATCH_THRESHOLD = 88  # 0-100; auto-accept at/above this score


@dataclass
class NameMatch:
    skater: Optional[Skater]
    score: float
    candidates: list[tuple[Skater, float]]  # top few alternates, useful for a manual-review UI later


def _normalize(text: str) -> str:
    """Lowercase, strip accents, collapse whitespace -- makes matching
    resilient to accent differences and inconsistent spacing."""
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    return " ".join(text.lower().split())


def match_skater(raw_text: str, candidates: list[Skater]) -> NameMatch:
    """
    Scores a raw "name [+ club]" blob against every candidate skater's
    "name + team_name" combined. Deliberately doesn't try to split the
    blob into separate name/club fields first -- that split is often
    ambiguous in whitespace-aligned PDF text, and the order-independent
    ratio makes the split unnecessary.
    """
    if not candidates:
        return NameMatch(skater=None, score=0.0, candidates=[])

    blob_norm = _normalize(raw_text)
    scored = [
        (skater, fuzz.token_sort_ratio(blob_norm, _normalize(f"{skater.name} {skater.team_name or ''}")))
        for skater in candidates
    ]
    scored.sort(key=lambda pair: pair[1], reverse=True)
    best_skater, best_score = scored[0]

    return NameMatch(
        skater=best_skater if best_score >= CONFIDENT_MATCH_THRESHOLD else None,
        score=best_score,
        candidates=scored[:3],
    )


def match_race(raw_label: str, candidates: list[Race]) -> Optional[Race]:
    """Fuzzy-matches a parsed race-section header against this tournament's races."""
    if not candidates:
        return None

    label_norm = _normalize(raw_label)
    scored = [(race, fuzz.token_sort_ratio(label_norm, _normalize(race.name_distance))) for race in candidates]
    scored.sort(key=lambda pair: pair[1], reverse=True)
    best_race, best_score = scored[0]

    return best_race if best_score >= CONFIDENT_MATCH_THRESHOLD else None


def get_active_senior_skaters(db: Session) -> list[Skater]:
    return db.execute(select(Skater).where(Skater.is_active_senior.is_(True))).scalars().all()
