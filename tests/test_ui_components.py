"""Unit and Streamlit AppTest tests for the clean two-card Khmer QA showcase UI."""

from __future__ import annotations

import base64
import html
import re
import sys
from pathlib import Path

from streamlit.testing.v1 import AppTest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.integrity import DEFAULT_JSONL_PATH, load_portfolio_jsonl  # noqa: E402
from src.schemas import (  # noqa: E402
    CLIP_TITLES,
    RULE_DISPLAY_NAMES,
    VALID_RULE_TAGS,
    format_clip_option,
)
from src.ui_components import (  # noqa: E402
    build_checks_applied_html,
    build_display_highlight_html,
    build_inline_audio_html,
    build_qa_note_html,
    parse_qa_note_points,
)

_HTML_TAG_RE = re.compile(r"<[^>]+>")
_RULE_CODE_RE = re.compile(r"\bR[1-7]\b")


def _strip_tags(markup: str) -> str:
    return html.unescape(_HTML_TAG_RE.sub("", markup))


def test_display_highlight_lossless_roundtrip_all_30_clips() -> None:
    entries = load_portfolio_jsonl(DEFAULT_JSONL_PATH)
    assert len(entries) == 30
    for entry in entries:
        rendered = build_display_highlight_html(
            entry.lexical_transcript, entry.display_text
        )
        assert _strip_tags(rendered) == entry.display_text, (
            f"Lossy highlight rendering on {entry.id}"
        )
        assert "line-through" not in rendered


def test_html_and_xss_escaping_in_ui_builders() -> None:
    malicious_lex = 'សួស្តី <script>alert("x")</script>'
    malicious_disp = 'សួស្តី <Script>alert("x")</Script>។'
    disp_html = build_display_highlight_html(malicious_lex, malicious_disp)
    assert "<script>" not in disp_html.lower()
    assert "&lt;" in disp_html
    assert _strip_tags(disp_html) == malicious_disp

    note_html = build_qa_note_html('Line with <img src=x onerror=alert(1)>.\nSecond line.')
    assert "<img" not in note_html
    assert "&lt;img" in note_html
    assert ">1.<" in note_html
    assert ">2.<" in note_html

    checks_html = build_checks_applied_html(
        ["R1_verbatim"],
        custom_checks=['Check <b>"Khmer"</b> <script>x</script>'],
    )
    assert "<script>" not in checks_html.lower()
    assert "<b>" not in checks_html
    assert "&lt;b&gt;" in checks_html
    assert "Verbatim Preserved" in checks_html


def test_inline_audio_html_embeds_base64_wav_without_download_url() -> None:
    sample_wav = b"RIFF\x24\x00\x00\x00WAVEfmt test-bytes"
    markup = build_inline_audio_html(sample_wav, clip_id='KH-"001"<x>')
    assert 'controlsList="nodownload"' in markup
    assert 'preload="auto"' in markup
    assert "autoplay" not in markup
    assert "/media/" not in markup
    assert 'data-clip="KH-&quot;001&quot;&lt;x&gt;"' in markup

    match = re.search(r'src="data:audio/wav;base64,([A-Za-z0-9+/=]+)"', markup)
    assert match is not None
    assert base64.b64decode(match.group(1)) == sample_wav


def test_khmer_word_edit_uses_soft_indigo_tok_edit_losslessly() -> None:
    lexical = "ភ្នំ ខ្ពស់ ជាង គេ នៅ លើ ពិភពលោក"
    edited = "ភ្នំ ខ្ពស់ បំផុត នៅ លើ ពិភពលោក។"
    rendered = build_display_highlight_html(lexical, edited)
    assert "tok-pill tok-edit" in rendered
    assert 'title="Text edited"' in rendered
    assert "tok-pill tok-punct" in rendered
    assert "line-through" not in rendered
    assert _strip_tags(rendered) == edited


def test_no_rule_shorthand_codes_in_rendered_notes_and_checks() -> None:
    entries = load_portfolio_jsonl(DEFAULT_JSONL_PATH)
    for tag in VALID_RULE_TAGS:
        assert tag in RULE_DISPLAY_NAMES
        assert not _RULE_CODE_RE.search(RULE_DISPLAY_NAMES[tag])

    for entry in entries:
        points = parse_qa_note_points(entry.qa_note)
        assert len(points) >= 2, f"{entry.id} should have multiple clean QA note lines"
        note_text = _strip_tags(build_qa_note_html(entry.qa_note))
        checks_text = _strip_tags(build_checks_applied_html(entry.rule_tags))
        assert not _RULE_CODE_RE.search(note_text), f"Rule code leaked in {entry.id} note"
        assert not _RULE_CODE_RE.search(checks_text), f"Rule code leaked in {entry.id} checks"


def test_clip_titles_are_word_only_with_clip_number_prefix() -> None:
    entries = load_portfolio_jsonl(DEFAULT_JSONL_PATH)
    for idx, entry in enumerate(entries, start=1):
        topic = CLIP_TITLES[entry.id]
        assert not re.search(r"\d", topic), f"Topic title for {entry.id} must not contain digits: {topic}"
        option = format_clip_option(entry.id, idx)
        assert option == f"Clip {idx} · {topic}"


def test_app_initial_empty_state_and_clip_selection() -> None:
    at = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=15)
    at.run()
    assert not at.exception, f"Initial app.py exception: {at.exception}"

    initial_md = "\n".join(m.value for m in at.markdown)
    assert "Khmer Speech Display-Text QA" in initial_md
    assert "30 clips" in initial_md
    assert "No clip selected" in initial_md
    assert "Ready to review" in initial_md
    assert "Google Research FLEURS (km_kh, CC-BY-4.0) · 30 real clips (15 Male / 15 Female)" in initial_md
    assert "Read-only showcase" not in initial_md

    # Select Clip 2 (KH-FLEURS-002) and verify progressive reveal
    assert len(at.selectbox) == 1
    at.selectbox[0].select("KH-FLEURS-002").run()
    assert not at.exception, f"Selected-clip app.py exception: {at.exception}"

    selected_md = "\n".join(m.value for m in at.markdown)
    assert "Clip 2/30 · M · 12s" in selected_md
    assert "No clip selected" not in selected_md
    assert "Ready to review" not in selected_md
    assert "characters" in selected_md
    assert "FLEURS dev #" not in selected_md
    assert "Sentinel" in selected_md
    assert "4,892" in selected_md
    assert "QA Note" in selected_md
    assert "Checks Applied" in selected_md
    assert "Verbatim Preserved" in selected_md
    assert "Audio Verified" in selected_md
    assert not _RULE_CODE_RE.search(_strip_tags(selected_md))

    # Inline Base64 audio player is rendered via st.html (no /media/*.wav URL)
    html_bodies = "\n".join(el.body for el in at.get("html"))
    assert "data:audio/wav;base64," in html_bodies
    assert 'controlsList="nodownload"' in html_bodies
    assert 'data-clip="KH-FLEURS-002"' in html_bodies
    assert "/media/" not in html_bodies


def test_app_interactive_right_card_edit_save_persist_and_reset() -> None:
    entries = load_portfolio_jsonl(DEFAULT_JSONL_PATH)
    clip2 = next(e for e in entries if e.id == "KH-FLEURS-002")

    at = AppTest.from_file(str(PROJECT_ROOT / "app.py"), default_timeout=15)
    at.run()
    assert not at.exception

    # 1. Select Clip 2 and click Edit
    at.selectbox[0].select("KH-FLEURS-002").run()
    assert not at.exception
    at.button(key="btn_edit_clip").click().run()
    assert not at.exception

    edit_md = "\n".join(m.value for m in at.markdown)
    assert "Edit Display Text" in edit_md
    assert "Live Highlight Preview" in edit_md
    assert at.button(key="btn_cancel_edit") is not None
    assert at.button(key="btn_save_edit") is not None

    # 2. Edit display text with a Khmer edit and check automatic live highlight preview
    updated_display = clip2.display_text.replace("។", " បន្ថែម។")
    at.text_area(key="draft_display_text").set_value(updated_display).run()
    assert not at.exception
    preview_md = "\n".join(m.value for m in at.markdown)
    assert "tok-pill tok-edit" in preview_md
    assert "បន្ថែម" in preview_md

    # 3. Add a new QA note via the bottom box + "+ Add"
    custom_note = "Verified elevation figure carefully against the audio."
    at.text_input(key="new_qa_note_input").set_value(custom_note).run()
    at.button(key="btn_add_qa_note").click().run()
    assert not at.exception
    assert at.text_input(key="new_qa_note_input").value == ""

    # 4. Toggle a standard check & add a custom check via the bottom box + "+ Add"
    at.checkbox(key="draft_std_check_R4_dates_times").check().run()
    custom_check = "Speaker Tone Verified"
    at.text_input(key="new_check_input").set_value(custom_check).run()
    at.button(key="btn_add_custom_check").click().run()
    assert not at.exception
    assert at.text_input(key="new_check_input").value == ""

    # 5. Click Save and confirm View Mode reflects all edits + Edited badge
    at.button(key="btn_save_edit").click().run()
    assert not at.exception

    saved_md = "\n".join(m.value for m in at.markdown)
    assert '<span class="edited-badge">Edited</span>' in saved_md
    assert "tok-pill tok-edit" in saved_md
    assert "បន្ថែម" in saved_md
    assert custom_note in saved_md
    assert "Dates &amp; Times" in saved_md
    assert custom_check in saved_md

    # 6. Switch to Clip 1 and back to Clip 2: session edits persist on Clip 2 only
    at.selectbox[0].select("KH-FLEURS-001").run()
    assert not at.exception
    clip1_md = "\n".join(m.value for m in at.markdown)
    assert '<span class="edited-badge">Edited</span>' not in clip1_md

    at.selectbox[0].select("KH-FLEURS-002").run()
    assert not at.exception
    reloaded_md = "\n".join(m.value for m in at.markdown)
    assert '<span class="edited-badge">Edited</span>' in reloaded_md
    assert custom_note in reloaded_md
    assert custom_check in reloaded_md

    # 7. Blank display text validation on Save keeps Edit Mode open safely
    at.button(key="btn_edit_clip").click().run()
    at.text_area(key="draft_display_text").set_value("   ").run()
    at.button(key="btn_save_edit").click().run()
    assert not at.exception
    assert any("cannot be empty" in w.value.lower() for w in at.warning)
    at.button(key="btn_cancel_edit").click().run()
    assert not at.exception

    # 8. Click Reset to restore original baseline clip
    at.button(key="btn_reset_clip").click().run()
    assert not at.exception
    reset_md = "\n".join(m.value for m in at.markdown)
    assert '<span class="edited-badge">Edited</span>' not in reset_md
    assert custom_note not in reset_md
    assert custom_check not in reset_md
    assert "បន្ថែម" not in reset_md


def test_review_local_initial_and_selection_smoke() -> None:
    at = AppTest.from_file(str(PROJECT_ROOT / "review_local.py"), default_timeout=15)
    at.run()
    assert not at.exception, f"Initial review_local.py exception: {at.exception}"

    assert len(at.selectbox) == 1
    at.selectbox[0].select("KH-FLEURS-002").run()
    assert not at.exception, f"Selected-clip review_local.py exception: {at.exception}"
