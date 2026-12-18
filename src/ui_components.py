"""Clean single-screen editorial SaaS UI components for Khmer Speech Display-Text QA.

Design principles (matching the calm floating-card design system):
- Single-screen 50/50 split on a calm #F8FAFC canvas with crisp #FFFFFF cards
- Progressive reveal: empty waiting boxes until the user selects a clip
- Standard browser audio player cleanly integrated in the left card
- Soft pastel formatting highlights on edited spans (zero harsh red strikethrough)
- Numbered plain-English QA notes and 1-per-line ticked quality checks (zero R1-R7 codes)
- Strict html.escape(..., quote=True) sanitization on all rendered text and tooltips
"""

from __future__ import annotations

import base64
import difflib
import html
import re
from typing import Iterable

import streamlit as st

from .schemas import RULE_DISPLAY_NAMES, PortfolioEntry

# Lossless tokenizer: concatenation of all matches ALWAYS equals the input string.
_TOKEN_RE = re.compile(
    r"\s+"
    r"|[A-Za-z0-9]+(?:[.,'\-][A-Za-z0-9]+)*"
    r"|[។៕៖ៗ?!()“”\"«»,]"
    r"|[^\sA-Za-z0-9។៕៖ៗ?!()“”\"«»,]+"
)
_PUNCT_ONLY_RE = re.compile(r"^[។៕៖ៗ?!()“”\"«»,]+$")
_HAS_DIGIT_RE = re.compile(r"\d")
_HAS_LATIN_RE = re.compile(r"[A-Za-z]")


def inject_styles() -> None:
    """Inject calm single-screen editorial CSS matching the floating two-card system."""
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+Khmer:wght@400;500;600;700&display=swap');

        /* Hide default Streamlit chrome for a calm editorial layout */
        #MainMenu { visibility: hidden; }
        footer { visibility: hidden; }
        header[data-testid="stHeader"] {
            background: transparent;
            height: 2.25rem;
        }
        div[data-testid="stDecoration"] { display: none; }

        .stApp {
            background-color: #F8FAFC;
            color: #0F172A;
            font-family: "Noto Sans Khmer", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
        }

        .block-container {
            max-width: 1120px;
            padding-top: 1.4rem !important;
            padding-bottom: 1.5rem !important;
            padding-left: 2rem !important;
            padding-right: 2rem !important;
        }

        /* Crisp Header */
        .app-header {
            margin-bottom: 1.25rem;
        }
        .app-title {
            font-size: 1.85rem;
            font-weight: 700;
            letter-spacing: -0.025em;
            color: #0F172A;
            margin: 0 0 0.25rem 0;
            line-height: 1.2;
        }
        .app-subtitle {
            font-size: 0.98rem;
            color: #64748B;
            margin: 0;
            line-height: 1.45;
        }

        /* Strictly Equal-Width & Equal-Height Left & Right Floating Cards */
        div[data-testid="stHorizontalBlock"]:has(.st-key-left_card) {
            align-items: stretch !important;
        }
        div[data-testid="stHorizontalBlock"]:has(.st-key-left_card) > div[data-testid="stColumn"] {
            display: flex !important;
            flex-direction: column !important;
        }
        div[data-testid="stHorizontalBlock"]:has(.st-key-left_card) > div[data-testid="stColumn"] > div[data-testid="stVerticalBlock"],
        div[data-testid="stHorizontalBlock"]:has(.st-key-left_card) > div[data-testid="stColumn"] > div[data-testid="stVerticalBlock"] > div {
            flex: 1 1 auto !important;
            display: flex !important;
            flex-direction: column !important;
            height: 100% !important;
        }
        .st-key-left_card,
        .st-key-right_card {
            background-color: #FFFFFF !important;
            border: 1px solid #E5E7EB !important;
            border-radius: 14px !important;
            padding: 1.35rem 1.45rem !important;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04), 0 1px 2px rgba(15, 23, 42, 0.02) !important;
            flex: 1 1 auto !important;
            display: flex !important;
            flex-direction: column !important;
            min-height: 472px !important;
            height: 100% !important;
            box-sizing: border-box !important;
        }
        .st-key-left_card > div[data-testid="stVerticalBlock"],
        .st-key-left_card > div > div[data-testid="stVerticalBlock"],
        .st-key-right_card > div[data-testid="stVerticalBlock"],
        .st-key-right_card > div > div[data-testid="stVerticalBlock"] {
            flex: 1 1 auto !important;
            display: flex !important;
            flex-direction: column !important;
            height: 100% !important;
        }

        /* Keep calm empty-state boxes stretched evenly inside both cards */
        .st-key-left_card div[data-testid="stElementContainer"]:has(.empty-result-box),
        .st-key-left_card div[data-testid="stMarkdownContainer"]:has(.empty-result-box),
        .st-key-right_card div[data-testid="stElementContainer"]:has(.empty-result-box),
        .st-key-right_card div[data-testid="stMarkdownContainer"]:has(.empty-result-box) {
            flex: 1 1 auto !important;
            display: flex !important;
            flex-direction: column !important;
        }

        /* Card Heading Row (Title left, Counter right) */
        .card-header-row {
            display: flex;
            align-items: baseline;
            justify-content: space-between;
            gap: 0.75rem;
            margin: 0 0 0.85rem 0;
        }
        .card-heading {
            font-size: 1.05rem;
            font-weight: 600;
            color: #0F172A;
            margin: 0;
            letter-spacing: -0.01em;
        }
        .card-counter {
            font-size: 0.84rem;
            font-weight: 500;
            color: #64748B;
            font-variant-numeric: tabular-nums;
            white-space: nowrap;
        }

        /* Clean Selectbox Picker */
        div[data-testid="stSelectbox"] > div > div {
            background-color: #FFFFFF !important;
            border: 1px solid #CBD5E1 !important;
            border-radius: 10px !important;
            color: #0F172A !important;
            transition: border-color 0.15s ease, box-shadow 0.15s ease;
        }
        div[data-testid="stSelectbox"] > div > div:focus-within {
            border-color: #2563EB !important;
            box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.12) !important;
        }

        /* Clean Textarea & Text Input styling */
        div[data-testid="stTextArea"] textarea {
            background-color: #FFFFFF !important;
            border: 1px solid #CBD5E1 !important;
            border-radius: 10px !important;
            color: #0F172A !important;
            font-family: "Noto Sans Khmer", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif !important;
            font-size: 0.98rem !important;
            line-height: 1.65 !important;
            padding: 0.75rem 0.9rem !important;
        }
        div[data-testid="stTextArea"] textarea:focus {
            border-color: #2563EB !important;
            box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.12) !important;
            outline: none !important;
        }
        div[data-testid="stTextInput"] div[data-baseweb="input"] {
            background-color: #FFFFFF !important;
            border: 1px solid #CBD5E1 !important;
            border-radius: 10px !important;
            transition: border-color 0.15s ease, box-shadow 0.15s ease;
        }
        div[data-testid="stTextInput"] div[data-baseweb="input"]:focus-within {
            border-color: #2563EB !important;
            box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.12) !important;
        }
        div[data-testid="stTextInput"] div[data-baseweb="base-input"] {
            background-color: transparent !important;
        }
        div[data-testid="stTextInput"] input {
            color: #0F172A !important;
            font-family: "Noto Sans Khmer", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif !important;
            font-size: 0.9rem !important;
            padding: 0.4rem 0.68rem !important;
        }
        div[data-testid="InputInstructions"] {
            display: none !important;
        }

        /* Standard browser audio player cleanly seated inside the Left Card */
        div[data-testid="stAudio"],
        .inline-audio-wrap {
            margin: 0.15rem 0 0.55rem 0 !important;
        }
        div[data-testid="stAudio"] audio,
        .inline-audio-wrap audio {
            width: 100% !important;
            display: block !important;
            border-radius: 10px !important;
        }

        /* Calm Empty Waiting Boxes (Shown before selecting a clip) */
        .empty-result-box {
            flex: 1 1 auto;
            min-height: 336px;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            text-align: center;
            padding: 2rem 1.5rem;
            border: 1px dashed #E2E8F0;
            border-radius: 12px;
            background-color: #FAFCFF;
        }
        .empty-result-icon {
            width: 44px;
            height: 44px;
            border-radius: 12px;
            background-color: #EFF6FF;
            color: #2563EB;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 1.3rem;
            margin-bottom: 0.85rem;
        }
        .empty-result-title {
            font-size: 0.98rem;
            font-weight: 600;
            color: #334155;
            margin: 0 0 0.3rem 0;
        }
        .empty-result-hint {
            font-size: 0.88rem;
            color: #64748B;
            max-width: 280px;
            line-height: 1.5;
            margin: 0;
        }

        /* Section Subheadings */
        .section-title {
            font-size: 0.78rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.045em;
            color: #64748B;
            margin: 0.35rem 0 0.45rem 0;
        }

        /* Raw Transcript & Audited Display Text Boxes */
        .transcript-box,
        .display-box {
            background-color: #F8FAFC;
            border: 1px solid #E2E8F0;
            border-radius: 10px;
            padding: 0.9rem 1rem;
            font-family: "Noto Sans Khmer", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
            font-size: 1.02rem;
            line-height: 1.95;
            color: #0F172A;
            word-wrap: break-word;
            white-space: pre-wrap;
        }
        .transcript-box {
            color: #334155;
            margin-bottom: 0.45rem;
        }
        .display-box {
            margin-bottom: 1.05rem;
        }

        .text-meta {
            font-size: 0.82rem;
            color: #64748B;
            margin: 0 0 0.25rem 0.1rem;
            font-variant-numeric: tabular-nums;
        }

        /* Soft Editorial Highlight Pills for Formatted Spans */
        .tok-pill {
            display: inline;
            padding: 0.1rem 0.34rem;
            border-radius: 6px;
            border-width: 1px;
            border-style: solid;
            box-decoration-break: clone;
            -webkit-box-decoration-break: clone;
            font-weight: 500;
            cursor: default;
            transition: filter 0.12s ease;
        }
        .tok-pill:hover {
            filter: brightness(0.96);
        }
        .tok-punct {
            background-color: #EFF6FF;
            border-color: #BFDBFE;
            color: #1D4ED8;
        }
        .tok-num {
            background-color: #FEF3C7;
            border-color: #FDE68A;
            color: #92400E;
        }
        .tok-entity {
            background-color: #ECFDF5;
            border-color: #A7F3D0;
            color: #065F46;
        }
        .tok-edit {
            background-color: #EEF2FF;
            border-color: #C7D2FE;
            color: #3730A3;
        }
        .preview-box {
            margin-bottom: 0.85rem;
        }
        .edited-badge {
            display: inline-flex;
            align-items: center;
            padding: 0.08rem 0.48rem;
            margin-left: 0.48rem;
            border-radius: 999px;
            background-color: #EEF2FF;
            border: 1px solid #C7D2FE;
            color: #3730A3;
            font-size: 0.73rem;
            font-weight: 600;
            vertical-align: middle;
            line-height: 1.35;
        }
        .qa-note-empty {
            font-size: 0.88rem;
            color: #94A3B8;
            font-style: italic;
            margin: 0 0 0.85rem 0;
        }
        .qa-edit-num {
            font-size: 0.88rem;
            font-weight: 600;
            color: #64748B;
            font-variant-numeric: tabular-nums;
            text-align: right;
            margin: 0;
            padding-top: 0.08rem;
        }

        /* Numbered QA Note List (1 point per line) */
        .qa-note-list {
            display: flex;
            flex-direction: column;
            gap: 0.36rem;
            margin: 0 0 1.05rem 0;
            padding: 0;
        }
        .qa-note-item {
            display: flex;
            align-items: baseline;
            gap: 0.48rem;
            font-size: 0.91rem;
            line-height: 1.52;
            color: #334155;
        }
        .qa-note-num {
            font-weight: 600;
            color: #64748B;
            font-variant-numeric: tabular-nums;
            min-width: 1.25rem;
            flex-shrink: 0;
        }
        .qa-note-text {
            flex: 1 1 auto;
        }

        /* Vertical Checks Applied List (1 tick box + full-word label per line) */
        .checks-list {
            display: flex;
            flex-direction: column;
            gap: 0.42rem;
            margin: 0;
            padding: 0;
        }
        .check-item {
            display: flex;
            align-items: center;
            gap: 0.55rem;
            font-size: 0.9rem;
            font-weight: 500;
            color: #1E293B;
            line-height: 1.35;
        }
        .check-box {
            width: 18px;
            height: 18px;
            border-radius: 5px;
            background-color: #EFF6FF;
            border: 1px solid #93C5FD;
            color: #2563EB;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-size: 0.72rem;
            font-weight: 700;
            flex-shrink: 0;
            line-height: 1;
        }

        /* Button styling */
        div[data-testid="stButton"] button,
        div[data-testid="stFormSubmitButton"] button {
            border-radius: 10px !important;
            font-weight: 600 !important;
            font-size: 0.92rem !important;
            padding: 0.5rem 0.85rem !important;
            transition: all 0.15s ease !important;
        }
        div[data-testid="stButton"] button[kind="secondary"] {
            background-color: #FFFFFF !important;
            border: 1px solid #CBD5E1 !important;
            color: #334155 !important;
        }
        div[data-testid="stButton"] button[kind="secondary"]:hover {
            background-color: #F8FAFC !important;
            border-color: #94A3B8 !important;
            color: #0F172A !important;
        }
        div[data-testid="stButton"] button[kind="primary"],
        div[data-testid="stFormSubmitButton"] button[kind="primary"] {
            background-color: #2563EB !important;
            border: 1px solid #2563EB !important;
            color: #FFFFFF !important;
        }
        div[data-testid="stButton"] button[kind="primary"]:hover,
        div[data-testid="stFormSubmitButton"] button[kind="primary"]:hover {
            background-color: #1D4ED8 !important;
            border-color: #1D4ED8 !important;
        }

        /* Compact Right-Card Header Action Row (Edit / Cancel / Save / Reset) */
        .st-key-right_card_header {
            margin-bottom: 0.35rem !important;
        }
        .st-key-right_card_header div[data-testid="stHorizontalBlock"] {
            align-items: center !important;
        }
        .st-key-right_card_header div[data-testid="stButton"] button {
            border-radius: 8px !important;
            font-size: 0.82rem !important;
            padding: 0.26rem 0.65rem !important;
            min-height: 31px !important;
            white-space: nowrap !important;
        }

        /* Compact Inline Edit Rows (QA Note items, + Add rows, Custom Check rows) */
        .st-key-qa_note_rows div[data-testid="stHorizontalBlock"],
        .st-key-add_note_row div[data-testid="stHorizontalBlock"],
        .st-key-custom_check_rows div[data-testid="stHorizontalBlock"],
        .st-key-add_check_row div[data-testid="stHorizontalBlock"] {
            align-items: center !important;
        }
        .st-key-qa_note_rows > div[data-testid="stVerticalBlock"],
        .st-key-custom_check_rows > div[data-testid="stVerticalBlock"],
        .st-key-checks_editor > div[data-testid="stVerticalBlock"] {
            gap: 0.38rem !important;
        }
        .st-key-qa_note_rows div[data-testid="stButton"] button,
        .st-key-custom_check_rows div[data-testid="stButton"] button {
            border-radius: 8px !important;
            font-size: 0.84rem !important;
            padding: 0.22rem 0.45rem !important;
            min-height: 34px !important;
            color: #64748B !important;
        }
        .st-key-qa_note_rows div[data-testid="stButton"] button:hover,
        .st-key-custom_check_rows div[data-testid="stButton"] button:hover {
            background-color: #FEF2F2 !important;
            border-color: #FECACA !important;
            color: #B91C1C !important;
        }
        .st-key-add_note_row div[data-testid="stButton"] button,
        .st-key-add_check_row div[data-testid="stButton"] button {
            border-radius: 9px !important;
            font-size: 0.84rem !important;
            padding: 0.32rem 0.65rem !important;
            min-height: 38px !important;
            white-space: nowrap !important;
        }
        .st-key-checks_editor div[data-testid="stCheckbox"] label p {
            font-size: 0.9rem !important;
            font-weight: 500 !important;
            color: #1E293B !important;
        }

        /* Quiet 1-line Attribution Footer */
        .app-footer {
            margin-top: 1.15rem;
            font-size: 0.82rem;
            color: #64748B;
            line-height: 1.45;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_app_header(title: str, subtitle: str) -> None:
    """Render the crisp editorial title and subtitle."""
    st.markdown(
        f"""
        <div class="app-header">
            <h1 class="app-title">{html.escape(title)}</h1>
            <p class="app-subtitle">{html.escape(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_card_header(title: str, right_meta: str = "") -> None:
    """Render a card heading with an optional right-aligned counter."""
    meta_html = (
        f'<span class="card-counter">{html.escape(right_meta)}</span>'
        if right_meta
        else ""
    )
    st.markdown(
        f"""
        <div class="card-header-row">
            <p class="card-heading">{html.escape(title)}</p>
            {meta_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_empty_left_card() -> None:
    """Render the calm waiting state inside the Left Card before a clip is selected."""
    st.markdown(
        """
        <div class="empty-result-box">
            <div class="empty-result-icon">🎧</div>
            <p class="empty-result-title">No clip selected</p>
            <p class="empty-result-hint">
                Choose a clip above to listen and view the raw transcript.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_empty_right_card() -> None:
    """Render the calm waiting state inside the Right Card before a clip is selected."""
    st.markdown(
        """
        <div class="empty-result-box">
            <div class="empty-result-icon">✨</div>
            <p class="empty-result-title">Ready to review</p>
            <p class="empty-result-hint">
                Pick a clip on the left to listen and see the audited display text.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def build_inline_audio_html(
    audio_bytes: bytes,
    clip_id: str,
    *,
    autoplay: bool = False,
) -> str:
    """Build a DOMPurify-safe inline HTML5 audio player using a Base64 WAV data URI.

    Avoids serving `/media/*.wav` HTTP URLs so Windows download managers (IDM/FDM) and
    browser extensions cannot hijack playback into a download popup, while keeping the
    standard native browser audio controls (`controlsList="nodownload"`).
    """
    encoded = base64.b64encode(audio_bytes).decode("ascii")
    safe_clip_id = html.escape(clip_id, quote=True)
    autoplay_attr = " autoplay" if autoplay else ""
    return (
        f'<div class="inline-audio-wrap" data-clip="{safe_clip_id}">'
        f'<audio controls controlsList="nodownload" preload="auto"{autoplay_attr} '
        f'src="data:audio/wav;base64,{encoded}">'
        "Your browser does not support inline audio playback."
        "</audio>"
        "</div>"
    )


def render_inline_audio_player(
    audio_bytes: bytes,
    clip_id: str,
    *,
    autoplay: bool = False,
) -> None:
    """Render the standard browser audio player inline with zero download popups."""
    st.html(build_inline_audio_html(audio_bytes, clip_id, autoplay=autoplay))


def render_raw_transcript(lexical_text: str) -> None:
    """Render the raw unformatted lexical transcript and its character count."""
    safe_text = html.escape(lexical_text, quote=True)
    n_chars = len(lexical_text)
    unit = "character" if n_chars == 1 else "characters"
    st.markdown(
        f'<div class="section-title">Raw Lexical Transcript</div>'
        f'<div class="transcript-box">{safe_text}</div>'
        f'<p class="text-meta">{n_chars} {unit}</p>',
        unsafe_allow_html=True,
    )


def build_display_highlight_html(
    lexical: str,
    display: str,
    extra_box_class: str = "",
) -> str:
    """Render audited Khmer display text with soft pastel highlights on edited spans.

    - Preserves 100% of display text characters losslessly (zero deleted text or strikethrough).
    - Highlights token-level formatting edits (punctuation, formatted numerals, capitalized
      English terms, and edited Khmer words) in soft pastel pills with plain-English tooltips.
    - Strictly escapes all text and tooltip attributes with html.escape(..., quote=True).
    """
    clean_lexical = lexical.replace("\u200b", "")
    matcher = difflib.SequenceMatcher(a=clean_lexical, b=display, autojunk=False)
    changed = [False] * len(display)
    for tag, _i1, _i2, j1, j2 in matcher.get_opcodes():
        if tag in ("insert", "replace"):
            for idx in range(j1, j2):
                changed[idx] = True

    parts: list[str] = []
    for match in _TOKEN_RE.finditer(display):
        tok = match.group(0)
        start, end = match.span()
        escaped_tok = html.escape(tok, quote=True)

        if tok.isspace() or not any(changed[start:end]):
            parts.append(escaped_tok)
            continue

        if _PUNCT_ONLY_RE.match(tok):
            cls = "tok-pill tok-punct"
            tooltip = "Punctuation restored"
        elif _HAS_DIGIT_RE.search(tok):
            cls = "tok-pill tok-num"
            tooltip = "Number formatted"
        elif _HAS_LATIN_RE.search(tok):
            cls = "tok-pill tok-entity"
            tooltip = "Capitalization updated"
        else:
            cls = "tok-pill tok-edit"
            tooltip = "Text edited"

        safe_tip = html.escape(tooltip, quote=True)
        parts.append(f'<span class="{cls}" title="{safe_tip}">{escaped_tok}</span>')

    box_cls = "display-box"
    if extra_box_class.strip():
        box_cls = f"{box_cls} {html.escape(extra_box_class.strip(), quote=True)}"
    return f'<div class="{box_cls}">{"".join(parts)}</div>'


def parse_qa_note_points(qa_note: str) -> list[str]:
    """Split a QA note into clean individual points (one per non-empty line)."""
    points = [line.strip() for line in qa_note.splitlines() if line.strip()]
    if points:
        return points
    cleaned = qa_note.strip()
    return [cleaned] if cleaned else []


def build_qa_note_html(qa_note: str | Iterable[str]) -> str:
    """Build strictly escaped HTML for the numbered QA NOTE section (1 point per line)."""
    if isinstance(qa_note, str):
        points = parse_qa_note_points(qa_note)
    else:
        points = [str(item).strip() for item in qa_note if str(item).strip()]

    if not points:
        return (
            '<div class="section-title">QA Note</div>'
            '<p class="qa-note-empty">No QA notes recorded.</p>'
        )

    rows: list[str] = []
    for idx, point in enumerate(points, start=1):
        safe_point = html.escape(point, quote=True)
        rows.append(
            '<div class="qa-note-item">'
            f'<span class="qa-note-num">{idx}.</span>'
            f'<span class="qa-note-text">{safe_point}</span>'
            "</div>"
        )
    return (
        '<div class="section-title">QA Note</div>'
        f'<div class="qa-note-list">{"".join(rows)}</div>'
    )


def build_checks_applied_html(
    rule_tags: Iterable[str],
    custom_checks: Iterable[str] = (),
) -> str:
    """Build strictly escaped HTML for CHECKS APPLIED (1 tick box + full-word label per line)."""
    labels: list[str] = []
    seen_lower: set[str] = set()
    for tag in rule_tags:
        label = RULE_DISPLAY_NAMES.get(tag, tag).strip()
        if label and label.lower() not in seen_lower:
            labels.append(label)
            seen_lower.add(label.lower())
    for custom in custom_checks:
        label = str(custom).strip()
        if label and label.lower() not in seen_lower:
            labels.append(label)
            seen_lower.add(label.lower())

    if not labels:
        return (
            '<div class="section-title">Checks Applied</div>'
            '<p class="qa-note-empty">No checks selected.</p>'
        )

    rows: list[str] = []
    for label in labels:
        safe_label = html.escape(label, quote=True)
        rows.append(
            '<div class="check-item">'
            '<span class="check-box" aria-hidden="true">&#10003;</span>'
            f"<span>{safe_label}</span>"
            "</div>"
        )
    return (
        '<div class="section-title">Checks Applied</div>'
        f'<div class="checks-list">{"".join(rows)}</div>'
    )


def render_audited_display_content(
    lexical_text: str,
    display_text: str,
    qa_note: str | Iterable[str],
    rule_tags: Iterable[str],
    custom_checks: Iterable[str] = (),
) -> None:
    """Render the complete Right Card View-Mode content (baseline or session-edited)."""
    st.markdown(
        build_display_highlight_html(lexical_text, display_text)
        + build_qa_note_html(qa_note)
        + build_checks_applied_html(rule_tags, custom_checks=custom_checks),
        unsafe_allow_html=True,
    )


def render_live_highlight_preview(lexical_text: str, display_text: str) -> None:
    """Render the automatic live highlight preview inside Edit Mode."""
    if not display_text.strip():
        preview_html = (
            '<div class="display-box preview-box">'
            '<span style="color:#94A3B8;font-style:italic;">'
            "Type display text above to preview highlights."
            "</span></div>"
        )
    else:
        preview_html = build_display_highlight_html(
            lexical_text, display_text, extra_box_class="preview-box"
        )
    st.markdown(
        '<div class="section-title">Live Highlight Preview</div>' + preview_html,
        unsafe_allow_html=True,
    )


def render_audited_display_card(entry: PortfolioEntry) -> None:
    """Render the complete Right Card content for a baseline PortfolioEntry."""
    render_audited_display_content(
        lexical_text=entry.lexical_transcript,
        display_text=entry.display_text,
        qa_note=entry.qa_note,
        rule_tags=entry.rule_tags,
    )


def render_footer(entries: list[PortfolioEntry]) -> None:
    """Render the quiet single-line Google FLEURS attribution footer."""
    total = len(entries)
    male_n = sum(1 for e in entries if e.speaker_gender == "male")
    female_n = sum(1 for e in entries if e.speaker_gender == "female")
    st.markdown(
        f'<p class="app-footer">'
        f"Google Research FLEURS (km_kh, CC-BY-4.0) · "
        f"{total} real clips ({male_n} Male / {female_n} Female)"
        f"</p>",
        unsafe_allow_html=True,
    )
