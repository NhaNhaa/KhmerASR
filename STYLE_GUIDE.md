# Khmer ASR Display-Text Formatting Style Guide

**Scope:** Human Linguistic Quality Assurance — Converting raw Khmer Automatic Speech Recognition (ASR) lexical transcripts into publication-ready display text.  
**Reference Corpus:** Google Research FLEURS (`google/fleurs`, `km_kh` Khmer subset — CC-BY-4.0).

---

## Core Principle

Display-text formatting transforms unpunctuated, raw lexical ASR output into clean, readable Khmer text **without altering what the speaker actually said**. Every formatting change must be deterministic, consistent across speakers, and traceable to one or more rules below (`R1`–`R7`).

---

## Formatting Rules (`R1`–`R7`)

### `R1` — Verbatim Preservation (`R1_verbatim`)
- **Rule:** Preserve every spoken Khmer and English word strictly intact. Never paraphrase, summarize, correct speaker grammar, drop disfluencies that are part of the utterance, or invent words not spoken in the audio.
- **Check:** All formatting edits are limited to punctuation, capitalization, numeral/unit formatting, and Unicode/spacing hygiene.

### `R2` — Numbers & Measurements (`R2_numbers`)
- **Rule:** Format cardinal numbers, decimals, percentages, ordinals, temperatures, and physical measurements consistently using Western Arabic numerals (`0`–`9`), e.g., `25%`, `100 គីឡូម៉ែត្រ`, `3.5 លាន`.
- **Check:** Keep standard numeric spacing around Khmer measurement units and avoid mixing Khmer digits (`០–៩`) and Arabic digits (`0–9`) arbitrarily within the same numeric expression.

### `R3` — Currencies & Quantities (`R3_currencies`)
- **Rule:** Standardize currency symbols/units and thousand separators cleanly (e.g., `\$50`, `4,000 ៛`, `1,200`, `10 លានដុល្លារ`).
- **Check:** Use commas (`,`) for thousand grouping in multi-digit figures (`1,000+`) while keeping 4-digit calendar years ungrouped (`2020`, never `2,020`).

### `R4` — Dates & Times (`R4_dates_times`)
- **Rule:** Format calendar years, dates, centuries, decades, and clock times cleanly alongside Khmer temporal markers (e.g., `ឆ្នាំ 1998`, `ថ្ងៃទី 15 ខែមីនា`, `សតវត្សរ៍ទី 19`, `ម៉ោង 8:30`).
- **Check:** Never insert thousand commas inside calendar years (`1995`, `2024`).

### `R5` — Khmer Punctuation & Unicode Hygiene (`R5_khmer_punct`)
- **Rule:** Apply standard Khmer sentence-final and clause punctuation, and enforce clean UTF-8 encoding:
  - End declarative Khmer sentences with **Khan (`។`, U+17D4)** — **never** a trailing ASCII period (`.`).
  - End direct questions with `?`.
  - Use **Camnuc Pii Kuuh (`៖`, U+17D6)** to introduce lists or explanations where appropriate, and **Lek Too (`ៗ`, U+17D7)** for Khmer word reduplication.
  - Use **UTF-8 NFC** normalization across all text.
  - Avoid stray **Zero-Width Spaces (`\u200b`)** inside Latin words or numeric spans, and collapse duplicate ASCII spaces.

### `R6` — English Terms, Proper Nouns & Acronyms (`R6_proper_nouns`)
- **Rule:** Apply standard title capitalization or uppercase acronym casing to embedded English loanwords, international organizations, people, countries, cities, scientific terms, and abbreviations (e.g., `UNESCO`, `NASA`, `COVID-19`, `Google`, `Internet`, `Android`).
- **Check:** Preserve exact acronym casing and hyphenation inside mixed Khmer–English utterances.

### `R7` — On-Demand Audio Disambiguation (`R7_audio_disambig`)
- **Rule:** Consult the reference audio clip **only when the lexical transcript alone is ambiguous**—for example, distinguishing a spoken question (`?`) from a declarative statement (`។`), resolving clause boundaries or pauses in long sentences, verifying spoken numbers/years, or confirming unfamiliar foreign proper nouns.
- **Check:** Tag `audio_needed = true` whenever listening to the clip materially resolves punctuation, intonation, or entity ambiguity.

---

## Quick Reference Summary

| Rule Tag | Focus Area | Primary QA Question |
| :--- | :--- | :--- |
| `R1_verbatim` | Verbatim Preservation | Did we keep every spoken word intact without rewriting? |
| `R2_numbers` | Numbers & Measurements | Are numbers, decimals, and percentages formatted consistently? |
| `R3_currencies` | Currencies & Quantities | Are currency symbols/units and thousand separators standardized? |
| `R4_dates_times` | Dates & Times | Are dates, years, and times formatted cleanly without year commas? |
| `R5_khmer_punct` | Khmer Punctuation & Unicode | Are `។`, `?`, `៖`, `ៗ`, UTF-8 NFC, and clean spacing enforced? |
| `R6_proper_nouns` | English Terms & Proper Nouns | Are Latin terms, names, and acronyms capitalized properly? |
| `R7_audio_disambig` | On-Demand Audio Disambiguation | Was reference audio consulted to resolve real ambiguity? |
