"""Automated integrity test suite for the Khmer ASR Linguistic QA Portfolio."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.integrity import (  # noqa: E402
    DEFAULT_CSV_PATH,
    DEFAULT_JSONL_PATH,
    audit_portfolio,
    check_csv_jsonl_parity,
    compute_summary,
    inspect_wav_duration,
    load_portfolio_csv,
    load_portfolio_jsonl,
    render_inline_diff_html,
)
from src.schemas import VALID_CATEGORIES  # noqa: E402


def test_portfolio_files_exist() -> None:
    assert DEFAULT_JSONL_PATH.exists(), "data/khmer_qa_portfolio.jsonl must exist"
    assert DEFAULT_CSV_PATH.exists(), "data/khmer_qa_portfolio.csv must exist"
    assert (PROJECT_ROOT / "STYLE_GUIDE.md").exists(), "STYLE_GUIDE.md must exist"
    assert (PROJECT_ROOT / "QA_AUDIT_REPORT.md").exists(), "QA_AUDIT_REPORT.md must exist"


def test_exact_30_entries_with_sequential_ids() -> None:
    entries = load_portfolio_jsonl(DEFAULT_JSONL_PATH)
    assert len(entries) == 30
    expected_ids = [f"KH-FLEURS-{i:03d}" for i in range(1, 31)]
    assert [e.id for e in entries] == expected_ids


def test_csv_jsonl_exact_parity() -> None:
    findings = check_csv_jsonl_parity(DEFAULT_JSONL_PATH, DEFAULT_CSV_PATH)
    assert findings == [], f"Parity findings: {findings}"
    jsonl_entries = load_portfolio_jsonl(DEFAULT_JSONL_PATH)
    csv_entries = load_portfolio_csv(DEFAULT_CSV_PATH)
    assert len(jsonl_entries) == len(csv_entries) == 30


def test_all_wav_files_playable_and_valid() -> None:
    entries = load_portfolio_jsonl(DEFAULT_JSONL_PATH)
    for entry in entries:
        wav_path = PROJECT_ROOT / entry.audio_path
        ok, duration, info = inspect_wav_duration(wav_path)
        assert ok, f"{entry.id} WAV invalid: {info}"
        assert abs(duration - entry.duration_sec) <= 0.15, (
            f"{entry.id} duration mismatch: {duration} vs {entry.duration_sec}"
        )


def test_zero_integrity_errors() -> None:
    entries = load_portfolio_jsonl(DEFAULT_JSONL_PATH)
    findings = audit_portfolio(
        entries,
        project_root=PROJECT_ROOT,
        jsonl_path=DEFAULT_JSONL_PATH,
        csv_path=DEFAULT_CSV_PATH,
    )
    errors = [f for f in findings if f.severity == "error"]
    assert errors == [], f"Unexpected integrity errors: {errors}"


def test_category_and_speaker_diversity() -> None:
    entries = load_portfolio_jsonl(DEFAULT_JSONL_PATH)
    summary = compute_summary(entries)
    for cat in VALID_CATEGORIES:
        assert summary.category_counts[cat] >= 1, f"Category '{cat}' has zero entries"
    assert summary.gender_counts.get("male", 0) >= 5, "Expected at least 5 male clips"
    assert summary.gender_counts.get("female", 0) >= 5, "Expected at least 5 female clips"
    assert summary.audio_needed_count >= 5, "Expected on-demand audio disambiguation cases"


def test_report_synced_with_dataset() -> None:
    entries = load_portfolio_jsonl(DEFAULT_JSONL_PATH)
    summary = compute_summary(entries)
    report_text = (PROJECT_ROOT / "QA_AUDIT_REPORT.md").read_text(encoding="utf-8")
    assert f"{summary.total_entries}" in report_text
    assert f"{summary.total_duration_sec:.1f}" in report_text or f"{summary.total_duration_sec:.2f}" in report_text
    assert "google/fleurs" in report_text
    assert "FLEURS" in report_text
    assert "CC-BY-4.0" in report_text


def test_inline_diff_html_escaping_and_highlighting() -> None:
    diff_html = render_inline_diff_html("សួស្តី <test>", "សួស្តី <Test>។")
    assert "<test>" not in diff_html
    assert "&lt;" in diff_html
    assert "។" in diff_html
    assert "<span" in diff_html
