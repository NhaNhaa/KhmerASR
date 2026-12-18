"""Fetch 30 curated, gender-balanced Khmer speech clips from Google FLEURS (km_kh).

Source: Google Research FLEURS (`google/fleurs`, `km_kh`, CC-BY-4.0).
Strategy:
  1. Primary: Query Hugging Face Datasets Server API (`datasets-server.huggingface.co`)
     for `validation` and `test` splits, select 30 rich candidates across 6 linguistic
     categories, and download only those 30 native 16 kHz `.wav` clips.
  2. Fallback: Download `data/km_kh/dev.tsv` + `test.tsv` directly from Hugging Face Hub,
     select the 30 candidates in memory, and stream `audio/dev.tar.gz` / `test.tar.gz`
     with `tarfile` to extract only the 30 selected `.wav` files (stopping early once found).

Zero external dependencies beyond Python 3.11 standard library.
"""

from __future__ import annotations

import array
import io
import json
import re
import struct
import sys
import tarfile
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import wave
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.integrity import inspect_wav_duration  # noqa: E402
from src.schemas import VALID_CATEGORIES  # noqa: E402

DATA_DIR = PROJECT_ROOT / "data"
AUDIO_DIR = DATA_DIR / "audio"
RAW_CANDIDATES_PATH = DATA_DIR / "raw_candidates.json"

USER_AGENT = "khmer-asr-linguistic-qa/1.0 (+https://huggingface.co/datasets/google/fleurs)"
TARGET_TOTAL = 30
TARGET_PER_CATEGORY = 5

HF_DATASETS_SERVER = "https://datasets-server.huggingface.co"
HF_RAW_BASE = "https://huggingface.co/datasets/google/fleurs/resolve/main/data/km_kh"

# Linguistic category detection patterns
_RE_QUESTION = re.compile(r"\?|តើ|ឬទេ|មែនទេ|ហេតុអ្វី|យ៉ាងដូចម្ដេច|យ៉ាងណា")
_RE_CURRENCY_QTY = re.compile(
    r"[\$€£¥៛]|ដុល្លារ|រៀល|អឺរ៉ូ|ផោន|យ៉េន|ប្រាក់|តម្លៃ|ពាន់លាន|ប៊ីលាន|\b\d{1,3},\d{3}\b"
)
_RE_DATE_TIME = re.compile(
    r"\b(?:1[5-9]|20)\d{2}\b|ឆ្នាំ|ថ្ងៃទី|សតវត្ស|ទសវត្ស|ម៉ោង\s*\d|\b\d{1,2}:\d{2}\b"
)
_RE_NUM_MEAS = re.compile(
    r"\d+(?:\.\d+)?\s*(?:%|ភាគរយ|គីឡូ|ម៉ែត្រ|អង្សា|ម៉ាយ|លីត្រ|តោន|ហ្វីត|សង់ទីម៉ែត្រ|មីលីម៉ែត្រ|នាទី|វិនាទី|ម៉ោង)|\d+%"
)
_RE_ANY_DIGIT = re.compile(r"\d")
_RE_ENGLISH_ENTITY = re.compile(r"\b[A-Za-z][A-Za-z0-9\-']{1,}\b")
_RE_KHMER_PUNCT = re.compile(r"[។៖ៗ?!,()\"“”«»]")


def _http_get_bytes(url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _http_get_json(url: str, timeout: int = 30) -> Any:
    return json.loads(_http_get_bytes(url, timeout=timeout).decode("utf-8"))


def _normalize_wav_to_pcm16(wav_bytes: bytes) -> bytes:
    """Convert IEEE 32-bit float WAV (format 3) to universal 16-bit PCM WAV (format 1).

    Uses only Python stdlib (`struct`, `array`, `wave`) so zero `ffmpeg` or third-party
    audio libraries are required, while cutting WAV size in half and guaranteeing
    native playback in every browser and stdlib `wave.open()`.
    """
    if len(wav_bytes) < 44 or wav_bytes[:4] != b"RIFF" or wav_bytes[8:12] != b"WAVE":
        raise ValueError("Not a valid RIFF/WAVE payload")

    pos = 12
    fmt_info: tuple[int, int, int, int] | None = None
    data_chunk: bytes | None = None

    while pos + 8 <= len(wav_bytes):
        chunk_id = wav_bytes[pos : pos + 4]
        chunk_size = struct.unpack_from("<I", wav_bytes, pos + 4)[0]
        chunk_start = pos + 8
        chunk_end = chunk_start + chunk_size
        if chunk_id == b"fmt " and chunk_size >= 16:
            audio_fmt, channels, sample_rate, _byte_rate, _block_align, bits_per_sample = (
                struct.unpack_from("<HHIIHH", wav_bytes, chunk_start)
            )
            fmt_info = (audio_fmt, channels, sample_rate, bits_per_sample)
        elif chunk_id == b"data":
            data_chunk = wav_bytes[chunk_start:chunk_end]
        # Chunks are word-aligned (padded to even byte boundary)
        pos = chunk_end + (chunk_size % 2)

    if fmt_info is None or data_chunk is None:
        raise ValueError("Missing fmt or data chunk in WAV payload")

    audio_fmt, channels, sample_rate, bits_per_sample = fmt_info
    if audio_fmt == 1:
        return wav_bytes
    if audio_fmt == 3 and bits_per_sample == 32:
        sample_count = len(data_chunk) // 4
        floats = array.array("f")
        floats.frombytes(data_chunk[: sample_count * 4])
        if sys.byteorder != "little":
            floats.byteswap()
        pcm16 = array.array(
            "h",
            (
                32767
                if s >= 1.0
                else (-32768 if s <= -1.0 else int(round(s * 32767.0)))
                for s in floats
            ),
        )
        if sys.byteorder != "little":
            pcm16.byteswap()
        out_buf = io.BytesIO()
        with wave.open(out_buf, "wb") as wf:
            wf.setnchannels(channels)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            wf.writeframes(pcm16.tobytes())
        return out_buf.getvalue()

    raise ValueError(
        f"Unsupported WAV format={audio_fmt}, bits_per_sample={bits_per_sample}"
    )


def _normalize_gender(raw_gender: Any) -> str:
    if isinstance(raw_gender, int):
        # FLEURS ClassLabel: 0 = male, 1 = female, 2 = other
        return {0: "male", 1: "female"}.get(raw_gender, "other")
    text = str(raw_gender).strip().lower()
    if text in ("male", "m", "0"):
        return "male"
    if text in ("female", "f", "1"):
        return "female"
    return "other"


def _classify_candidate(raw_text: str, lexical_text: str) -> list[str]:
    """Return matching categories ordered from most specific to most general."""
    matches: list[str] = []
    combined = f"{raw_text} {lexical_text}"
    if _RE_QUESTION.search(raw_text) or "?" in raw_text:
        matches.append("questions_and_intonation")
    if _RE_CURRENCY_QTY.search(combined):
        matches.append("currencies_and_quantities")
    if _RE_DATE_TIME.search(combined):
        matches.append("dates_and_years")
    if _RE_NUM_MEAS.search(combined) or _RE_ANY_DIGIT.search(raw_text):
        matches.append("numbers_and_measurements")
    if _RE_ENGLISH_ENTITY.search(raw_text):
        matches.append("proper_nouns_and_english")
    if _RE_KHMER_PUNCT.search(raw_text) or raw_text.strip() != lexical_text.strip():
        matches.append("punctuation_and_clauses")
    return matches


def _score_candidate(cand: dict[str, Any], category: str) -> float:
    """Score a candidate higher when it shows clear, high-signal formatting value."""
    raw_text = cand["raw_transcription"]
    lex_text = cand["transcription"]
    dur = cand["duration_sec"]

    score = 0.0
    # Ideal audio length: 4.5s - 13.5s (clear context, compact WAV size)
    if 4.5 <= dur <= 13.5:
        score += 4.0
    elif 3.0 <= dur <= 16.0:
        score += 2.0
    else:
        score -= 5.0

    # Reward real formatting delta between lexical and raw display text
    if raw_text.strip() != lex_text.strip():
        score += 3.0
    diff_chars = abs(len(raw_text) - len(lex_text))
    score += min(diff_chars * 0.2, 2.5)

    # Category-specific richness bonuses
    if category == "questions_and_intonation":
        if "?" in raw_text:
            score += 6.0
        if "តើ" in raw_text:
            score += 2.0
    elif category == "currencies_and_quantities":
        if re.search(r"[\$€£¥៛]|ដុល្លារ|រៀល|អឺរ៉ូ|ផោន", raw_text):
            score += 6.0
        if re.search(r"\d{1,3},\d{3}", raw_text):
            score += 4.0
    elif category == "dates_and_years":
        if re.search(r"\b(?:1[89]|20)\d{2}\b", raw_text):
            score += 5.0
        if "ឆ្នាំ" in raw_text or "ថ្ងៃទី" in raw_text or "ខែ" in raw_text:
            score += 3.0
    elif category == "numbers_and_measurements":
        if _RE_NUM_MEAS.search(raw_text):
            score += 5.0
        if len(re.findall(r"\d+", raw_text)) >= 2:
            score += 2.0
    elif category == "proper_nouns_and_english":
        entities = _RE_ENGLISH_ENTITY.findall(raw_text)
        score += min(len(entities) * 2.0, 6.0)
        if any(e.isupper() and len(e) >= 2 for e in entities):
            score += 2.5
    elif category == "punctuation_and_clauses":
        if "៖" in raw_text or "ៗ" in raw_text:
            score += 4.0
        if "។" in raw_text:
            score += 2.0
        if "," in raw_text or "«" in raw_text or '"' in raw_text or "(" in raw_text:
            score += 2.5

    # Prefer natural sentence lengths (40 - 210 chars)
    if 45 <= len(raw_text) <= 200:
        score += 2.0
    elif len(raw_text) < 25:
        score -= 3.0

    return score


def _select_30_candidates(pool: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Select 30 diverse, gender-balanced candidates across the 6 categories."""
    # Filter to sensible clip durations and non-empty Khmer transcripts
    eligible = [
        c
        for c in pool
        if 2.5 <= c["duration_sec"] <= 18.5
        and c["raw_transcription"].strip()
        and c["transcription"].strip()
        and re.search(r"[\u1780-\u17FF]", c["raw_transcription"])
    ]
    print(f"Eligible candidate pool after basic filtering: {len(eligible)} rows")

    selected: list[dict[str, Any]] = []
    used_keys: set[tuple[str, int]] = set()
    used_texts: set[str] = set()
    gender_counts = {"male": 0, "female": 0, "other": 0}

    # Pick rarest categories first so they get first choice of strong matches
    category_order = [
        "questions_and_intonation",
        "currencies_and_quantities",
        "dates_and_years",
        "numbers_and_measurements",
        "proper_nouns_and_english",
        "punctuation_and_clauses",
    ]

    for category in category_order:
        cat_candidates = []
        for c in eligible:
            key = (c["split"], c["fleurs_id"])
            norm_text = unicodedata.normalize("NFC", c["raw_transcription"].strip())
            if key in used_keys or norm_text in used_texts:
                continue
            matched = _classify_candidate(c["raw_transcription"], c["transcription"])
            if category in matched:
                base_score = _score_candidate(c, category)
                cat_candidates.append((base_score, c))

        cat_candidates.sort(key=lambda item: item[0], reverse=True)

        picked_for_cat = 0
        while picked_for_cat < TARGET_PER_CATEGORY and cat_candidates:
            # Dynamically nudge selection toward balancing male & female speakers
            best_idx = 0
            best_adj_score = -1e9
            for idx, (base_score, cand) in enumerate(cat_candidates[:40]):
                g = cand["speaker_gender"]
                gender_bonus = 0.0
                if g in ("male", "female"):
                    other_g = "female" if g == "male" else "male"
                    if gender_counts[g] < gender_counts[other_g]:
                        gender_bonus = 2.5
                    elif gender_counts[g] > gender_counts[other_g] + 2:
                        gender_bonus = -2.5
                adj = base_score + gender_bonus
                if adj > best_adj_score:
                    best_adj_score = adj
                    best_idx = idx

            _, chosen = cat_candidates.pop(best_idx)
            key = (chosen["split"], chosen["fleurs_id"])
            norm_text = unicodedata.normalize("NFC", chosen["raw_transcription"].strip())
            if key in used_keys or norm_text in used_texts:
                continue

            chosen_copy = dict(chosen)
            chosen_copy["category"] = category
            selected.append(chosen_copy)
            used_keys.add(key)
            used_texts.add(norm_text)
            gender_counts[chosen["speaker_gender"]] = (
                gender_counts.get(chosen["speaker_gender"], 0) + 1
            )
            picked_for_cat += 1

        print(f"  Category '{category}': selected {picked_for_cat}/{TARGET_PER_CATEGORY}")

    # Top-up to 30 if any narrow category had < 5 matches
    if len(selected) < TARGET_TOTAL:
        remaining = [
            c
            for c in eligible
            if (c["split"], c["fleurs_id"]) not in used_keys
            and unicodedata.normalize("NFC", c["raw_transcription"].strip()) not in used_texts
        ]
        remaining.sort(
            key=lambda c: _score_candidate(c, "punctuation_and_clauses"), reverse=True
        )
        for cand in remaining:
            if len(selected) >= TARGET_TOTAL:
                break
            matched = _classify_candidate(cand["raw_transcription"], cand["transcription"])
            cat = matched[0] if matched else "punctuation_and_clauses"
            chosen_copy = dict(cand)
            chosen_copy["category"] = cat
            selected.append(chosen_copy)
            used_keys.add((cand["split"], cand["fleurs_id"]))
            used_texts.add(unicodedata.normalize("NFC", cand["raw_transcription"].strip()))
            gender_counts[cand["speaker_gender"]] = (
                gender_counts.get(cand["speaker_gender"], 0) + 1
            )

    # Order cleanly by category order then fleurs_id
    cat_rank = {c: idx for idx, c in enumerate(VALID_CATEGORIES)}
    selected.sort(key=lambda item: (cat_rank.get(item["category"], 99), item["fleurs_id"]))
    return selected[:TARGET_TOTAL]


def _try_fetch_via_datasets_server() -> tuple[list[dict[str, Any]], bool]:
    """Primary strategy: fetch metadata rows (with signed WAV URLs) via Datasets Server."""
    print("[Primary] Trying Hugging Face Datasets Server API (google/fleurs, km_kh)...")
    pool: list[dict[str, Any]] = []
    split_map = [("validation", "dev"), ("test", "test")]

    for api_split, canonical_split in split_map:
        offset = 0
        page_size = 100
        fetched_split = 0
        while offset < 600:
            params = urllib.parse.urlencode(
                {
                    "dataset": "google/fleurs",
                    "config": "km_kh",
                    "split": api_split,
                    "offset": offset,
                    "length": page_size,
                }
            )
            url = f"{HF_DATASETS_SERVER}/rows?{params}"
            data = _http_get_json(url, timeout=25)
            rows = data.get("rows", [])
            if not rows:
                break
            for item in rows:
                row = item.get("row", {})
                audio_list = row.get("audio") or []
                audio_url = audio_list[0].get("src") if audio_list else None
                num_samples = int(row.get("num_samples") or 0)
                duration_sec = round(num_samples / 16000.0, 2) if num_samples else 0.0
                pool.append(
                    {
                        "fleurs_id": int(row["id"]),
                        "split": canonical_split,
                        "file_name": Path(str(row.get("path", f"{row['id']}.wav"))).name,
                        "speaker_gender": _normalize_gender(row.get("gender")),
                        "num_samples": num_samples,
                        "duration_sec": duration_sec,
                        "raw_transcription": str(row.get("raw_transcription") or "").strip(),
                        "transcription": str(row.get("transcription") or "").strip(),
                        "audio_url": audio_url,
                    }
                )
                fetched_split += 1
            if len(rows) < page_size:
                break
            offset += page_size
        print(f"  Fetched {fetched_split} rows from Datasets Server split '{api_split}'")

    if len(pool) < TARGET_TOTAL:
        raise RuntimeError(f"Datasets Server returned only {len(pool)} rows.")

    selected = _select_30_candidates(pool)
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    for idx, cand in enumerate(selected, start=1):
        entry_id = f"KH-FLEURS-{idx:03d}"
        wav_path = AUDIO_DIR / f"{entry_id}.wav"
        audio_url = cand.get("audio_url")
        if not audio_url:
            raise RuntimeError(f"Missing audio_url for FLEURS ID {cand['fleurs_id']}")
        wav_bytes = _normalize_wav_to_pcm16(_http_get_bytes(audio_url, timeout=30))
        wav_path.write_bytes(wav_bytes)
        ok, actual_dur, info = inspect_wav_duration(wav_path)
        if not ok:
            raise RuntimeError(f"Downloaded WAV invalid for {entry_id}: {info}")
        cand["id"] = entry_id
        cand["audio_path"] = f"data/audio/{entry_id}.wav"
        cand["duration_sec"] = actual_dur
        cand.pop("audio_url", None)
        print(f"  Saved {entry_id}.wav ({actual_dur:.2f}s, {cand['speaker_gender']}, {cand['category']})")

    return selected, True


def _parse_fleurs_tsv(tsv_text: str, canonical_split: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for line in tsv_text.splitlines():
        if not line.strip():
            continue
        parts = line.split("\t")
        if len(parts) < 7:
            continue
        try:
            fleurs_id = int(parts[0].strip())
            file_name = parts[1].strip()
            raw_transcription = parts[2].strip()
            transcription = parts[3].strip()
            num_samples = int(parts[5].strip())
            gender = _normalize_gender(parts[6].strip())
        except ValueError:
            continue
        rows.append(
            {
                "fleurs_id": fleurs_id,
                "split": canonical_split,
                "file_name": Path(file_name).name,
                "speaker_gender": gender,
                "num_samples": num_samples,
                "duration_sec": round(num_samples / 16000.0, 2) if num_samples else 0.0,
                "raw_transcription": raw_transcription,
                "transcription": transcription,
            }
        )
    return rows


def _fetch_via_tsv_and_streamed_tar() -> list[dict[str, Any]]:
    """Fallback strategy: fetch dev.tsv + test.tsv and stream tar.gz for only 30 WAVs."""
    print("[Fallback] Fetching direct FLEURS TSV metadata from Hugging Face Hub...")
    pool: list[dict[str, Any]] = []
    for split_name in ("dev", "test"):
        tsv_url = f"{HF_RAW_BASE}/{split_name}.tsv"
        print(f"  Downloading {tsv_url} ...")
        tsv_bytes = _http_get_bytes(tsv_url, timeout=45)
        parsed = _parse_fleurs_tsv(tsv_bytes.decode("utf-8"), canonical_split=split_name)
        print(f"  Parsed {len(parsed)} rows from {split_name}.tsv")
        pool.extend(parsed)

    selected = _select_30_candidates(pool)
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)

    # Assign final IDs first
    for idx, cand in enumerate(selected, start=1):
        cand["id"] = f"KH-FLEURS-{idx:03d}"
        cand["audio_path"] = f"data/audio/KH-FLEURS-{idx:03d}.wav"

    # Group wanted files by split so we stream each tar.gz at most once and stop early
    by_split: dict[str, dict[str, dict[str, Any]]] = {"dev": {}, "test": {}}
    for cand in selected:
        by_split[cand["split"]][cand["file_name"]] = cand

    for split_name, wanted_map in by_split.items():
        if not wanted_map:
            continue
        tar_url = f"{HF_RAW_BASE}/audio/{split_name}.tar.gz"
        print(
            f"  Streaming {tar_url} to extract {len(wanted_map)} selected WAV clips..."
        )
        req = urllib.request.Request(tar_url, headers={"User-Agent": USER_AGENT})
        found_count = 0
        with urllib.request.urlopen(req, timeout=180) as resp:
            with tarfile.open(fileobj=resp, mode="r|gz") as tar:
                for member in tar:
                    if not member.isfile():
                        continue
                    fname = Path(member.name).name
                    if fname in wanted_map:
                        cand = wanted_map[fname]
                        extracted = tar.extractfile(member)
                        if extracted is None:
                            continue
                        wav_bytes = _normalize_wav_to_pcm16(extracted.read())
                        wav_path = PROJECT_ROOT / cand["audio_path"]
                        wav_path.write_bytes(wav_bytes)
                        ok, actual_dur, info = inspect_wav_duration(wav_path)
                        if not ok:
                            raise RuntimeError(
                                f"Extracted WAV invalid for {cand['id']}: {info}"
                            )
                        cand["duration_sec"] = actual_dur
                        found_count += 1
                        print(
                            f"    [{found_count}/{len(wanted_map)}] Extracted "
                            f"{cand['id']}.wav ({actual_dur:.2f}s, {cand['speaker_gender']}, {cand['category']})"
                        )
                        if found_count == len(wanted_map):
                            break

        if found_count != len(wanted_map):
            missing = [
                c["file_name"]
                for c in wanted_map.values()
                if not (PROJECT_ROOT / c["audio_path"]).exists()
            ]
            raise RuntimeError(
                f"Only extracted {found_count}/{len(wanted_map)} clips from {split_name}.tar.gz. Missing: {missing}"
            )

    return selected


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)

    # Remove stale WAVs if re-running cleanly
    for old_wav in AUDIO_DIR.glob("KH-FLEURS-*.wav"):
        old_wav.unlink()

    selected: list[dict[str, Any]]
    source_mode = "datasets-server"
    try:
        selected, _ = _try_fetch_via_datasets_server()
    except Exception as exc:
        print(f"[Primary Failed] Datasets Server unavailable ({exc}). Switching to Fallback...")
        source_mode = "direct-tsv-tar-stream"
        selected = _fetch_via_tsv_and_streamed_tar()

    total_bytes = sum((PROJECT_ROOT / c["audio_path"]).stat().st_size for c in selected)
    total_dur = round(sum(c["duration_sec"] for c in selected), 2)
    genders = {
        g: sum(1 for c in selected if c["speaker_gender"] == g)
        for g in ("male", "female", "other")
    }

    payload = {
        "source_dataset": "google/fleurs",
        "language_config": "km_kh",
        "license": "CC-BY-4.0",
        "fetch_mode": source_mode,
        "count": len(selected),
        "total_duration_sec": total_dur,
        "total_audio_mb": round(total_bytes / (1024 * 1024), 2),
        "gender_counts": genders,
        "candidates": selected,
    }
    RAW_CANDIDATES_PATH.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print("\n--- Fetch Complete ---")
    print(f"Mode:          {source_mode}")
    print(f"Clips saved:   {len(selected)}")
    print(f"Total length:  {total_dur:.2f}s")
    print(f"Total size:    {payload['total_audio_mb']:.2f} MB")
    print(f"Gender split:  {genders}")
    print(f"Metadata file: {RAW_CANDIDATES_PATH}")


if __name__ == "__main__":
    main()
