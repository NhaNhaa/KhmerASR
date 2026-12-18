"""Compile QA_AUDIT_REPORT.md deterministically from data/khmer_qa_portfolio.jsonl."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.integrity import (  # noqa: E402
    DEFAULT_CSV_PATH,
    DEFAULT_JSONL_PATH,
    audit_portfolio,
    compute_summary,
    load_portfolio_jsonl,
)
from src.schemas import (  # noqa: E402
    CATEGORY_LABELS,
    CLIP_TITLES,
    RULE_DISPLAY_NAMES,
    VALID_CATEGORIES,
    PortfolioEntry,
)

REPORT_PATH = PROJECT_ROOT / "QA_AUDIT_REPORT.md"


def _pick_featured_examples(entries: list[PortfolioEntry]) -> list[PortfolioEntry]:
    """Select 1 representative high-signal entry from each of the 6 categories."""
    featured: list[PortfolioEntry] = []
    for cat in VALID_CATEGORIES:
        cat_entries = [e for e in entries if e.category == cat]
        if not cat_entries:
            continue
        # Prefer entries with visible lexical->display differences and richer rule tags
        cat_entries.sort(
            key=lambda e: (
                e.lexical_transcript != e.display_text,
                len(e.rule_tags),
                e.audio_needed,
            ),
            reverse=True,
        )
        featured.append(cat_entries[0])
    return featured


def _escape_md_cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def build_report_markdown(entries: list[PortfolioEntry]) -> str:
    findings = audit_portfolio(
        entries,
        project_root=PROJECT_ROOT,
        jsonl_path=DEFAULT_JSONL_PATH,
        csv_path=DEFAULT_CSV_PATH,
    )
    summary = compute_summary(entries, findings)
    featured = _pick_featured_examples(entries)

    male_n = summary.gender_counts.get("male", 0)
    female_n = summary.gender_counts.get("female", 0)
    other_n = summary.gender_counts.get("other", 0)
    gender_str = f"{male_n} Male / {female_n} Female" + (
        f" / {other_n} Other" if other_n else ""
    )

    verified_n = summary.review_status_counts.get("native_verified", 0)
    pre_n = summary.review_status_counts.get("pre_audited", 0)
    if verified_n == summary.total_entries:
        review_str = f"{verified_n}/{summary.total_entries} Native Verified"
    elif verified_n > 0:
        review_str = f"{verified_n} Native Verified, {pre_n} Pre-Audited"
    else:
        review_str = f"{pre_n}/{summary.total_entries} Pre-Audited (awaiting final native skim)"

    lines: list[str] = [
        "# Khmer ASR Linguistic QA Audit Report",
        "",
        "> **Compiled automatically** from `data/khmer_qa_portfolio.jsonl` by `scripts/build_report.py` so every metric, count, and example stays 100% synchronized with the underlying dataset.",
        "",
        "---",
        "",
        "## 1. Portfolio Snapshot",
        "",
        "| Metric | Value |",
        "| :--- | :--- |",
        f"| **Audited Utterances** | **{summary.total_entries}** real Cambodian human speech clips |",
        "| **Source Corpus & License** | Google Research FLEURS (`google/fleurs`, `km_kh`) — **CC-BY-4.0** |",
        f"| **Source Splits** | `dev`: {summary.split_counts.get('dev', 0)} · `test`: {summary.split_counts.get('test', 0)} |",
        f"| **Speaker Gender Balance** | {gender_str} |",
        f"| **Total Audio Duration** | **{summary.total_duration_sec:.2f}s** ({summary.total_duration_sec / 60.0:.2f} min; avg {summary.avg_duration_sec:.2f}s, range {summary.min_duration_sec:.2f}s–{summary.max_duration_sec:.2f}s) |",
        f"| **On-Demand Audio Disambiguation (`R7`)** | **{summary.audio_needed_count}/{summary.total_entries}** clips ({summary.audio_needed_pct:.1f}%) |",
        f"| **Automated Integrity Check** | **{summary.error_count} errors**, {summary.warning_count} warnings (WAV, UTF-8 NFC, Khmer punctuation, CSV↔JSONL parity) |",
        f"| **Review Provenance** | {review_str} |",
        "",
        "---",
        "",
        "## 2. Linguistic Category Coverage",
        "",
        "| Category | Clips | Share |",
        "| :--- | :---: | :---: |",
    ]

    for cat in VALID_CATEGORIES:
        cnt = summary.category_counts.get(cat, 0)
        pct = (cnt / summary.total_entries * 100.0) if summary.total_entries else 0.0
        lines.append(f"| {CATEGORY_LABELS[cat]} | {cnt} | {pct:.1f}% |")

    lines.extend(
        [
            "",
            "---",
            "",
            "## 3. Quality Check Frequency",
            "",
            "| Quality Check | Applied On | Coverage |",
            "| :--- | :---: | :---: |",
        ]
    )

    for tag, count in summary.rule_tag_counts.items():
        pct = (count / summary.total_entries * 100.0) if summary.total_entries else 0.0
        check_name = RULE_DISPLAY_NAMES[tag]
        lines.append(f"| {check_name} | {count}/{summary.total_entries} | {pct:.1f}% |")

    lines.extend(
        [
            "",
            "---",
            "",
            "## 4. Featured Before → After Linguistic QA Examples",
            "",
            "Each example below pairs the raw unformatted Khmer lexical transcript with the style-guide-compliant display text, preserving 100% of spoken words.",
            "",
        ]
    )

    for entry in featured:
        audio_badge = "Yes" if entry.audio_needed else "No"
        tags_fmt = ", ".join(RULE_DISPLAY_NAMES[t] for t in entry.rule_tags)
        note_points = [ln.strip() for ln in entry.qa_note.splitlines() if ln.strip()]
        note_inline = " ".join(f"{idx}. {pt}" for idx, pt in enumerate(note_points, start=1))
        title = CLIP_TITLES.get(entry.id, entry.id)
        lines.extend(
            [
                f"### {entry.id} — {title} ({CATEGORY_LABELS[entry.category]})",
                f"- **Provenance:** FLEURS `{entry.split}` `#{entry.fleurs_id}` · Speaker: `{entry.speaker_gender}` · Duration: `{entry.duration_sec:.2f}s` · Audio Verified: {audio_badge}",
                f"- **Checks Applied:** {tags_fmt}",
                f"- **Raw Lexical Transcript:** `{_escape_md_cell(entry.lexical_transcript)}`",
                f"- **Audited Display Text:** `{_escape_md_cell(entry.display_text)}`",
                f"- **QA Notes:** {note_inline}",
                "",
            ]
        )

    lines.extend(
        [
            "---",
            "",
            "## 5. Key Khmer Display-Text QA Observations",
            "",
            "1. **Punctuation & Sentence Boundary Recovery (`R5`):** Raw ASR lexical output drops Khmer sentence-final `។` (Khan), question marks (`?`), clause breaks, and quotation marks. Restoring proper Khmer punctuation—without replacing `។` with ASCII `.`—immediately improves readability while keeping every spoken word verbatim (`R1`).",
            "2. **Mixed-Script Normalization (`R2`, `R3`, `R4`, `R6`):** Real Cambodian speech frequently mixes Khmer grammar with Arabic numerals, years, currencies, measurements, and international English names/acronyms. Consistent casing, thousand separators (while avoiding commas in 4-digit years), and clean Unicode spacing prevent downstream display defects.",
            "3. **Targeted On-Demand Audio Review (`R7`):** Listening to reference audio is reserved for genuine ambiguity—such as confirming rising question intonation (`?` vs. `។`), verifying spoken numerical figures/years, or checking long multi-clause boundaries—mirroring production linguistic QA workflows.",
            "",
            "---",
            "",
            "## 6. Attribution & License",
            "",
            "- **Audio & Reference Transcripts:** Conneau et al. (2022), *FLEURS: Few-shot Learning Evaluation of Universal Representations of Speech*, Google Research (`google/fleurs`, `km_kh`), licensed under **CC-BY-4.0**.",
            "- **Formatting Specification & QA Annotations:** See `STYLE_GUIDE.md` and `data/khmer_qa_portfolio.jsonl`.",
            "",
        ]
    )

    return "\n".join(lines)


def main() -> None:
    entries = load_portfolio_jsonl(DEFAULT_JSONL_PATH)
    markdown = build_report_markdown(entries)
    REPORT_PATH.write_text(markdown, encoding="utf-8", newline="\n")
    print(f"Wrote {REPORT_PATH} ({len(entries)} entries).")


if __name__ == "__main__":
    main()
