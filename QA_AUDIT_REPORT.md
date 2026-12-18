# Khmer ASR Linguistic QA Audit Report

> **Compiled automatically** from `data/khmer_qa_portfolio.jsonl` by `scripts/build_report.py` so every metric, count, and example stays 100% synchronized with the underlying dataset.

---

## 1. Portfolio Snapshot

| Metric | Value |
| :--- | :--- |
| **Audited Utterances** | **30** real Cambodian human speech clips |
| **Source Corpus & License** | Google Research FLEURS (`google/fleurs`, `km_kh`) — **CC-BY-4.0** |
| **Source Splits** | `dev`: 9 · `test`: 21 |
| **Speaker Gender Balance** | 15 Male / 15 Female |
| **Total Audio Duration** | **365.82s** (6.10 min; avg 12.19s, range 9.84s–15.78s) |
| **On-Demand Audio Disambiguation (`R7`)** | **15/30** clips (50.0%) |
| **Automated Integrity Check** | **0 errors**, 0 warnings (WAV, UTF-8 NFC, Khmer punctuation, CSV↔JSONL parity) |
| **Review Provenance** | 30/30 Pre-Audited (awaiting final native skim) |

---

## 2. Linguistic Category Coverage

| Category | Clips | Share |
| :--- | :---: | :---: |
| Numbers & Measurements | 5 | 16.7% |
| Dates & Years | 5 | 16.7% |
| Proper Nouns & English Terms | 5 | 16.7% |
| Punctuation & Clause Boundaries | 7 | 23.3% |
| Questions & Intonation | 3 | 10.0% |
| Currencies & Quantities | 5 | 16.7% |

---

## 3. Quality Check Frequency

| Quality Check | Applied On | Coverage |
| :--- | :---: | :---: |
| Verbatim Preserved | 30/30 | 100.0% |
| Numbers & Measurements | 8/30 | 26.7% |
| Currencies & Quantities | 6/30 | 20.0% |
| Dates & Times | 7/30 | 23.3% |
| Khmer Punctuation | 30/30 | 100.0% |
| English Proper Nouns | 9/30 | 30.0% |
| Audio Verified | 15/30 | 50.0% |

---

## 4. Featured Before → After Linguistic QA Examples

Each example below pairs the raw unformatted Khmer lexical transcript with the style-guide-compliant display text, preserving 100% of spoken words.

### KH-FLEURS-002 — Mount Vinson Elevation (Numbers & Measurements)
- **Provenance:** FLEURS `dev` `#1618` · Speaker: `male` · Duration: `12.48s` · Audio Verified: Yes
- **Checks Applied:** Verbatim Preserved, Numbers & Measurements, Currencies & Quantities, Khmer Punctuation, English Proper Nouns, Audio Verified
- **Raw Lexical Transcript:** `ភាគខាងជើង ឬតំបន់ sentinel range មានភ្នំខ្ពស់ៗជាងគេនៃទ្វីបអង់តាក់ទិក គឺភ្នំ vinson massif ដែលមានកំពូលកម្ពស់ 4892 ម៉ែត្រ ភ្នំ mount vinson`
- **Audited Display Text:** `ភាគខាងជើង ឬតំបន់ Sentinel Range មានភ្នំខ្ពស់ៗជាងគេនៃទ្វីបអង់តាក់ទិក គឺភ្នំ Vinson Massif ដែលមានកំពូលកម្ពស់ 4,892 ម៉ែត្រ ភ្នំ Mount Vinson។`
- **QA Notes:** 1. Kept all spoken words unchanged. 2. Added a thousand comma to '4,892 ម៉ែត្រ'. 3. Capitalized English place names: Sentinel Range, Vinson Massif, and Mount Vinson. 4. Restored the sentence-final Khmer period '។'. 5. Verified foreign place-name boundaries against the audio.

### KH-FLEURS-007 — Operation Dragoon Invasion (Dates & Years)
- **Provenance:** FLEURS `test` `#1705` · Speaker: `male` · Duration: `11.28s` · Audio Verified: Yes
- **Checks Applied:** Verbatim Preserved, Dates & Times, Khmer Punctuation, Audio Verified
- **Raw Lexical Transcript:** `នៅថ្ងៃទី15 ខែសីហា ឆ្នាំ1940 ក្រុមសម្ព័ន្ធមិត្តបានឈ្លានពានភាគខាងត្បូងប្រទេសបារាំង ការឈ្លានពាននេះ ហៅថៅ ប្រតិបត្តិការនាគរាជ`
- **Audited Display Text:** `នៅថ្ងៃទី 15 ខែសីហា ឆ្នាំ 1940 ក្រុមសម្ព័ន្ធមិត្តបានឈ្លានពានភាគខាងត្បូងប្រទេសបារាំង ការឈ្លានពាននេះ ហៅថៅ “ប្រតិបត្តិការនាគរាជ”។`
- **QA Notes:** 1. Kept all spoken wording unchanged, including 'ហៅថៅ'. 2. Standardized date spacing in 'ថ្ងៃទី 15 ខែសីហា ឆ្នាំ 1940'. 3. Restored quotation marks around “ប្រតិបត្តិការនាគរាជ” and the final Khmer period '។'. 4. Checked the audio to confirm the clause pause before the quoted operation name.

### KH-FLEURS-015 — Bus Route to Cabo da Roca (Proper Nouns & English Terms)
- **Provenance:** FLEURS `test` `#1805` · Speaker: `female` · Duration: `13.26s` · Audio Verified: Yes
- **Checks Applied:** Verbatim Preserved, Numbers & Measurements, Khmer Punctuation, English Proper Nouns, Audio Verified
- **Raw Lexical Transcript:** `ឡានក្រុង scotturb 403 ធ្វើដំណើរយ៉ាងទៀងទាត់ទៅ sintra ដោយឈប់នៅត្រង់ cabo da roca`
- **Audited Display Text:** `ឡានក្រុង Scotturb 403 ធ្វើដំណើរយ៉ាងទៀងទាត់ទៅ Sintra ដោយឈប់នៅត្រង់ Cabo da Roca។`
- **QA Notes:** 1. Kept all spoken words unchanged. 2. Formatted bus route 'Scotturb 403' and place names 'Sintra' and 'Cabo da Roca'. 3. Added the sentence-final Khmer period '។'. 4. Checked the audio to verify the foreign route and place names.

### KH-FLEURS-018 — Plitvice Lakes National Park (Punctuation & Clause Boundaries)
- **Provenance:** FLEURS `test` `#1831` · Speaker: `male` · Duration: `15.60s` · Audio Verified: Yes
- **Checks Applied:** Verbatim Preserved, Khmer Punctuation, English Proper Nouns, Audio Verified
- **Raw Lexical Transcript:** `ឧទ្យានជាតិផ្លីតវ៉ាស លេខស៍ plitvice lakes គ្របដណ្ដប់ដោយព្រៃយ៉ាងក្រាស់ ជាពិសេសគឺពពួកដើមឈើខ្ពស់ៗ មានសំបកហ្មត់ល្អ និងលាយឡំដោយពពួកព្រៃឈើនៅតំបន់ភ្នំខ្ពស់ និងតំបន់ម៉េឌីទែរ៉ាណេ`
- **Audited Display Text:** `ឧទ្យានជាតិផ្លីតវ៉ាស លេខស៍ (Plitvice Lakes) គ្របដណ្ដប់ដោយព្រៃយ៉ាងក្រាស់ ជាពិសេសគឺពពួកដើមឈើខ្ពស់ៗ មានសំបកហ្មត់ល្អ និងលាយឡំដោយពពួកព្រៃឈើនៅតំបន់ភ្នំខ្ពស់ និងតំបន់ម៉េឌីទែរ៉ាណេ។`
- **QA Notes:** 1. Kept all spoken words unchanged. 2. Capitalized the parenthetical park name '(Plitvice Lakes)' and kept 'ខ្ពស់ៗ'. 3. Removed the trailing zero-width space after the Khmer period '។'. 4. Checked the audio to verify clause breaks across this long descriptive sentence.

### KH-FLEURS-021 — Asteroid Impact Inquiry (Questions & Intonation)
- **Provenance:** FLEURS `dev` `#1551` · Speaker: `male` · Duration: `12.84s` · Audio Verified: Yes
- **Checks Applied:** Verbatim Preserved, Khmer Punctuation, Audio Verified
- **Raw Lexical Transcript:** `ពួកគេកំពុងព្យាយាមធ្វើការកំណត់ថា តើការធ្លាក់បុកនេះមានទំហំធំប៉ុណ្ណា ហើយថាតើផែនដីនឹងរងប៉ះពាល់ដោយសារការធ្លាក់បុកនេះយ៉ាងដូចម្តេចខ្លះ`
- **Audited Display Text:** `ពួកគេកំពុងព្យាយាមធ្វើការកំណត់ថា តើការធ្លាក់បុកនេះមានទំហំធំប៉ុណ្ណា ហើយថាតើផែនដីនឹងរងប៉ះពាល់ដោយសារការធ្លាក់បុកនេះយ៉ាងដូចម្តេចខ្លះ។`
- **QA Notes:** 1. Kept all spoken words unchanged. 2. Recognized 'តើ' and 'ហើយថាតើ' here as indirect reported questions ('កំណត់ថា តើ...'). 3. Checked the audio to confirm statement intonation and ended with Khmer '។' instead of '?'.

### KH-FLEURS-026 — US Multiple Sclerosis Cases (Currencies & Quantities)
- **Provenance:** FLEURS `dev` `#1580` · Speaker: `male` · Duration: `14.34s` · Audio Verified: No
- **Checks Applied:** Verbatim Preserved, Numbers & Measurements, Currencies & Quantities, Khmer Punctuation, English Proper Nouns
- **Raw Lexical Transcript:** `នៅទូទាំងសហរដ្ឋអាមេរិក មានករណីជំងឺរមួលសាច់ដុំច្រើនកន្លែង ms ប្រមាណជា 400,000 ដែលធ្វើឱ្យវាក្លាយជាជំងឺសរសៃប្រសាទឈានមុខគេក្នុងចំណោមមនុស្សវ័យក្មេងនិងមនុស្សវ័យកណ្តាល`
- **Audited Display Text:** `នៅទូទាំងសហរដ្ឋអាមេរិក មានករណីជំងឺរមួលសាច់ដុំច្រើនកន្លែង (MS) ប្រមាណជា 400,000 ដែលធ្វើឱ្យវាក្លាយជាជំងឺសរសៃប្រសាទឈានមុខគេក្នុងចំណោមមនុស្សវ័យក្មេងនិងមនុស្សវ័យកណ្តាល។`
- **QA Notes:** 1. Kept all spoken words unchanged. 2. Verified the comma-grouped quantity '400,000'. 3. Capitalized the medical acronym inside parentheses as '(MS)'. 4. Removed stray zero-width spaces and restored the final Khmer period '។'.

---

## 5. Key Khmer Display-Text QA Observations

1. **Punctuation & Sentence Boundary Recovery (`R5`):** Raw ASR lexical output drops Khmer sentence-final `។` (Khan), question marks (`?`), clause breaks, and quotation marks. Restoring proper Khmer punctuation—without replacing `។` with ASCII `.`—immediately improves readability while keeping every spoken word verbatim (`R1`).
2. **Mixed-Script Normalization (`R2`, `R3`, `R4`, `R6`):** Real Cambodian speech frequently mixes Khmer grammar with Arabic numerals, years, currencies, measurements, and international English names/acronyms. Consistent casing, thousand separators (while avoiding commas in 4-digit years), and clean Unicode spacing prevent downstream display defects.
3. **Targeted On-Demand Audio Review (`R7`):** Listening to reference audio is reserved for genuine ambiguity—such as confirming rising question intonation (`?` vs. `។`), verifying spoken numerical figures/years, or checking long multi-clause boundaries—mirroring production linguistic QA workflows.

---

## 6. Attribution & License

- **Audio & Reference Transcripts:** Conneau et al. (2022), *FLEURS: Few-shot Learning Evaluation of Universal Representations of Speech*, Google Research (`google/fleurs`, `km_kh`), licensed under **CC-BY-4.0**.
- **Formatting Specification & QA Annotations:** See `STYLE_GUIDE.md` and `data/khmer_qa_portfolio.jsonl`.
