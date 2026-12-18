"""Khmer Speech Display-Text QA — Clean Single-Screen Interactive Portfolio Showcase.

Pairs 30 real Cambodian human speech clips (Google Research FLEURS, km_kh, CC-BY-4.0)
with unformatted lexical ASR transcripts and human-audited Khmer display text.
Reviewers can click Edit on the Right Card to test display-text changes (with automatic
soft formatting highlights), edit or add QA notes, toggle or add checks, and Save or Reset
within the live session without mutating the verified baseline dataset on disk.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.integrity import DEFAULT_JSONL_PATH, load_portfolio_jsonl  # noqa: E402
from src.schemas import (  # noqa: E402
    RULE_DISPLAY_NAMES,
    VALID_RULE_TAGS,
    PortfolioEntry,
    format_clip_option,
)
from src.ui_components import (  # noqa: E402
    build_inline_audio_html,
    inject_styles,
    parse_qa_note_points,
    render_app_header,
    render_audited_display_content,
    render_card_header,
    render_empty_left_card,
    render_empty_right_card,
    render_footer,
    render_live_highlight_preview,
    render_raw_transcript,
)

_STANDARD_CHECK_BY_LOWER: dict[str, str] = {
    label.lower(): tag for tag, label in RULE_DISPLAY_NAMES.items()
}


@st.cache_data(show_spinner=False)
def _load_entries() -> list[PortfolioEntry]:
    return load_portfolio_jsonl(DEFAULT_JSONL_PATH)


@st.cache_data(show_spinner=False)
def _load_audio_player_html(rel_audio_path: str, clip_id: str) -> str | None:
    wav_path = PROJECT_ROOT / rel_audio_path
    if not wav_path.exists():
        return None
    return build_inline_audio_html(wav_path.read_bytes(), clip_id=clip_id)


def _format_clip_counter(
    selected_entry: PortfolioEntry | None,
    clip_number: int | None,
    total_clips: int,
) -> str:
    if selected_entry is None or clip_number is None:
        unit = "clip" if total_clips == 1 else "clips"
        return f"{total_clips} {unit}"
    gender_short = {"male": "M", "female": "F"}.get(
        selected_entry.speaker_gender, selected_entry.speaker_gender[:1].upper()
    )
    secs = max(1, round(selected_entry.duration_sec))
    return f"Clip {clip_number}/{total_clips} · {gender_short} · {secs}s"


def _next_uid() -> int:
    seq = int(st.session_state.get("draft_uid_seq", 0)) + 1
    st.session_state["draft_uid_seq"] = seq
    return seq


def _baseline_clip_data(entry: PortfolioEntry) -> dict[str, Any]:
    return {
        "display_text": entry.display_text,
        "qa_notes": parse_qa_note_points(entry.qa_note),
        "rule_tags": list(entry.rule_tags),
        "custom_checks": [],
    }


def _get_active_clip_data(entry: PortfolioEntry) -> tuple[dict[str, Any], bool]:
    edits: dict[str, dict[str, Any]] = st.session_state.get("clip_edits", {})
    if entry.id in edits:
        return edits[entry.id], True
    return _baseline_clip_data(entry), False


def _clear_edit_draft() -> None:
    """Exit Edit Mode and remove temporary draft keys cleanly."""
    for item in st.session_state.get("draft_qa_notes", []):
        st.session_state.pop(f"qa_note_item_{item['uid']}", None)
    for item in st.session_state.get("draft_custom_checks", []):
        st.session_state.pop(f"custom_check_item_{item['uid']}", None)
    for tag in VALID_RULE_TAGS:
        st.session_state.pop(f"draft_std_check_{tag}", None)
    for key in (
        "editing_clip_id",
        "draft_display_text",
        "draft_qa_notes",
        "draft_custom_checks",
        "new_qa_note_input",
        "new_check_input",
        "edit_error_msg",
    ):
        st.session_state.pop(key, None)


def _enter_edit(entry: PortfolioEntry) -> None:
    """Populate draft state from the clip's active (baseline or session-saved) values."""
    _clear_edit_draft()
    active, _is_edited = _get_active_clip_data(entry)

    st.session_state["editing_clip_id"] = entry.id
    st.session_state["draft_display_text"] = active["display_text"]

    qa_items: list[dict[str, Any]] = []
    for note in active["qa_notes"]:
        uid = _next_uid()
        qa_items.append({"uid": uid, "text": note})
        st.session_state[f"qa_note_item_{uid}"] = note
    st.session_state["draft_qa_notes"] = qa_items

    active_tags = set(active["rule_tags"])
    for tag in VALID_RULE_TAGS:
        st.session_state[f"draft_std_check_{tag}"] = tag in active_tags

    custom_items: list[dict[str, Any]] = []
    for label in active["custom_checks"]:
        uid = _next_uid()
        custom_items.append({"uid": uid, "label": label})
        st.session_state[f"custom_check_item_{uid}"] = True
    st.session_state["draft_custom_checks"] = custom_items

    st.session_state["new_qa_note_input"] = ""
    st.session_state["new_check_input"] = ""
    st.session_state["edit_error_msg"] = ""


def _add_qa_note() -> None:
    text = str(st.session_state.get("new_qa_note_input", "")).strip()
    if not text:
        return
    uid = _next_uid()
    notes: list[dict[str, Any]] = list(st.session_state.get("draft_qa_notes", []))
    notes.append({"uid": uid, "text": text})
    st.session_state["draft_qa_notes"] = notes
    st.session_state[f"qa_note_item_{uid}"] = text
    st.session_state["new_qa_note_input"] = ""


def _remove_qa_note(uid: int) -> None:
    notes: list[dict[str, Any]] = [
        item
        for item in st.session_state.get("draft_qa_notes", [])
        if item["uid"] != uid
    ]
    st.session_state["draft_qa_notes"] = notes
    st.session_state.pop(f"qa_note_item_{uid}", None)


def _add_custom_check() -> None:
    label = str(st.session_state.get("new_check_input", "")).strip()
    if not label:
        return

    lower = label.lower()
    # If the typed label matches one of the 7 standard checks, simply tick it.
    if lower in _STANDARD_CHECK_BY_LOWER:
        std_tag = _STANDARD_CHECK_BY_LOWER[lower]
        st.session_state[f"draft_std_check_{std_tag}"] = True
        st.session_state["new_check_input"] = ""
        return

    existing: list[dict[str, Any]] = list(
        st.session_state.get("draft_custom_checks", [])
    )
    for item in existing:
        if item["label"].lower() == lower:
            st.session_state[f"custom_check_item_{item['uid']}"] = True
            st.session_state["new_check_input"] = ""
            return

    uid = _next_uid()
    existing.append({"uid": uid, "label": label})
    st.session_state["draft_custom_checks"] = existing
    st.session_state[f"custom_check_item_{uid}"] = True
    st.session_state["new_check_input"] = ""


def _remove_custom_check(uid: int) -> None:
    existing: list[dict[str, Any]] = [
        item
        for item in st.session_state.get("draft_custom_checks", [])
        if item["uid"] != uid
    ]
    st.session_state["draft_custom_checks"] = existing
    st.session_state.pop(f"custom_check_item_{uid}", None)


def _save_edit(entry: PortfolioEntry) -> None:
    display_text = str(st.session_state.get("draft_display_text", "")).strip()
    if not display_text:
        st.session_state["edit_error_msg"] = "Display text cannot be empty."
        return

    qa_notes: list[str] = []
    for item in st.session_state.get("draft_qa_notes", []):
        uid = item["uid"]
        val = str(st.session_state.get(f"qa_note_item_{uid}", item["text"])).strip()
        if val:
            qa_notes.append(val)
    pending_note = str(st.session_state.get("new_qa_note_input", "")).strip()
    if pending_note:
        qa_notes.append(pending_note)

    rule_tags: list[str] = [
        tag
        for tag in VALID_RULE_TAGS
        if bool(st.session_state.get(f"draft_std_check_{tag}", False))
    ]
    seen_labels = {RULE_DISPLAY_NAMES[tag].lower() for tag in rule_tags}

    custom_checks: list[str] = []
    for item in st.session_state.get("draft_custom_checks", []):
        uid = item["uid"]
        if bool(st.session_state.get(f"custom_check_item_{uid}", False)):
            lbl = item["label"].strip()
            if lbl and lbl.lower() not in seen_labels:
                custom_checks.append(lbl)
                seen_labels.add(lbl.lower())

    pending_check = str(st.session_state.get("new_check_input", "")).strip()
    if pending_check:
        lower = pending_check.lower()
        if lower in _STANDARD_CHECK_BY_LOWER:
            std_tag = _STANDARD_CHECK_BY_LOWER[lower]
            if std_tag not in rule_tags:
                rule_tags.append(std_tag)
                rule_tags = [t for t in VALID_RULE_TAGS if t in rule_tags]
        elif lower not in seen_labels:
            custom_checks.append(pending_check)

    saved_payload = {
        "display_text": display_text,
        "qa_notes": qa_notes,
        "rule_tags": rule_tags,
        "custom_checks": custom_checks,
    }
    edits: dict[str, dict[str, Any]] = dict(st.session_state.get("clip_edits", {}))
    if saved_payload == _baseline_clip_data(entry):
        edits.pop(entry.id, None)
    else:
        edits[entry.id] = saved_payload
    st.session_state["clip_edits"] = edits
    _clear_edit_draft()


def _cancel_edit() -> None:
    _clear_edit_draft()


def _reset_clip(entry_id: str) -> None:
    edits: dict[str, dict[str, Any]] = dict(st.session_state.get("clip_edits", {}))
    edits.pop(entry_id, None)
    st.session_state["clip_edits"] = edits
    _clear_edit_draft()


def _render_right_card_header(
    entry: PortfolioEntry,
    *,
    is_editing: bool,
    is_edited: bool,
) -> None:
    with st.container(key="right_card_header"):
        if is_editing:
            c_title, c_cancel, c_save = st.columns([4.7, 1.55, 1.45], gap="small")
            with c_title:
                st.markdown(
                    '<p class="card-heading">Audited Display Text</p>',
                    unsafe_allow_html=True,
                )
            with c_cancel:
                st.button(
                    "Cancel",
                    key="btn_cancel_edit",
                    on_click=_cancel_edit,
                    width="stretch",
                )
            with c_save:
                st.button(
                    "Save",
                    key="btn_save_edit",
                    type="primary",
                    on_click=_save_edit,
                    args=(entry,),
                    width="stretch",
                )
        elif is_edited:
            c_title, c_reset, c_edit = st.columns([4.8, 1.5, 1.4], gap="small")
            with c_title:
                st.markdown(
                    '<p class="card-heading">Audited Display Text'
                    '<span class="edited-badge">Edited</span></p>',
                    unsafe_allow_html=True,
                )
            with c_reset:
                st.button(
                    "Reset",
                    key="btn_reset_clip",
                    on_click=_reset_clip,
                    args=(entry.id,),
                    width="stretch",
                )
            with c_edit:
                st.button(
                    "Edit",
                    key="btn_edit_clip",
                    on_click=_enter_edit,
                    args=(entry,),
                    width="stretch",
                )
        else:
            c_title, c_edit = st.columns([6.3, 1.4], gap="small")
            with c_title:
                st.markdown(
                    '<p class="card-heading">Audited Display Text</p>',
                    unsafe_allow_html=True,
                )
            with c_edit:
                st.button(
                    "Edit",
                    key="btn_edit_clip",
                    on_click=_enter_edit,
                    args=(entry,),
                    width="stretch",
                )


def _render_right_card_editor(entry: PortfolioEntry) -> None:
    error_msg = str(st.session_state.get("edit_error_msg", "")).strip()
    if error_msg:
        st.warning(error_msg)

    # 1. Editable Khmer Display Text + Live Highlight Preview
    st.markdown(
        '<div class="section-title">Edit Display Text</div>',
        unsafe_allow_html=True,
    )
    draft_display = st.text_area(
        label="Edit Display Text",
        key="draft_display_text",
        height=115,
        label_visibility="collapsed",
        placeholder="Type audited Khmer display text...",
    )
    render_live_highlight_preview(entry.lexical_transcript, draft_display)

    # 2. Editable Numbered QA Note Rows + Add Box
    st.markdown('<div class="section-title">QA Note</div>', unsafe_allow_html=True)
    draft_notes: list[dict[str, Any]] = st.session_state.get("draft_qa_notes", [])
    if draft_notes:
        with st.container(key="qa_note_rows"):
            for idx, item in enumerate(draft_notes, start=1):
                uid = item["uid"]
                c_num, c_inp, c_rm = st.columns([0.42, 6.2, 0.72], gap="small")
                with c_num:
                    st.markdown(
                        f'<p class="qa-edit-num">{idx}.</p>',
                        unsafe_allow_html=True,
                    )
                with c_inp:
                    st.text_input(
                        label=f"QA note {idx}",
                        key=f"qa_note_item_{uid}",
                        label_visibility="collapsed",
                    )
                with c_rm:
                    st.button(
                        "×",
                        key=f"btn_rm_note_{uid}",
                        help="Remove this QA note",
                        on_click=_remove_qa_note,
                        args=(uid,),
                        width="stretch",
                    )

    with st.container(key="add_note_row"):
        c_new_note, c_add_note = st.columns([5.8, 1.5], gap="small")
        with c_new_note:
            st.text_input(
                label="Add a new QA note",
                key="new_qa_note_input",
                placeholder="Add a new QA note...",
                label_visibility="collapsed",
            )
        with c_add_note:
            st.button(
                "+ Add",
                key="btn_add_qa_note",
                on_click=_add_qa_note,
                width="stretch",
            )

    # 3. Interactive Checks Applied (7 standard + removable custom checks + Add Box)
    st.markdown(
        '<div class="section-title">Checks Applied</div>',
        unsafe_allow_html=True,
    )
    with st.container(key="checks_editor"):
        for tag in VALID_RULE_TAGS:
            st.checkbox(
                RULE_DISPLAY_NAMES[tag],
                key=f"draft_std_check_{tag}",
            )

        custom_checks: list[dict[str, Any]] = st.session_state.get(
            "draft_custom_checks", []
        )
        if custom_checks:
            with st.container(key="custom_check_rows"):
                for item in custom_checks:
                    uid = item["uid"]
                    c_chk, c_rm = st.columns([6.6, 0.72], gap="small")
                    with c_chk:
                        st.checkbox(
                            item["label"],
                            key=f"custom_check_item_{uid}",
                        )
                    with c_rm:
                        st.button(
                            "×",
                            key=f"btn_rm_check_{uid}",
                            help="Remove this custom check",
                            on_click=_remove_custom_check,
                            args=(uid,),
                            width="stretch",
                        )

    with st.container(key="add_check_row"):
        c_new_chk, c_add_chk = st.columns([5.8, 1.5], gap="small")
        with c_new_chk:
            st.text_input(
                label="Add a custom check",
                key="new_check_input",
                placeholder="Add a custom check...",
                label_visibility="collapsed",
            )
        with c_add_chk:
            st.button(
                "+ Add",
                key="btn_add_custom_check",
                on_click=_add_custom_check,
                width="stretch",
            )


def main() -> None:
    st.set_page_config(
        page_title="Khmer Speech Display-Text QA",
        page_icon="🎧",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    inject_styles()

    if not DEFAULT_JSONL_PATH.exists():
        st.error(
            "Dataset not found. Run `scripts/fetch_fleurs_sample.py` and "
            "`scripts/build_portfolio.py` to build the 30-clip portfolio."
        )
        st.stop()

    entries = _load_entries()
    total_clips = len(entries)
    entry_index_by_id = {entry.id: idx for idx, entry in enumerate(entries)}
    option_labels = {
        entry.id: format_clip_option(entry.id, idx + 1)
        for idx, entry in enumerate(entries)
    }

    render_app_header(
        title="Khmer Speech Display-Text QA",
        subtitle=(
            f"Compare raw Khmer ASR transcripts against human-audited display text "
            f"across {total_clips} real clips."
        ),
    )

    selected_id = st.session_state.get("selected_clip_id")
    if selected_id not in entry_index_by_id:
        selected_id = None

    selected_idx = entry_index_by_id[selected_id] if selected_id is not None else None
    selected_entry = entries[selected_idx] if selected_idx is not None else None
    clip_number = selected_idx + 1 if selected_idx is not None else None

    col_left, col_right = st.columns([1, 1], gap="large")

    # ── Left Card: Audio & Raw Transcript ───────────────────────────────────
    with col_left:
        with st.container(border=True, key="left_card"):
            render_card_header(
                "Audio & Raw Transcript",
                right_meta=_format_clip_counter(selected_entry, clip_number, total_clips),
            )

            picked_id = st.selectbox(
                label="Select a clip",
                options=[entry.id for entry in entries],
                index=None,
                placeholder="Select a clip...",
                format_func=lambda eid: option_labels[eid],
                key="selected_clip_id",
                label_visibility="collapsed",
            )

            # Exit Edit Mode cleanly whenever the user switches to a different clip
            if st.session_state.get("editing_clip_id") not in (None, picked_id):
                _clear_edit_draft()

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

    # ── Right Card: Audited Display Text ────────────────────────────────────
    with col_right:
        with st.container(border=True, key="right_card"):
            if picked_id is None or picked_id not in entry_index_by_id:
                render_card_header("Audited Display Text")
                render_empty_right_card()
            else:
                active_entry = entries[entry_index_by_id[picked_id]]
                active_data, is_edited = _get_active_clip_data(active_entry)
                is_editing = st.session_state.get("editing_clip_id") == active_entry.id

                _render_right_card_header(
                    active_entry,
                    is_editing=is_editing,
                    is_edited=is_edited,
                )

                if is_editing:
                    _render_right_card_editor(active_entry)
                else:
                    render_audited_display_content(
                        lexical_text=active_entry.lexical_transcript,
                        display_text=active_data["display_text"],
                        qa_note=active_data["qa_notes"],
                        rule_tags=active_data["rule_tags"],
                        custom_checks=active_data["custom_checks"],
                    )

    render_footer(entries)


if __name__ == "__main__":
    main()
