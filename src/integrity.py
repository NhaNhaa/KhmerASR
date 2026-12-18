"""Read-only integrity checks, Khmer text hygiene verification, diffs, and metrics.

This module intentionally performs zero AI rewriting or automatic transcription.
It verifies dataset health, audio playability, UTF-8/Khmer formatting hygiene,
CSV<->JSONL parity, and computes deterministic analytics for the portfolio viewer.
"""

from __future__ import annotations

import csv
import difflib
import html
import json
import re
import unicodedata
import wave
from collections import Counter
from pathlib import Path
from typing import Iterable

from .schemas import (
    VALID_CATEGORIES,
    VALID_RULE_TAGS,
    HygieneFinding,
    PortfolioEntry,
    PortfolioSummary,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_JSONL_PATH = PROJECT_ROOT / "data" / "khmer_qa_portfolio.jsonl"
DEFAULT_CSV_PATH = PROJECT_ROOT / "data" / "khmer_qa_portfolio.csv"

CSV_FIELDNAMES: tuple[str, ...] = (
    "id",
    "fleurs_id",
    "split",
    "speaker_gender",
    "duration_sec",
    "audio_path",
    "category",
    "lexical_transcript",
    "display_text",
    "rule_tags",
    "audio_needed",
    "qa_note",
    "review_status",
)

# Zero-width space inside ASCII digits or Latin words is a common Khmer ASR hygiene defect.
_ZWSP_IN_ASCII_RE = re.compile(r"[A-Za-z0-9]\u200b[A-Za-z0-9]")
_DOUBLE_SPACE_RE = re.compile(r" {2,}")
_KHMER_CHAR_RE = re.compile(r"[\u1780-\u17FF]")
_TRAILING_ASCII_PERIOD_AFTER_KHMER_RE = re.compile(r"[\u1780-\u17FF]\s*\.$")
_YEAR_WITH_COMMA_RE = re.compile(r"(?:ឆ្នាំ\s*|សតវត្សរ៍ទី\s*)\d,\d{3}\b")


def inspect_wav_duration(wav_path: Path) -> tuple[bool, float, str]:
    """Validate WAV readability via stdlib `wave` and return (ok, duration_sec, info)."""
    if not wav_path.exists():
        return False, 0.0, f"Missing WAV file: {wav_path}"
    if wav_path.stat().st_size == 0:
        return False, 0.0, f"Empty WAV file: {wav_path}"
    try:
        with wave.open(str(wav_path), "rb") as wf:
            frames = wf.getnframes()
            rate = wf.getframerate()
            channels = wf.getnchannels()
            sampwidth = wf.getsampwidth()
        if frames <= 0 or rate <= 0:
            return False, 0.0, f"Invalid WAV header (frames={frames}, rate={rate})"
        duration = round(frames / float(rate), 2)
        return True, duration, f"{rate}Hz/{channels}ch/{sampwidth * 8}bit"
    except (wave.Error, EOFError, OSError) as exc:
        return False, 0.0, f"Corrupt WAV header: {exc}"


def load_portfolio_jsonl(jsonl_path: Path = DEFAULT_JSONL_PATH) -> list[PortfolioEntry]:
    """Load and Pydantic-validate every entry from the canonical JSONL file."""
    entries: list[PortfolioEntry] = []
    with jsonl_path.open("r", encoding="utf-8") as handle:
        for line_no, raw_line in enumerate(handle, start=1):
            line = raw_line.strip()
            if not line:
                continue
            try:
                payload = json.loads(line)
                entries.append(PortfolioEntry.model_validate(payload))
            except Exception as exc:
                raise ValueError(f"Invalid record at {jsonl_path}:{line_no}: {exc}") from exc
    return entries


def save_portfolio_jsonl(
    entries: Iterable[PortfolioEntry],
    jsonl_path: Path = DEFAULT_JSONL_PATH,
) -> None:
    """Persist entries to canonical UTF-8 JSONL (one JSON object per line)."""
    jsonl_path.parent.mkdir(parents=True, exist_ok=True)
    with jsonl_path.open("w", encoding="utf-8", newline="\n") as handle:
        for entry in entries:
            handle.write(
                json.dumps(entry.model_dump(), ensure_ascii=False) + "\n"
            )


def save_portfolio_csv(
    entries: Iterable[PortfolioEntry],
    csv_path: Path = DEFAULT_CSV_PATH,
) -> None:
    """Persist entries to UTF-8 CSV with exact schema parity to JSONL."""
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(CSV_FIELDNAMES))
        writer.writeheader()
        for entry in entries:
            row = entry.model_dump()
            row["rule_tags"] = "|".join(entry.rule_tags)
            row["audio_needed"] = "true" if entry.audio_needed else "false"
            row["duration_sec"] = f"{entry.duration_sec:.2f}"
            writer.writerow(row)


def load_portfolio_csv(csv_path: Path = DEFAULT_CSV_PATH) -> list[PortfolioEntry]:
    """Load and Pydantic-validate every entry from the mirrored CSV export."""
    entries: list[PortfolioEntry] = []
    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row_no, row in enumerate(reader, start=2):
            try:
                payload = {
                    "id": row["id"],
                    "fleurs_id": int(row["fleurs_id"]),
                    "split": row["split"],
                    "speaker_gender": row["speaker_gender"],
                    "duration_sec": float(row["duration_sec"]),
                    "audio_path": row["audio_path"],
                    "category": row["category"],
                    "lexical_transcript": row["lexical_transcript"],
                    "display_text": row["display_text"],
                    "rule_tags": [
                        t.strip() for t in row["rule_tags"].split("|") if t.strip()
                    ],
                    "audio_needed": row["audio_needed"].strip().lower() == "true",
                    "qa_note": row["qa_note"],
                    "review_status": row["review_status"],
                }
                entries.append(PortfolioEntry.model_validate(payload))
            except Exception as exc:
                raise ValueError(f"Invalid CSV row at {csv_path}:{row_no}: {exc}") from exc
    return entries


def check_csv_jsonl_parity(
    jsonl_path: Path = DEFAULT_JSONL_PATH,
    csv_path: Path = DEFAULT_CSV_PATH,
) -> list[HygieneFinding]:
    """Verify exact row-by-row parity between JSONL and CSV exports."""
    findings: list[HygieneFinding] = []
    if not jsonl_path.exists():
        return [
            HygieneFinding(
                entry_id="PORTFOLIO",
                severity="error",
                code="MISSING_JSONL",
                message=f"Canonical JSONL file not found: {jsonl_path}",
            )
        ]
    if not csv_path.exists():
        return [
            HygieneFinding(
                entry_id="PORTFOLIO",
                severity="error",
                code="MISSING_CSV",
                message=f"Mirrored CSV file not found: {csv_path}",
            )
        ]

    jsonl_entries = load_portfolio_jsonl(jsonl_path)
    csv_entries = load_portfolio_csv(csv_path)

    if len(jsonl_entries) != len(csv_entries):
        findings.append(
            HygieneFinding(
                entry_id="PORTFOLIO",
                severity="error",
                code="PARITY_COUNT_MISMATCH",
                message=(
                    f"JSONL has {len(jsonl_entries)} rows, "
                    f"but CSV has {len(csv_entries)} rows."
                ),
            )
        )
        return findings

    for j_entry, c_entry in zip(jsonl_entries, csv_entries):
        if j_entry.model_dump() != c_entry.model_dump():
            findings.append(
                HygieneFinding(
                    entry_id=j_entry.id,
                    severity="error",
                    code="PARITY_FIELD_MISMATCH",
                    message=f"JSONL and CSV diverge on record {j_entry.id}.",
                )
            )
    return findings


def check_entry_hygiene(
    entry: PortfolioEntry,
    project_root: Path = PROJECT_ROOT,
) -> list[HygieneFinding]:
    """Run all read-only audio, Unicode, Khmer punctuation, and rule checks on one entry."""
    findings: list[HygieneFinding] = []
    display = entry.display_text
    lexical = entry.lexical_transcript

    # 1. WAV existence, header validity, and duration alignment
    wav_path = project_root / entry.audio_path
    ok, actual_dur, info = inspect_wav_duration(wav_path)
    if not ok:
        findings.append(
            HygieneFinding(
                entry_id=entry.id,
                severity="error",
                code="WAV_INVALID",
                message=info,
            )
        )
    elif abs(actual_dur - entry.duration_sec) > 0.15:
        findings.append(
            HygieneFinding(
                entry_id=entry.id,
                severity="error",
                code="WAV_DURATION_MISMATCH",
                message=(
                    f"Recorded duration {entry.duration_sec:.2f}s differs from "
                    f"WAV header duration {actual_dur:.2f}s."
                ),
            )
        )

    # 2. UTF-8 NFC normalization check
    if unicodedata.normalize("NFC", display) != display:
        findings.append(
            HygieneFinding(
                entry_id=entry.id,
                severity="error",
                code="NON_NFC_DISPLAY",
                message="display_text is not UTF-8 NFC normalized.",
            )
        )
    if unicodedata.normalize("NFC", lexical) != lexical:
        findings.append(
            HygieneFinding(
                entry_id=entry.id,
                severity="warning",
                code="NON_NFC_LEXICAL",
                message="lexical_transcript is not UTF-8 NFC normalized.",
            )
        )

    # 3. Khmer script presence
    if not _KHMER_CHAR_RE.search(display):
        findings.append(
            HygieneFinding(
                entry_id=entry.id,
                severity="error",
                code="NO_KHMER_TEXT",
                message="display_text contains no Khmer Unicode characters.",
            )
        )

    # 4. Trailing ASCII period after Khmer script (should be Khmer Khan ។)
    if _TRAILING_ASCII_PERIOD_AFTER_KHMER_RE.search(display):
        findings.append(
            HygieneFinding(
                entry_id=entry.id,
                severity="error",
                code="TRAILING_ASCII_PERIOD",
                message="display_text ends with an ASCII '.' after Khmer text instead of '។'.",
            )
        )

    # 5. Sentence-final punctuation check (R5)
    if not display.endswith(("។", "?", "!", "”", '"', "»")):
        findings.append(
            HygieneFinding(
                entry_id=entry.id,
                severity="error",
                code="MISSING_TERMINAL_PUNCT",
                message="display_text does not end with standard terminal punctuation (។ or ?).",
            )
        )

    # 6. Stray ZWSP inside ASCII alphanumeric runs
    if _ZWSP_IN_ASCII_RE.search(display):
        findings.append(
            HygieneFinding(
                entry_id=entry.id,
                severity="error",
                code="STRAY_ZWSP_IN_ASCII",
                message="display_text contains a stray zero-width space (\\u200b) inside Latin/digits.",
            )
        )

    # 7. Duplicate ASCII spaces
    if _DOUBLE_SPACE_RE.search(display):
        findings.append(
            HygieneFinding(
                entry_id=entry.id,
                severity="error",
                code="DOUBLE_ASCII_SPACE",
                message="display_text contains consecutive ASCII spaces.",
            )
        )

    # 8. Accidental comma inside Khmer calendar year
    if _YEAR_WITH_COMMA_RE.search(display):
        findings.append(
            HygieneFinding(
                entry_id=entry.id,
                severity="error",
                code="COMMA_IN_YEAR",
                message="display_text contains a thousand separator inside a calendar year.",
            )
        )

    # 9. R7 tag consistency with audio_needed boolean
    has_r7 = "R7_audio_disambig" in entry.rule_tags
    if entry.audio_needed and not has_r7:
        findings.append(
            HygieneFinding(
                entry_id=entry.id,
                severity="error",
                code="R7_TAG_MISSING",
                message="audio_needed is True, so rule_tags must include R7_audio_disambig.",
            )
        )
    if not entry.audio_needed and has_r7:
        findings.append(
            HygieneFinding(
                entry_id=entry.id,
                severity="error",
                code="R7_TAG_UNEXPECTED",
                message="rule_tags includes R7_audio_disambig, so audio_needed must be True.",
            )
        )

    # 10. QA note must be substantive plain English without robotic R1-R7 shorthand codes
    if len(entry.qa_note.strip()) < 25:
        findings.append(
            HygieneFinding(
                entry_id=entry.id,
                severity="error",
                code="QA_NOTE_TOO_SHORT",
                message="qa_note should explain the display-text edits clearly (>= 25 characters).",
            )
        )
    if re.search(r"\bR[1-7]\b", entry.qa_note):
        findings.append(
            HygieneFinding(
                entry_id=entry.id,
                severity="error",
                code="QA_NOTE_CONTAINS_RULE_CODE",
                message="qa_note should use natural plain English instead of R1-R7 shorthand codes.",
            )
        )

    return findings


def audit_portfolio(
    entries: list[PortfolioEntry],
    project_root: Path = PROJECT_ROOT,
    jsonl_path: Path | None = None,
    csv_path: Path | None = None,
) -> list[HygieneFinding]:
    """Run portfolio-wide integrity checks across all entries and optional file parity."""
    findings: list[HygieneFinding] = []

    ids = [e.id for e in entries]
    if len(ids) != len(set(ids)):
        findings.append(
            HygieneFinding(
                entry_id="PORTFOLIO",
                severity="error",
                code="DUPLICATE_IDS",
                message="Duplicate entry IDs detected in portfolio.",
            )
        )

    fleurs_ids = [(e.split, e.fleurs_id) for e in entries]
    if len(fleurs_ids) != len(set(fleurs_ids)):
        findings.append(
            HygieneFinding(
                entry_id="PORTFOLIO",
                severity="error",
                code="DUPLICATE_FLEURS_IDS",
                message="Duplicate (split, fleurs_id) utterances detected in portfolio.",
            )
        )

    for entry in entries:
        findings.extend(check_entry_hygiene(entry, project_root=project_root))

    if jsonl_path is not None and csv_path is not None:
        findings.extend(check_csv_jsonl_parity(jsonl_path=jsonl_path, csv_path=csv_path))

    return findings


def compute_summary(
    entries: list[PortfolioEntry],
    findings: list[HygieneFinding] | None = None,
) -> PortfolioSummary:
    """Compute deterministic portfolio summary statistics."""
    findings = findings or []
    durations = [e.duration_sec for e in entries]
    total_dur = round(sum(durations), 2)
    count = len(entries)
    avg_dur = round(total_dur / count, 2) if count else 0.0
    min_dur = round(min(durations), 2) if count else 0.0
    max_dur = round(max(durations), 2) if count else 0.0

    audio_needed_count = sum(1 for e in entries if e.audio_needed)
    audio_needed_pct = round((audio_needed_count / count) * 100.0, 1) if count else 0.0

    gender_counter = Counter(e.speaker_gender for e in entries)
    split_counter = Counter(e.split for e in entries)
    category_counter = Counter(e.category for e in entries)
    rule_counter: Counter[str] = Counter()
    for e in entries:
        rule_counter.update(e.rule_tags)
    review_counter = Counter(e.review_status for e in entries)

    return PortfolioSummary(
        total_entries=count,
        total_duration_sec=total_dur,
        avg_duration_sec=avg_dur,
        min_duration_sec=min_dur,
        max_duration_sec=max_dur,
        audio_needed_count=audio_needed_count,
        audio_needed_pct=audio_needed_pct,
        gender_counts=dict(sorted(gender_counter.items())),
        split_counts=dict(sorted(split_counter.items())),
        category_counts={cat: category_counter.get(cat, 0) for cat in VALID_CATEGORIES},
        rule_tag_counts={tag: rule_counter.get(tag, 0) for tag in VALID_RULE_TAGS},
        review_status_counts=dict(sorted(review_counter.items())),
        error_count=sum(1 for f in findings if f.severity == "error"),
        warning_count=sum(1 for f in findings if f.severity == "warning"),
    )


def render_inline_diff_html(lexical: str, display: str) -> str:
    """Render an HTML-escaped inline span diff from raw lexical text to display text.

    Highlights formatting additions in emerald and removed/replaced lexical characters
    in muted rose so reviewers can spot punctuation, casing, and numeral edits at a glance.
    """
    matcher = difflib.SequenceMatcher(a=lexical, b=display, autojunk=False)
    parts: list[str] = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            parts.append(html.escape(display[j1:j2]))
        elif tag == "insert":
            added = html.escape(display[j1:j2])
            parts.append(
                f'<span style="background:#d1fae5;color:#065f46;padding:1px 3px;'
                f'border-radius:4px;font-weight:600;">{added}</span>'
            )
        elif tag == "delete":
            removed = html.escape(lexical[i1:i2])
            parts.append(
                f'<span style="background:#fee2e2;color:#991b1b;text-decoration:line-through;'
                f'padding:1px 3px;border-radius:4px;opacity:0.85;">{removed}</span>'
            )
        elif tag == "replace":
            removed = html.escape(lexical[i1:i2])
            added = html.escape(display[j1:j2])
            parts.append(
                f'<span style="background:#fee2e2;color:#991b1b;text-decoration:line-through;'
                f'padding:1px 3px;border-radius:4px;opacity:0.85;">{removed}</span>'
                f'<span style="background:#d1fae5;color:#065f46;padding:1px 3px;'
                f'border-radius:4px;font-weight:600;">{added}</span>'
            )
    return "".join(parts)
