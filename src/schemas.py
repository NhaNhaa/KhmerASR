"""Pydantic v2 data contracts for the Khmer ASR Linguistic QA Portfolio."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

CategoryLiteral = Literal[
    "numbers_and_measurements",
    "dates_and_years",
    "proper_nouns_and_english",
    "punctuation_and_clauses",
    "questions_and_intonation",
    "currencies_and_quantities",
]

SpeakerGenderLiteral = Literal["male", "female", "other"]
SplitLiteral = Literal["dev", "test"]
ReviewStatusLiteral = Literal["pre_audited", "native_verified"]

VALID_CATEGORIES: tuple[str, ...] = (
    "numbers_and_measurements",
    "dates_and_years",
    "proper_nouns_and_english",
    "punctuation_and_clauses",
    "questions_and_intonation",
    "currencies_and_quantities",
)

CATEGORY_LABELS: dict[str, str] = {
    "numbers_and_measurements": "Numbers & Measurements",
    "dates_and_years": "Dates & Years",
    "proper_nouns_and_english": "Proper Nouns & English Terms",
    "punctuation_and_clauses": "Punctuation & Clause Boundaries",
    "questions_and_intonation": "Questions & Intonation",
    "currencies_and_quantities": "Currencies & Quantities",
}

VALID_RULE_TAGS: tuple[str, ...] = (
    "R1_verbatim",
    "R2_numbers",
    "R3_currencies",
    "R4_dates_times",
    "R5_khmer_punct",
    "R6_proper_nouns",
    "R7_audio_disambig",
)

RULE_LABELS: dict[str, str] = {
    "R1_verbatim": "R1 · Verbatim Preservation",
    "R2_numbers": "R2 · Numbers & Measurements",
    "R3_currencies": "R3 · Currencies & Quantities",
    "R4_dates_times": "R4 · Dates & Times",
    "R5_khmer_punct": "R5 · Khmer Punctuation & Unicode",
    "R6_proper_nouns": "R6 · English Terms & Proper Nouns",
    "R7_audio_disambig": "R7 · On-Demand Audio Disambiguation",
}

RULE_DISPLAY_NAMES: dict[str, str] = {
    "R1_verbatim": "Verbatim Preserved",
    "R2_numbers": "Numbers & Measurements",
    "R3_currencies": "Currencies & Quantities",
    "R4_dates_times": "Dates & Times",
    "R5_khmer_punct": "Khmer Punctuation",
    "R6_proper_nouns": "English Proper Nouns",
    "R7_audio_disambig": "Audio Verified",
}

CLIP_TITLES: dict[str, str] = {
    "KH-FLEURS-001": "Dam Water Flow",
    "KH-FLEURS-002": "Mount Vinson Elevation",
    "KH-FLEURS-003": "Fire Rescue Night Report",
    "KH-FLEURS-004": "Sleep Interruption Duration",
    "KH-FLEURS-005": "Bridge Height & Construction",
    "KH-FLEURS-006": "Endangered Heritage Site",
    "KH-FLEURS-007": "Operation Dragoon Invasion",
    "KH-FLEURS-008": "Seasonal Flood Dam History",
    "KH-FLEURS-009": "Haiti Historical Outbreak",
    "KH-FLEURS-010": "Cruise Visa Exemption",
    "KH-FLEURS-011": "Martelly Election Ranking",
    "KH-FLEURS-012": "Stanley Island Bank Location",
    "KH-FLEURS-013": "Haiti Election Council Oath",
    "KH-FLEURS-014": "Tourist Incident Report",
    "KH-FLEURS-015": "Bus Route to Cabo da Roca",
    "KH-FLEURS-016": "Small Japanese District Buses",
    "KH-FLEURS-017": "Interstate Tax & Customs Law",
    "KH-FLEURS-018": "Plitvice Lakes National Park",
    "KH-FLEURS-019": "Wild Cats & Small Prey",
    "KH-FLEURS-020": "Women Travelers Advisory",
    "KH-FLEURS-021": "Asteroid Impact Inquiry",
    "KH-FLEURS-022": "Ocean vs. Plateau Crust",
    "KH-FLEURS-023": "Red Cabbage Acid-Base Test",
    "KH-FLEURS-024": "Earth Motion Tag Question",
    "KH-FLEURS-025": "Festival Camping Advice",
    "KH-FLEURS-026": "US Multiple Sclerosis Cases",
    "KH-FLEURS-027": "Canaan Timber Scarcity",
    "KH-FLEURS-028": "Belgian Hot Chocolate & Juice",
    "KH-FLEURS-029": "Traveler Tax Savings",
    "KH-FLEURS-030": "Falkland Islands Pound",
}


def format_clip_option(entry_id: str, clip_number: int) -> str:
    """Format a user-friendly dropdown label: 'Clip N · Word-Only Topic'."""
    topic = CLIP_TITLES.get(entry_id, entry_id)
    return f"Clip {clip_number} · {topic}"


class PortfolioEntry(BaseModel):
    """Canonical record for a single audited Khmer ASR display-text QA sample."""

    id: str = Field(..., pattern=r"^KH-FLEURS-\d{3}$")
    fleurs_id: int = Field(..., ge=0)
    split: SplitLiteral
    speaker_gender: SpeakerGenderLiteral
    duration_sec: float = Field(..., gt=0.0, le=120.0)
    audio_path: str = Field(..., min_length=1)
    category: CategoryLiteral
    lexical_transcript: str = Field(..., min_length=1)
    display_text: str = Field(..., min_length=1)
    rule_tags: list[str] = Field(..., min_length=1)
    audio_needed: bool
    qa_note: str = Field(..., min_length=10)
    review_status: ReviewStatusLiteral = "pre_audited"

    @field_validator("audio_path")
    @classmethod
    def validate_audio_path(cls, value: str) -> str:
        if "\\" in value:
            raise ValueError("audio_path must use POSIX forward slashes")
        if not value.startswith("data/audio/") or not value.endswith(".wav"):
            raise ValueError("audio_path must point to data/audio/*.wav")
        return value

    @field_validator("lexical_transcript", "display_text", "qa_note")
    @classmethod
    def strip_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("field must not be blank")
        return cleaned

    @field_validator("rule_tags")
    @classmethod
    def validate_rule_tags(cls, tags: list[str]) -> list[str]:
        seen: list[str] = []
        for tag in tags:
            if tag not in VALID_RULE_TAGS:
                raise ValueError(f"Unknown rule tag: {tag}")
            if tag not in seen:
                seen.append(tag)
        if "R1_verbatim" not in seen:
            raise ValueError("Every entry must include R1_verbatim")
        return seen


class HygieneFinding(BaseModel):
    """A single read-only audit finding discovered during integrity validation."""

    entry_id: str
    severity: Literal["error", "warning"]
    code: str
    message: str


class PortfolioSummary(BaseModel):
    """Aggregated portfolio statistics for dashboards and QA audit reports."""

    total_entries: int
    total_duration_sec: float
    avg_duration_sec: float
    min_duration_sec: float
    max_duration_sec: float
    audio_needed_count: int
    audio_needed_pct: float
    gender_counts: dict[str, int]
    split_counts: dict[str, int]
    category_counts: dict[str, int]
    rule_tag_counts: dict[str, int]
    review_status_counts: dict[str, int]
    error_count: int
    warning_count: int
