"""Local-only Native Khmer QA Review Workbench.

Run locally with:
    streamlit run review_local.py

Lets a native Khmer speaker review all 30 pre-audited clips using the same clean
two-card layout, play any clip on demand, refine display text or QA notes, and
save directly to both JSONL and CSV in exact parity.
"""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.integrity import (  # noqa: E402
    DEFAULT_CSV_PATH,
    DEFAULT_JSONL_PATH,
    check_entry_hygiene,
    load_portfolio_jsonl,
    save_portfolio_csv,
    save_portfolio_jsonl,
)
from src.schemas import (  # noqa: E402
    RULE_DISPLAY_NAMES,
    VALID_RULE_TAGS,
    PortfolioEntry,
    format_clip_option,
)
from src.ui_components import (  # noqa: E402
    build_display_highlight_html,
    build_inline_audio_html,
    inject_styles,
    render_app_header,
    render_card_header,
    render_empty_left_card,
    render_empty_right_card,
    render_footer,
    render_raw_transcript,
)


@st.cache_data(show_spinner=False)
def _load_audio_player_html(rel_audio_path: str, clip_id: str) -> str | None:
    wav_path = PROJECT_ROOT / rel_audio_path
    if not wav_path.exists():
        return None
    return build_inline_audio_html(wav_path.read_bytes(), clip_id=clip_id)


def main() -> None:
    st.set_page_config(
        page_title="Local Native Khmer QA Review",
        page_icon="🎧",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    inject_styles()

    if not DEFAULT_JSONL_PATH.exists():
        st.error(
            "Dataset not found. Run `scripts/fetch_fleurs_sample.py` and "
            "`scripts/build_portfolio.py` first."
        )
        st.stop()

    entries = load_portfolio_jsonl(DEFAULT_JSONL_PATH)
    total_clips = len(entries)
    verified_count = sum(1 for e in entries if e.review_status == "native_verified")
    entry_index_by_id = {entry.id: idx for idx, entry in enumerate(entries)}

    render_app_header(
        title="Native Khmer QA Review",
        subtitle=(
            f"Local review desk ({verified_count}/{total_clips} native verified). "
            "Saving updates both JSONL and CSV in lockstep."
        ),
    )

    def _format_review_option(eid: str) -> str:
        idx = entry_index_by_id[eid]
        entry = entries[idx]
        prefix = format_clip_option(eid, idx + 1)
        badge = "Verified" if entry.review_status == "native_verified" else "Draft"
        return f"{prefix} · {badge}"

    selected_id = st.session_state.get("review_clip_id")
    if selected_id not in entry_index_by_id:
        selected_id = None

    selected_idx = entry_index_by_id[selected_id] if selected_id is not None else None
    selected_entry = entries[selected_idx] if selected_idx is not None else None

    if selected_entry is not None and selected_idx is not None:
        gender_short = {"male": "M", "female": "F"}.get(
            selected_entry.speaker_gender, selected_entry.speaker_gender[:1].upper()
        )
        left_counter = (
            f"Clip {selected_idx + 1}/{total_clips} · {gender_short} · "
            f"{max(1, round(selected_entry.duration_sec))}s"
        )
    else:
        left_counter = f"{verified_count}/{total_clips} verified"

    col_left, col_right = st.columns([1, 1], gap="large")

    # ── Left Card: Audio & Raw Transcript ───────────────────────────────────
    with col_left:
        with st.container(border=True, key="left_card"):
            render_card_header("Audio & Raw Transcript", right_meta=left_counter)

            picked_id = st.selectbox(
                label="Select clip to review",
                options=[entry.id for entry in entries],
                index=None,
                placeholder="Select a clip...",
                format_func=_format_review_option,
                key="review_clip_id",
                label_visibility="collapsed",
            )

            if picked_id is None or picked_id not in entry_index_by_id:
                render_empty_left_card()
            else:
                active_entry = entries[entry_index_by_id[picked_id]]
                audio_html = _load_audio_player_html(
                    active_entry.audio_path, active_entry.id
                )
                if audio_html is not None:
                    st.html(audio_html)
                else:
                    st.warning("Audio clip unavailable.")
                render_raw_transcript(active_entry.lexical_transcript)

    # ── Right Card: Editable Display Text & QA Notes ────────────────────────
    with col_right:
        with st.container(border=True, key="right_card"):
            status_meta = ""
            if picked_id is not None and picked_id in entry_index_by_id:
                cur_status = entries[entry_index_by_id[picked_id]].review_status
                status_meta = (
                    "Native Verified" if cur_status == "native_verified" else "Pre-Audited"
                )
            render_card_header("Audited Display Text", right_meta=status_meta)

            if picked_id is None or picked_id not in entry_index_by_id:
                render_empty_right_card()
            else:
                entry_idx = entry_index_by_id[picked_id]
                entry = entries[entry_idx]

                with st.form(key=f"review_form_{entry.id}"):
                    new_display = st.text_area(
                        "Audited Display Text",
                        value=entry.display_text,
                        height=110,
                    )
                    new_qa_note = st.text_area(
                        "QA Note (one plain-English point per line)",
                        value=entry.qa_note,
                        height=105,
                    )
                    new_rule_tags = st.multiselect(
                        "Checks Applied",
                        options=list(VALID_RULE_TAGS),
                        default=entry.rule_tags,
                        format_func=lambda t: RULE_DISPLAY_NAMES[t],
                    )
                    new_audio_needed = st.checkbox(
                        "Audio Verified",
                        value=entry.audio_needed,
                    )

                    st.markdown(
                        '<div class="section-title">Formatted Preview</div>'
                        + build_display_highlight_html(
                            entry.lexical_transcript, new_display
                        ),
                        unsafe_allow_html=True,
                    )

                    btn_col1, btn_col2 = st.columns(2, gap="small")
                    approve_clicked = btn_col1.form_submit_button(
                        "Save & Mark Verified",
                        type="primary",
                        width="stretch",
                    )
                    save_draft_clicked = btn_col2.form_submit_button(
                        "Save Draft",
                        width="stretch",
                    )

                if approve_clicked or save_draft_clicked:
                    tags_adjusted = list(new_rule_tags)
                    if "R1_verbatim" not in tags_adjusted:
                        tags_adjusted.insert(0, "R1_verbatim")
                    if new_audio_needed and "R7_audio_disambig" not in tags_adjusted:
                        tags_adjusted.append("R7_audio_disambig")
                    if not new_audio_needed and "R7_audio_disambig" in tags_adjusted:
                        tags_adjusted.remove("R7_audio_disambig")

                    target_status = "native_verified" if approve_clicked else "pre_audited"
                    try:
                        updated = PortfolioEntry.model_validate(
                            {
                                **entry.model_dump(),
                                "display_text": new_display.strip(),
                                "audio_needed": new_audio_needed,
                                "rule_tags": tags_adjusted,
                                "qa_note": new_qa_note.strip(),
                                "review_status": target_status,
                            }
                        )
                    except Exception as exc:
                        st.error(f"Validation error: {exc}")
                        st.stop()

                    findings = check_entry_hygiene(updated, project_root=PROJECT_ROOT)
                    errors = [f for f in findings if f.severity == "error"]
                    if errors:
                        for err in errors:
                            st.error(err.message)
                    else:
                        entries[entry_idx] = updated
                        save_portfolio_jsonl(entries, DEFAULT_JSONL_PATH)
                        save_portfolio_csv(entries, DEFAULT_CSV_PATH)
                        st.success(
                            f"Saved {format_clip_option(updated.id, entry_idx + 1)} to JSONL and CSV."
                        )
                        st.rerun()

    render_footer(entries)


if __name__ == "__main__":
    main()
