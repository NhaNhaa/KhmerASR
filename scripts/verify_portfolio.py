"""CLI integrity verifier for the Khmer ASR Human Linguistic QA Portfolio."""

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
from src.schemas import CATEGORY_LABELS, RULE_LABELS  # noqa: E402


def main() -> int:
    if not DEFAULT_JSONL_PATH.exists():
        print(f"[ERROR] Missing dataset: {DEFAULT_JSONL_PATH}")
        return 1

    entries = load_portfolio_jsonl(DEFAULT_JSONL_PATH)
    findings = audit_portfolio(
        entries,
        project_root=PROJECT_ROOT,
        jsonl_path=DEFAULT_JSONL_PATH,
        csv_path=DEFAULT_CSV_PATH,
    )
    summary = compute_summary(entries, findings)

    print("=== Khmer ASR Linguistic QA Portfolio Audit ===")
    print(f"Total entries:      {summary.total_entries}")
    print(
        f"Audio duration:     {summary.total_duration_sec:.2f}s total "
        f"(avg {summary.avg_duration_sec:.2f}s, min {summary.min_duration_sec:.2f}s, "
        f"max {summary.max_duration_sec:.2f}s)"
    )
    print(
        f"Audio disambig:     {summary.audio_needed_count}/{summary.total_entries} "
        f"({summary.audio_needed_pct:.1f}%)"
    )
    print(f"Speaker gender:     {summary.gender_counts}")
    print(f"FLEURS splits:      {summary.split_counts}")
    print(f"Review status:      {summary.review_status_counts}")
    print("\nCategory distribution:")
    for cat, count in summary.category_counts.items():
        print(f"  - {CATEGORY_LABELS[cat]:34s}: {count}")
    print("\nRule tag frequency:")
    for tag, count in summary.rule_tag_counts.items():
        print(f"  - {RULE_LABELS[tag]:40s}: {count}")

    print(
        f"\nIntegrity findings: {summary.error_count} error(s), "
        f"{summary.warning_count} warning(s)"
    )
    for finding in findings:
        print(
            f"  [{finding.severity.upper()}] {finding.entry_id} "
            f"({finding.code}): {finding.message}"
        )

    if summary.error_count > 0:
        print("\nAUDIT FAILED: Fix all errors above before publishing.")
        return 1

    print("\nAUDIT PASSED: All schema, WAV, Khmer hygiene, and parity checks succeeded.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
