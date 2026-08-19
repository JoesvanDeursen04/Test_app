"""
Robust(ish) PDF results parser for KNSB/Sportity-style inline speed
skating result exports.

These PDFs are "notoriously messy": no two organizers export quite the
same way, borders/tables aren't always drawn, DNF/DNS/DSQ notation
varies, and a single file often covers several races/categories. Rather
than assume one fixed layout, this module:

  1. Extracts raw text line-by-line (pdfplumber) -- table extraction is
     unreliable when there are no drawn table borders, which is common
     for exported/printed results, so we don't rely on it.
  2. Tracks the most recent line that "looks like" a race/category
     header as the current race_label, then treats every following line
     that starts with a rank number or a DNF/DNS/DSQ-style marker as a
     result row.
  3. Deliberately does NOT try to split "name" from "club" within a row
     -- that split is often ambiguous in whitespace-aligned PDF text.
     Instead the whole middle blob is fuzzy-matched (name_matcher.py)
     against "skater.name + skater.team_name" combined, which sidesteps
     the split problem entirely.
  4. Never silently guesses: anything that can't be matched with
     reasonable confidence (unrecognized race section, or no skater
     match above the threshold) is reported back for human review
     instead of being written to the database.

The time/points patterns below were checked against real 2014 EK results
(e.g. "1:04:27.631" for a marathon, "16 pts. (13:09.666)" for a points
race) turned up via web search, and tested standalone before wiring this
into the app -- see the __main__ block at the bottom for how to re-run
that kind of check against one of your actual PDFs.

Known limitation: this only reads text that's actually embedded in the
PDF. A scanned/photographed results sheet (image-only PDF) needs OCR
first, which isn't implemented here -- see process_pdf_upload().

The exact status abbreviations (DNF/NF/OPG/...) and the header-detection
keywords are my best guess at common Dutch/Flemish speed-skating
notation, not verified against a real KNSB/Sportity export specifically
-- run this file directly against one of your real PDFs and adjust the
patterns to match what you actually see there.
"""
import io
import re
from dataclasses import asdict, dataclass
from typing import Iterable, Optional

import pdfplumber
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ingestion.name_matcher import get_active_senior_skaters, match_race, match_skater
from app.models import Race, ResultStatus

# ---------------------------------------------------------------------
# Patterns -- tune these against real output, see module docstring
# ---------------------------------------------------------------------

_STATUS_WORDS = r"DNF|NF|OPG(?:AVE)?|DNS|NS|AFW|DSQ|DIS|DQ|GEDISK"

ROW_PREFIX_PATTERN = re.compile(
    rf"^\s*(?:(?P<rank>\d{{1,3}})[.\)]?|(?P<status_prefix>{_STATUS_WORDS}))\s+",
    re.IGNORECASE,
)
TRAILING_PAREN_PATTERN = re.compile(r"\s*\([^()]*\)\s*$")
RESULT_SUFFIX_PATTERN = re.compile(
    rf"""(?P<result>
        (?:\d{{1,2}}:)?\d{{1,2}}:\d{{2}}[.,]\d{{2,3}}   # (h:)?mm:ss.ms -- e.g. "1:04:27.631" or "13:09.666"
        |\d{{1,3}}[.,]\d{{2,3}}                          # ss.ms -- e.g. "41.532"
        |\d{{1,2}}\s*(?:pts?|p|punten)\.?                # points -- e.g. "16 pts."
        |{_STATUS_WORDS}
    )\s*$""",
    re.IGNORECASE | re.VERBOSE,
)
BIB_PREFIX_PATTERN = re.compile(r"^\s*(?P<bib>\d{1,4})\s+(?=[A-Za-zÀ-ÿ])")
SECTION_HEADER_HINT = re.compile(
    r"(\d+\s*(?:m|km|meter)\b|dames|heren|vrouwen|mannen|senioren|"
    r"puntenkoers|ontsnapping|sprint|tijdrit|elimination|points\s*race|marathon|relay|estafette)",
    re.IGNORECASE,
)

STATUS_ALIASES: dict[str, ResultStatus] = {
    "DNF": ResultStatus.DNF, "NF": ResultStatus.DNF, "OPG": ResultStatus.DNF, "OPGAVE": ResultStatus.DNF,
    "DNS": ResultStatus.DNS, "NS": ResultStatus.DNS, "AFW": ResultStatus.DNS,
    "DSQ": ResultStatus.DSQ, "DIS": ResultStatus.DSQ, "DQ": ResultStatus.DSQ, "GEDISK": ResultStatus.DSQ,
}


@dataclass
class RawResultRow:
    race_label: str
    name_club_blob: str
    position: Optional[int]
    status: ResultStatus
    result_raw: str  # kept for audit/debugging, not otherwise used


@dataclass
class PdfIngestResult:
    matched: list[tuple[int, int, Optional[int], ResultStatus]]  # (race_id, skater_id, position, status)
    unmatched: list[dict]


def _iter_lines(pdf_bytes: bytes) -> Iterable[str]:
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            yield from text.split("\n")


def _resolve_position_and_status(rank_raw: Optional[str], result_raw: str) -> tuple[Optional[int], ResultStatus]:
    """
    Called only for numeric-rank rows: the trailing result token might
    itself be a disguised DNF/DNS/DSQ (rank column left at original start
    order, but the time/points column shows a status instead).
    """
    resolved = STATUS_ALIASES.get(result_raw.strip().upper().rstrip("."))
    if resolved is not None:
        return None, resolved
    if rank_raw is not None:
        return int(rank_raw), ResultStatus.FINISHED
    return None, ResultStatus.FINISHED


def parse_pdf_results(pdf_bytes: bytes) -> list[RawResultRow]:
    """
    Extracts (race_label, position, status, name_club_blob) rows from a
    results PDF. Does not touch the database or try to match anything to
    real Race/Skater rows -- see process_pdf_upload() for that.
    """
    rows: list[RawResultRow] = []
    current_label = "Unknown race"

    for raw_line in _iter_lines(pdf_bytes):
        line = raw_line.strip()
        if not line:
            continue

        prefix_match = ROW_PREFIX_PATTERN.match(line)
        if not prefix_match:
            if SECTION_HEADER_HINT.search(line) and len(line) < 80:
                current_label = line
            continue

        remainder = TRAILING_PAREN_PATTERN.sub("", line[prefix_match.end():])
        status_prefix = prefix_match.group("status_prefix")

        if status_prefix is not None:
            # A DNF/DNS/DSQ marker already told us everything; whatever's
            # left on the line is just the name -- no result token needed.
            name_blob = remainder.strip(" -")
            result_raw = status_prefix.upper()
            position, res_status = None, STATUS_ALIASES[status_prefix.strip().upper().rstrip(".")]
        else:
            result_match = RESULT_SUFFIX_PATTERN.search(remainder)
            if not result_match:
                continue  # numeric rank but nothing recognizable at the end -- skip rather than guess
            middle = remainder[: result_match.start()]
            bib_match = BIB_PREFIX_PATTERN.match(middle)
            if bib_match:
                middle = middle[bib_match.end():]
            name_blob = middle.strip(" -")
            result_raw = result_match.group("result").strip()
            position, res_status = _resolve_position_and_status(prefix_match.group("rank"), result_raw)

        if not name_blob:
            continue  # nothing left to match a skater against

        rows.append(
            RawResultRow(
                race_label=current_label,
                name_club_blob=name_blob,
                position=position,
                status=res_status,
                result_raw=result_raw,
            )
        )

    return rows


def process_pdf_upload(db: Session, pdf_bytes: bytes, tournament_id: int) -> PdfIngestResult:
    """
    Full pipeline: parse -> fuzzy-match race sections and skater names
    against this tournament's races and the active senior skater pool.
    Anything that doesn't clear the confidence threshold goes to
    `unmatched` instead of being written, so a human can fix just those
    rows rather than the whole upload failing or silently guessing wrong.
    """
    raw_rows = parse_pdf_results(pdf_bytes)
    if not raw_rows:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "Could not find any result rows in this PDF. If it's a scanned "
            "image rather than exported text, it needs OCR first (not "
            "implemented here) -- try re-exporting from Sportity as a "
            "text-based PDF, or use the .xlsx/.csv path instead.",
        )

    races = db.execute(select(Race).where(Race.tournament_id == tournament_id)).scalars().all()
    skaters = get_active_senior_skaters(db)

    matched: list[tuple[int, int, Optional[int], ResultStatus]] = []
    unmatched: list[dict] = []

    for row in raw_rows:
        race = match_race(row.race_label, races)
        if race is None:
            unmatched.append({
                **asdict(row),
                "reason": f"Could not match race section '{row.race_label}' to a race in this tournament",
            })
            continue

        name_match = match_skater(row.name_club_blob, skaters)
        if name_match.skater is None:
            best = name_match.candidates[0][0].name if name_match.candidates else "none"
            unmatched.append({
                **asdict(row),
                "reason": f"No confident skater match for '{row.name_club_blob}' "
                          f"(best guess: {best}, {name_match.score:.0f}% match)",
            })
            continue

        matched.append((race.id, name_match.skater.id, row.position, row.status))

    return PdfIngestResult(matched=matched, unmatched=unmatched)


if __name__ == "__main__":
    # Quick local test against a real PDF, no DB/FastAPI needed:
    #   python -m app.ingestion.pdf_parser path/to/results.pdf
    import sys

    if len(sys.argv) != 2:
        print("Usage: python -m app.ingestion.pdf_parser <path-to-pdf>")
        raise SystemExit(1)

    with open(sys.argv[1], "rb") as f:
        parsed_rows = parse_pdf_results(f.read())

    print(f"Parsed {len(parsed_rows)} row(s):\n")
    for r in parsed_rows:
        pos = r.position if r.position is not None else "-"
        print(f"[{r.race_label}] pos={pos!s:>3} status={r.status.value:8s} '{r.name_club_blob}' (raw: {r.result_raw!r})")
