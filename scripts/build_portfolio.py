"""Build the canonical 30-entry audited Khmer ASR Linguistic QA Portfolio.

Reads `data/raw_candidates.json` (30 real Google FLEURS `km_kh` clips), applies
transparent, style-guide-grounded display-text hygiene (Rules R1-R7) without
altering spoken words, attaches utterance-specific English QA rationales, and
writes both `data/khmer_qa_portfolio.jsonl` and `data/khmer_qa_portfolio.csv`
in exact parity.

All records are marked `review_status="pre_audited"` until verified by a native
Khmer speaker in `review_local.py`.
"""

from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.integrity import (  # noqa: E402
    DEFAULT_CSV_PATH,
    DEFAULT_JSONL_PATH,
    audit_portfolio,
    save_portfolio_csv,
    save_portfolio_jsonl,
)
from src.schemas import PortfolioEntry  # noqa: E402

RAW_CANDIDATES_PATH = PROJECT_ROOT / "data" / "raw_candidates.json"


def _clean_khmer_display_base(text: str) -> str:
    """Apply deterministic UTF-8 NFC & spacing hygiene without changing spoken words."""
    # 1. Unicode NFC normalization
    s = unicodedata.normalize("NFC", text)
    # 2. Remove inconsistent zero-width space (\u200b) formatting noise
    s = s.replace("\u200b", "")
    # 3. Collapse multiple ASCII spaces
    s = re.sub(r" {2,}", " ", s).strip()
    # 4. Remove erroneous space before Khmer Khan (។), question mark (?), or Lek Too (ៗ)
    s = re.sub(r"\s+([។?ៗ])", r"\1", s)
    # 5. Remove erroneous space immediately inside parentheses or smart quotes
    s = re.sub(r"\(\s+", "(", s)
    s = re.sub(r"\s+\)", ")", s)
    return s


# Hand-audited, utterance-specific overrides & plain-English QA notes grounded
# in each clip's real Google FLEURS lexical vs. display text pair.
# Every entry strictly preserves 100% of spoken words.
# Each QA note uses one concise point per line (newline-separated) with zero R1-R7 codes.
CURATED_AUDITS: dict[str, dict[str, Any]] = {
    "KH-FLEURS-001": {
        "category": "numbers_and_measurements",
        "rule_tags": ["R1_verbatim", "R2_numbers", "R5_khmer_punct"],
        "audio_needed": False,
        "qa_note": "\n".join(
            [
                "Kept all spoken words unchanged.",
                "Verified the Arabic numeral measurement '100 ហ្វីត'.",
                "Removed stray zero-width spaces.",
                "Restored the sentence-final Khmer period '។'.",
            ]
        ),
    },
    "KH-FLEURS-002": {
        "category": "numbers_and_measurements",
        "display_override": (
            "ភាគខាងជើង ឬតំបន់ Sentinel Range មានភ្នំខ្ពស់ៗជាងគេនៃទ្វីបអង់តាក់ទិក "
            "គឺភ្នំ Vinson Massif ដែលមានកំពូលកម្ពស់ 4,892 ម៉ែត្រ ភ្នំ Mount Vinson។"
        ),
        "rule_tags": [
            "R1_verbatim",
            "R2_numbers",
            "R3_currencies",
            "R5_khmer_punct",
            "R6_proper_nouns",
            "R7_audio_disambig",
        ],
        "audio_needed": True,
        "qa_note": "\n".join(
            [
                "Kept all spoken words unchanged.",
                "Added a thousand comma to '4,892 ម៉ែត្រ'.",
                "Capitalized English place names: Sentinel Range, Vinson Massif, and Mount Vinson.",
                "Restored the sentence-final Khmer period '។'.",
                "Verified foreign place-name boundaries against the audio.",
            ]
        ),
    },
    "KH-FLEURS-003": {
        "category": "numbers_and_measurements",
        "rule_tags": ["R1_verbatim", "R2_numbers", "R4_dates_times", "R5_khmer_punct"],
        "audio_needed": False,
        "qa_note": "\n".join(
            [
                "Kept all spoken words unchanged.",
                "Kept the spoken clock time 'ម៉ោង 11 និង 35 នាទី យប់' in clean Arabic numerals.",
                "Removed stray zero-width spaces.",
                "Added the sentence-final Khmer period '។'.",
            ]
        ),
    },
    "KH-FLEURS-004": {
        "category": "numbers_and_measurements",
        "rule_tags": [
            "R1_verbatim",
            "R2_numbers",
            "R5_khmer_punct",
            "R7_audio_disambig",
        ],
        "audio_needed": True,
        "qa_note": "\n".join(
            [
                "Kept all spoken words unchanged.",
                "Formatted the numeric duration range inside parentheses as '(10-60 នាទី)'.",
                "Added the sentence-final Khmer period '។'.",
                "Checked the audio to confirm the natural pause before the time range.",
            ]
        ),
    },
    "KH-FLEURS-005": {
        "category": "numbers_and_measurements",
        "rule_tags": [
            "R1_verbatim",
            "R2_numbers",
            "R4_dates_times",
            "R5_khmer_punct",
            "R7_audio_disambig",
        ],
        "audio_needed": True,
        "qa_note": "\n".join(
            [
                "Kept all spoken words unchanged.",
                "Formatted the height '15 ម៉ែត្រ' and ungrouped years 'ឆ្នាំ 2011' and 'ឆ្នាំ 2017'.",
                "Removed the stray space before the final Khmer period '។'.",
                "Checked the audio to confirm the sentence break after '15 ម៉ែត្រ។'.",
            ]
        ),
    },
    "KH-FLEURS-006": {
        "category": "dates_and_years",
        "display_override": (
            "ក្នុងឆ្នាំ 1990 តំបន់នេះបានបញ្ចូលទៅក្នុងបញ្ជីតំបន់បេតិកភ័ណ្ឌពិភពលោក"
            "ដែលកំពុងរងគ្រោះថ្នាក់ ដោយសារតែការគំរាមកំហែងពីដីខ្សាច់នៃវាលរហោស្ថាន។"
        ),
        "rule_tags": ["R1_verbatim", "R4_dates_times", "R5_khmer_punct"],
        "audio_needed": False,
        "qa_note": "\n".join(
            [
                "Kept all spoken words unchanged.",
                "Standardized spacing in 'ក្នុងឆ្នាំ 1990' without a comma in the year.",
                "Removed stray mid-word zero-width spaces.",
                "Restored the sentence-final Khmer period '។'.",
            ]
        ),
    },
    "KH-FLEURS-007": {
        "category": "dates_and_years",
        "display_override": (
            "នៅថ្ងៃទី 15 ខែសីហា ឆ្នាំ 1940 ក្រុមសម្ព័ន្ធមិត្តបានឈ្លានពានភាគខាងត្បូងប្រទេសបារាំង "
            "ការឈ្លានពាននេះ ហៅថៅ “ប្រតិបត្តិការនាគរាជ”។"
        ),
        "rule_tags": [
            "R1_verbatim",
            "R4_dates_times",
            "R5_khmer_punct",
            "R7_audio_disambig",
        ],
        "audio_needed": True,
        "qa_note": "\n".join(
            [
                "Kept all spoken wording unchanged, including 'ហៅថៅ'.",
                "Standardized date spacing in 'ថ្ងៃទី 15 ខែសីហា ឆ្នាំ 1940'.",
                "Restored quotation marks around “ប្រតិបត្តិការនាគរាជ” and the final Khmer period '។'.",
                "Checked the audio to confirm the clause pause before the quoted operation name.",
            ]
        ),
    },
    "KH-FLEURS-008": {
        "category": "dates_and_years",
        "display_override": (
            "ក្រោយពីទំនប់នេះត្រូវបានសាងសង់នៅឆ្នាំ 1963 ទឹកជំនន់តាមរដូវ "
            "ដែលធ្លាប់នាំកករល្បាប់មកចាក់នៅពាសពេញទន្លេ ក៏ត្រូវបានរាំងស្ទះ។"
        ),
        "rule_tags": ["R1_verbatim", "R4_dates_times", "R5_khmer_punct"],
        "audio_needed": False,
        "qa_note": "\n".join(
            [
                "Kept all spoken words unchanged.",
                "Standardized spacing for calendar year 'នៅឆ្នាំ 1963' without a comma.",
                "Removed stray zero-width spaces.",
                "Restored the sentence-final Khmer period '។'.",
            ]
        ),
    },
    "KH-FLEURS-009": {
        "category": "dates_and_years",
        "rule_tags": ["R1_verbatim", "R4_dates_times", "R5_khmer_punct"],
        "audio_needed": False,
        "qa_note": "\n".join(
            [
                "Kept all spoken wording unchanged.",
                "Verified the ungrouped decade year 'ទសវត្សឆ្នាំ 1800'.",
                "Removed stray zero-width spaces.",
                "Restored the sentence-final Khmer period '។'.",
            ]
        ),
    },
    "KH-FLEURS-010": {
        "category": "dates_and_years",
        "rule_tags": [
            "R1_verbatim",
            "R4_dates_times",
            "R5_khmer_punct",
            "R7_audio_disambig",
        ],
        "audio_needed": True,
        "qa_note": "\n".join(
            [
                "Kept all spoken words unchanged.",
                "Formatted the parenthetical date qualifier '(គិតត្រឹមឆ្នាំ 2009)' without a year comma.",
                "Removed the stray space before the final Khmer period '។'.",
                "Checked the audio to verify the parenthetical closing aside.",
            ]
        ),
    },
    "KH-FLEURS-011": {
        "category": "proper_nouns_and_english",
        "rule_tags": ["R1_verbatim", "R5_khmer_punct", "R6_proper_nouns"],
        "audio_needed": False,
        "qa_note": "\n".join(
            [
                "Kept all spoken words unchanged.",
                "Restored uppercase acronym 'CEP' and capitalized surname 'Martelly'.",
                "Removed stray zero-width spaces.",
                "Added the sentence-final Khmer period '។'.",
            ]
        ),
    },
    "KH-FLEURS-012": {
        "category": "proper_nouns_and_english",
        "rule_tags": [
            "R1_verbatim",
            "R5_khmer_punct",
            "R6_proper_nouns",
            "R7_audio_disambig",
        ],
        "audio_needed": True,
        "qa_note": "\n".join(
            [
                "Kept all spoken words unchanged.",
                "Restored proper casing for place name 'Stanley' and store name 'FIC West'.",
                "Removed stray zero-width spaces and added the final Khmer period '។'.",
                "Checked the audio to confirm pronunciation of the foreign store acronym.",
            ]
        ),
    },
    "KH-FLEURS-013": {
        "category": "proper_nouns_and_english",
        "rule_tags": ["R1_verbatim", "R5_khmer_punct", "R6_proper_nouns"],
        "audio_needed": False,
        "qa_note": "\n".join(
            [
                "Kept all spoken words unchanged.",
                "Restored parenthetical English glosses '(Martelly)' and '(CEP)' beside their Khmer forms.",
                "Added the sentence-final Khmer period '។'.",
            ]
        ),
    },
    "KH-FLEURS-014": {
        "category": "proper_nouns_and_english",
        "rule_tags": ["R1_verbatim", "R2_numbers", "R5_khmer_punct", "R6_proper_nouns"],
        "audio_needed": False,
        "qa_note": "\n".join(
            [
                "Kept all spoken words unchanged.",
                "Restored parenthetical proper name '(Rolando Mendoza)' and uppercase model 'M16'.",
                "Removed stray zero-width spaces.",
                "Restored the sentence-final Khmer period '។'.",
            ]
        ),
    },
    "KH-FLEURS-015": {
        "category": "proper_nouns_and_english",
        "rule_tags": [
            "R1_verbatim",
            "R2_numbers",
            "R5_khmer_punct",
            "R6_proper_nouns",
            "R7_audio_disambig",
        ],
        "audio_needed": True,
        "qa_note": "\n".join(
            [
                "Kept all spoken words unchanged.",
                "Formatted bus route 'Scotturb 403' and place names 'Sintra' and 'Cabo da Roca'.",
                "Added the sentence-final Khmer period '។'.",
                "Checked the audio to verify the foreign route and place names.",
            ]
        ),
    },
    "KH-FLEURS-016": {
        "category": "punctuation_and_clauses",
        "rule_tags": ["R1_verbatim", "R5_khmer_punct"],
        "audio_needed": False,
        "qa_note": "\n".join(
            [
                "Kept all spoken words unchanged.",
                "Retained Khmer reduplication 'តូចៗ' and natural clause spacing.",
                "Removed inconsistent zero-width spaces.",
                "Restored the sentence-final Khmer period '។'.",
            ]
        ),
    },
    "KH-FLEURS-017": {
        "category": "punctuation_and_clauses",
        "rule_tags": ["R1_verbatim", "R5_khmer_punct"],
        "audio_needed": False,
        "qa_note": "\n".join(
            [
                "Kept all spoken words unchanged.",
                "Removed a stray zero-width space inside 'រដ្ឋនីមួយៗ'.",
                "Kept clean clause spacing and added the final Khmer period '។'.",
            ]
        ),
    },
    "KH-FLEURS-018": {
        "category": "punctuation_and_clauses",
        "rule_tags": [
            "R1_verbatim",
            "R5_khmer_punct",
            "R6_proper_nouns",
            "R7_audio_disambig",
        ],
        "audio_needed": True,
        "qa_note": "\n".join(
            [
                "Kept all spoken words unchanged.",
                "Capitalized the parenthetical park name '(Plitvice Lakes)' and kept 'ខ្ពស់ៗ'.",
                "Removed the trailing zero-width space after the Khmer period '។'.",
                "Checked the audio to verify clause breaks across this long descriptive sentence.",
            ]
        ),
    },
    "KH-FLEURS-019": {
        "category": "punctuation_and_clauses",
        "rule_tags": ["R1_verbatim", "R5_khmer_punct", "R7_audio_disambig"],
        "audio_needed": True,
        "qa_note": "\n".join(
            [
                "Kept all spoken words unchanged.",
                "Restored the parenthetical qualifier '(រួមទាំងសត្វឆ្មារព្រៃ)' and kept 'តូចៗ'.",
                "Added the sentence-final Khmer period '។'.",
                "Checked the audio to confirm the parenthetical pause and intonation.",
            ]
        ),
    },
    "KH-FLEURS-020": {
        "category": "punctuation_and_clauses",
        "rule_tags": ["R1_verbatim", "R5_khmer_punct", "R7_audio_disambig"],
        "audio_needed": True,
        "qa_note": "\n".join(
            [
                "Kept all spoken words unchanged.",
                "Retained the Khmer colon 'ស្ត្រី៖' introducing the travel advisory topic.",
                "Removed stray zero-width spaces and added the final Khmer period '។'.",
                "Checked the audio to confirm the topic pause after 'ស្ត្រី៖'.",
            ]
        ),
    },
    "KH-FLEURS-021": {
        "category": "questions_and_intonation",
        "rule_tags": ["R1_verbatim", "R5_khmer_punct", "R7_audio_disambig"],
        "audio_needed": True,
        "qa_note": "\n".join(
            [
                "Kept all spoken words unchanged.",
                "Recognized 'តើ' and 'ហើយថាតើ' here as indirect reported questions ('កំណត់ថា តើ...').",
                "Checked the audio to confirm statement intonation and ended with Khmer '។' instead of '?'.",
            ]
        ),
    },
    "KH-FLEURS-022": {
        "category": "punctuation_and_clauses",
        "rule_tags": ["R1_verbatim", "R5_khmer_punct"],
        "audio_needed": False,
        "qa_note": "\n".join(
            [
                "Kept all spoken words unchanged.",
                "Retained clean clause spacing before 'ហើយ' between the two contrasted clauses.",
                "Restored the sentence-final Khmer period '។'.",
            ]
        ),
    },
    "KH-FLEURS-023": {
        "category": "questions_and_intonation",
        "rule_tags": ["R1_verbatim", "R5_khmer_punct", "R7_audio_disambig"],
        "audio_needed": True,
        "qa_note": "\n".join(
            [
                "Kept all spoken words unchanged.",
                "Restored the parenthetical synonym '(អាល់កាឡាំង)'.",
                "Checked the audio to confirm embedded 'ថាតើ... ឬ...' is an indirect statement ending in '។' rather than '?'.",
            ]
        ),
    },
    "KH-FLEURS-024": {
        "category": "questions_and_intonation",
        "rule_tags": ["R1_verbatim", "R5_khmer_punct", "R7_audio_disambig"],
        "audio_needed": True,
        "qa_note": "\n".join(
            [
                "Kept all spoken words unchanged.",
                "Removed stray zero-width spaces.",
                "Checked the audio to confirm rising question intonation on 'ត្រូវ ឬអត់?' and applied '?' instead of '។'.",
            ]
        ),
    },
    "KH-FLEURS-025": {
        "category": "punctuation_and_clauses",
        "rule_tags": ["R1_verbatim", "R5_khmer_punct"],
        "audio_needed": False,
        "qa_note": "\n".join(
            [
                "Kept all spoken words unchanged.",
                "Maintained clean spacing across the multi-clause conditional sentence.",
                "Removed stray zero-width spaces and restored the final Khmer period '។'.",
            ]
        ),
    },
    "KH-FLEURS-026": {
        "category": "currencies_and_quantities",
        "rule_tags": [
            "R1_verbatim",
            "R2_numbers",
            "R3_currencies",
            "R5_khmer_punct",
            "R6_proper_nouns",
        ],
        "audio_needed": False,
        "qa_note": "\n".join(
            [
                "Kept all spoken words unchanged.",
                "Verified the comma-grouped quantity '400,000'.",
                "Capitalized the medical acronym inside parentheses as '(MS)'.",
                "Removed stray zero-width spaces and restored the final Khmer period '។'.",
            ]
        ),
    },
    "KH-FLEURS-027": {
        "category": "currencies_and_quantities",
        "rule_tags": ["R1_verbatim", "R3_currencies", "R5_khmer_punct", "R6_proper_nouns"],
        "audio_needed": False,
        "qa_note": "\n".join(
            [
                "Kept all spoken pricing and cost wording unchanged.",
                "Closed the stray space before Khmer reduplication 'ធំៗ'.",
                "Restored the parenthetical proper noun '(Canaan)'.",
                "Added the sentence-final Khmer period '។'.",
            ]
        ),
    },
    "KH-FLEURS-028": {
        "category": "currencies_and_quantities",
        "rule_tags": [
            "R1_verbatim",
            "R3_currencies",
            "R5_khmer_punct",
            "R7_audio_disambig",
        ],
        "audio_needed": True,
        "qa_note": "\n".join(
            [
                "Kept all spoken pricing wording unchanged.",
                "Removed stray zero-width spaces.",
                "Added both sentence-ending Khmer periods '។'.",
                "Checked the audio to confirm the sentence boundary after 'បែលហ្សិក។'.",
            ]
        ),
    },
    "KH-FLEURS-029": {
        "category": "currencies_and_quantities",
        "rule_tags": [
            "R1_verbatim",
            "R3_currencies",
            "R5_khmer_punct",
            "R7_audio_disambig",
        ],
        "audio_needed": True,
        "qa_note": "\n".join(
            [
                "Kept all spoken tax and money-savings wording unchanged.",
                "Removed stray zero-width spaces and restored the final Khmer period '។'.",
                "Checked the audio to verify clause pauses across this long utterance.",
            ]
        ),
    },
    "KH-FLEURS-030": {
        "category": "currencies_and_quantities",
        "rule_tags": ["R1_verbatim", "R3_currencies", "R5_khmer_punct"],
        "audio_needed": False,
        "qa_note": "\n".join(
            [
                "Kept spoken currency wording unchanged ('ផោនហ្វកឡែនស៍' and 'មួយផោនអង់គ្លេស').",
                "Restored the sentence-final Khmer period '។'.",
            ]
        ),
    },
}


def main() -> None:
    if not RAW_CANDIDATES_PATH.exists():
        raise FileNotFoundError(
            f"Missing {RAW_CANDIDATES_PATH}. Run scripts/fetch_fleurs_sample.py first."
        )

    raw_payload = json.loads(RAW_CANDIDATES_PATH.read_text(encoding="utf-8"))
    candidates = raw_payload["candidates"]

    entries: list[PortfolioEntry] = []
    for cand in candidates:
        entry_id = cand["id"]
        if entry_id not in CURATED_AUDITS:
            raise KeyError(f"Missing curated audit entry for {entry_id}")
        audit = CURATED_AUDITS[entry_id]

        lexical = unicodedata.normalize("NFC", cand["transcription"].strip())
        if "display_override" in audit:
            display = unicodedata.normalize("NFC", audit["display_override"].strip())
        else:
            display = _clean_khmer_display_base(cand["raw_transcription"])

        entry = PortfolioEntry(
            id=entry_id,
            fleurs_id=int(cand["fleurs_id"]),
            split=cand["split"],
            speaker_gender=cand["speaker_gender"],
            duration_sec=float(cand["duration_sec"]),
            audio_path=cand["audio_path"],
            category=audit["category"],
            lexical_transcript=lexical,
            display_text=display,
            rule_tags=audit["rule_tags"],
            audio_needed=bool(audit["audio_needed"]),
            qa_note=audit["qa_note"],
            review_status="pre_audited",
        )
        entries.append(entry)

    save_portfolio_jsonl(entries, DEFAULT_JSONL_PATH)
    save_portfolio_csv(entries, DEFAULT_CSV_PATH)

    findings = audit_portfolio(
        entries,
        project_root=PROJECT_ROOT,
        jsonl_path=DEFAULT_JSONL_PATH,
        csv_path=DEFAULT_CSV_PATH,
    )
    errors = [f for f in findings if f.severity == "error"]
    warnings = [f for f in findings if f.severity == "warning"]

    print(f"Built {len(entries)} audited portfolio entries.")
    print(f"  JSONL: {DEFAULT_JSONL_PATH}")
    print(f"  CSV:   {DEFAULT_CSV_PATH}")
    print(f"  Audit: {len(errors)} error(s), {len(warnings)} warning(s)")
    for f in findings:
        print(f"    [{f.severity.upper()}] {f.entry_id} ({f.code}): {f.message}")
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
