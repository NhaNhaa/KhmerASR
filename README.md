# Khmer ASR Human Linguistic QA & Display-Text Portfolio

A **human-first Khmer linguistic quality assurance (QA) portfolio** showcasing the conversion of raw Khmer Automatic Speech Recognition (ASR) lexical transcripts into clean, guideline-compliant display text across **30 real Cambodian human speech clips** from **Google Research FLEURS (`km_kh`, CC-BY-4.0)**.

> **Design Principle:** Built specifically for **human linguistic QA**—not black-box AI rewriting. The public Streamlit viewer (`app.py`) is strictly **read-only**, with zero AI auto-formatters and zero synthetic TTS voices. Every display-text edit preserves 100% of spoken words verbatim (`R1`) and maps transparently to numbered formatting rules (`R1`–`R7`) with concise English QA rationales.

---

## Portfolio Snapshot

| Metric | Value |
| :--- | :--- |
| **Audited Utterances** | **30** real Cambodian speech clips (`KH-FLEURS-001` – `KH-FLEURS-030`) |
| **Source Corpus & License** | Google Research FLEURS (`google/fleurs`, `km_kh`) — **CC-BY-4.0** |
| **Speaker Gender Balance** | **15 Male / 15 Female** (`dev`: 9, `test`: 21) |
| **Total Audio Duration** | **365.82s** (6.10 min; 16 kHz 16-bit mono PCM `.wav`, 11.17 MB total) |
| **Linguistic Categories** | 6 categories (Numbers & Measurements, Dates & Years, Proper Nouns & English Terms, Punctuation & Clauses, Questions & Intonation, Currencies & Quantities) |
| **On-Demand Audio Disambiguation (`R7`)** | **15 / 30** clips (50.0%) consulted to resolve punctuation, clause, or entity ambiguity |
| **Automated Integrity Audit** | **0 errors, 0 warnings** (WAV readability, UTF-8 NFC, Khmer `។` / ZWSP hygiene, CSV↔JSONL parity) |

---

## What Is Inside

- **`app.py`** — Read-only Streamlit Cloud portfolio showcase with 3 tabs:
  1. **Interactive Sample Explorer:** Filter by category, speaker gender, rule tag (`R1`–`R7`), `Audio Needed Only`, or keyword → play authentic Cambodian `.wav` audio → inspect side-by-side **Raw Lexical Transcript** vs. **Audited Display Text**, inline formatting diff highlights, rule badges, and English QA notes.
  2. **Linguistic QA Breakdown:** Rule-tag frequency chart, category/gender summary table, full searchable dataset preview, and one-click CSV/JSONL export downloads.
  3. **Formatting Style Guide:** Full rendered `STYLE_GUIDE.md` and dataset license attribution.
- **`STYLE_GUIDE.md`** — 1-page Khmer Display-Text Formatting Specification (`R1`–`R7`).
- **`QA_AUDIT_REPORT.md`** — Auto-compiled QA report synchronized directly from `data/khmer_qa_portfolio.jsonl`.
- **`data/khmer_qa_portfolio.jsonl` & `.csv`** — Canonical audited dataset (UTF-8 NFC, verified row-by-row parity) + 30 native `.wav` clips in `data/audio/`.
- **`src/schemas.py` & `src/integrity.py`** — Pydantic v2 contracts and read-only WAV/Unicode/Khmer punctuation hygiene verifier.
- **`review_local.py`** — Local-only native Khmer review & sign-off desk (updates JSONL + CSV in lockstep).
- **`tests/test_portfolio_integrity.py`** — Automated `pytest` integrity suite.

---

## Quick Start (Local)

```bash
# 1. Install runtime dependencies (zero GPU, zero API keys, zero ffmpeg required)
pip install -r requirements.txt

# 2. Launch the read-only recruiter portfolio showcase
streamlit run app.py

# 3. (Optional) Open the local native Khmer review & approval desk
streamlit run review_local.py
```

### Run Verification & Tests

```bash
pip install -r requirements-dev.txt
pytest tests -v
python scripts/verify_portfolio.py
```

### Deploy to Streamlit Cloud

1. Push this folder as a public GitHub repository (total audio footprint is ~11.2 MB — commits cleanly without Git LFS).
2. Connect the repository on [share.streamlit.io](https://share.streamlit.io) with main file path set to `app.py` and Python `3.11`.
3. Zero secrets, zero API keys, and zero system packages are required.

---

## Attribution & License

- **Audio & Reference Transcripts:** Conneau et al. (2022), *FLEURS: Few-shot Learning Evaluation of Universal Representations of Speech* (`google/fleurs`, `km_kh`), Google Research — licensed under **Creative Commons Attribution 4.0 (CC-BY-4.0)**.
- **Linguistic Style Guide, QA Annotations & Showcase Code:** Created for Khmer ASR human linguistic QA demonstration.
