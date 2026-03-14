"""
Data cleaning pipeline for EMI collection call conversations.
Reads raw_conversations.jsonl, validates each conversation, and outputs
cleaned_conversations.jsonl and rejected_conversations.jsonl with rejection reasons.
"""

import json
import os
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# Constants (aligned with generate_raw_data.py)
# ---------------------------------------------------------------------------

VALID_LANGUAGES = {"hindi", "hinglish", "english"}
VALID_OUTCOMES = {"payment_committed", "callback_scheduled", "escalated", "no_resolution"}

INPUT_FILE = "raw_conversations.jsonl"
CLEANED_FILE = "cleaned_conversations.jsonl"
REJECTED_FILE = "rejected_conversations.jsonl"


# ---------------------------------------------------------------------------
# Validation helpers (each returns a rejection reason string or None)
# ---------------------------------------------------------------------------


def _has_empty_or_whitespace_turns(turns: list) -> bool:
    """Return True if any turn has empty or whitespace-only text."""
    if not isinstance(turns, list):
        return True
    for t in turns:
        if not isinstance(t, dict):
            continue
        text = t.get("text")
        if text is None:
            return True
        if not isinstance(text, str) or not text.strip():
            return True
    return False


def _has_duplicate_consecutive_turns(turns: list) -> bool:
    """Return True if two consecutive turns have same role and same text."""
    if not isinstance(turns, list) or len(turns) < 2:
        return False
    for i in range(len(turns) - 1):
        a, b = turns[i], turns[i + 1]
        if not (isinstance(a, dict) and isinstance(b, dict)):
            continue
        if a.get("role") == b.get("role") and a.get("text") == b.get("text"):
            return True
    return False


def _has_fewer_than_two_turns(turns: list) -> bool:
    """Return True if there are fewer than 2 turns."""
    if not isinstance(turns, list):
        return True
    return len(turns) < 2


def _has_invalid_metadata(conv: dict) -> bool:
    """Return True if metadata is missing, not a dict, or missing required keys."""
    meta = conv.get("metadata")
    if meta is None or not isinstance(meta, dict):
        return True
    if "call_duration_seconds" not in meta or "outcome" not in meta:
        return True
    return False


def _has_negative_or_zero_duration(conv: dict) -> bool:
    """Return True if call_duration_seconds is missing, not a number, or <= 0."""
    meta = conv.get("metadata")
    if not isinstance(meta, dict):
        return True
    duration = meta.get("call_duration_seconds")
    if duration is None:
        return True
    try:
        d = int(duration) if not isinstance(duration, (int, float)) else duration
        return d <= 0
    except (TypeError, ValueError):
        return True


def _has_missing_or_invalid_outcome(conv: dict) -> bool:
    """Return True if outcome is missing, null, or not in VALID_OUTCOMES."""
    meta = conv.get("metadata")
    if not isinstance(meta, dict):
        return True
    outcome = meta.get("outcome")
    if outcome is None:
        return True
    if not isinstance(outcome, str) or outcome.strip() not in VALID_OUTCOMES:
        return True
    return False


def validate_conversation(conv: Any) -> list[str]:
    """
    Run all quality checks on a conversation.
    Returns a list of rejection reasons; empty list means valid.
    """
    reasons = []

    if not isinstance(conv, dict):
        return ["invalid_record: not a JSON object"]

    turns = conv.get("turns")
    if _has_fewer_than_two_turns(turns):
        reasons.append("fewer_than_2_turns")
    if _has_empty_or_whitespace_turns(turns):
        reasons.append("empty_or_whitespace_turns")
    if _has_duplicate_consecutive_turns(turns):
        reasons.append("duplicate_consecutive_turns")

    if _has_invalid_metadata(conv):
        reasons.append("invalid_metadata")
    else:
        if _has_negative_or_zero_duration(conv):
            reasons.append("negative_or_zero_duration")
        if _has_missing_or_invalid_outcome(conv):
            reasons.append("missing_or_invalid_outcome")

    return reasons


# ---------------------------------------------------------------------------
# File I/O
# ---------------------------------------------------------------------------


def load_jsonl(path: str | Path) -> tuple[list[dict], list[str]]:
    """
    Read a JSONL file. Defensive: skip bad lines, report errors.
    Returns (list of parsed objects, list of error messages for skipped lines).
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")
    records = []
    errors = []
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line_no, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
                records.append(obj)
            except json.JSONDecodeError as e:
                errors.append(f"Line {line_no}: JSON decode error - {e}")
    return records, errors


def save_jsonl(records: list[dict], path: str | Path) -> None:
    """Write records as one JSON object per line. Creates parent dirs if needed."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")


# ---------------------------------------------------------------------------
# Main pipeline
# ---------------------------------------------------------------------------


def run_cleaning(
    input_path: str | Path = INPUT_FILE,
    cleaned_path: str | Path = CLEANED_FILE,
    rejected_path: str | Path = REJECTED_FILE,
) -> tuple[int, int, int, list[str]]:
    """
    Load raw data, validate, split into cleaned and rejected, and save.
    Returns (raw_count, cleaned_count, rejected_count, load_errors).
    """
    input_path = Path(input_path)
    cleaned_path = Path(cleaned_path)
    rejected_path = Path(rejected_path)

    # Load with error handling
    try:
        raw, load_errors = load_jsonl(input_path)
    except FileNotFoundError:
        raise

    cleaned = []
    rejected = []

    for conv in raw:
        reasons = validate_conversation(conv)
        if not reasons:
            cleaned.append(conv)
        else:
            # Add rejection_reason (single string, all reasons joined)
            rejected.append({
                **conv,
                "rejection_reason": "; ".join(reasons),
            })

    save_jsonl(cleaned, cleaned_path)
    save_jsonl(rejected, rejected_path)

    return len(raw), len(cleaned), len(rejected), load_errors


def main() -> None:
    """Entry point: run pipeline and print summary counts."""
    script_dir = Path(__file__).resolve().parent
    input_file = script_dir / INPUT_FILE
    cleaned_file = script_dir / CLEANED_FILE
    rejected_file = script_dir / REJECTED_FILE

    print("Clean data pipeline")
    print("-" * 40)

    try:
        raw_count, cleaned_count, rejected_count, load_errors = run_cleaning(
            input_path=input_file,
            cleaned_path=cleaned_file,
            rejected_path=rejected_file,
        )
    except FileNotFoundError as e:
        print(f"Error: {e}")
        print(f"Ensure {INPUT_FILE} exists in {script_dir}")
        return

    for err in load_errors:
        print(f"Warning: {err}")

    print(f"Input file:        {input_file.name}")
    print(f"Total read:        {raw_count}")
    print(f"Cleaned (valid):   {cleaned_count}  -> {cleaned_file.name}")
    print(f"Rejected:          {rejected_count}  -> {rejected_file.name}")
    if raw_count:
        pct_clean = 100.0 * cleaned_count / raw_count
        pct_rej = 100.0 * rejected_count / raw_count
        print(f"Percent cleaned:   {pct_clean:.1f}%")
        print(f"Percent rejected:  {pct_rej:.1f}%")
    print("-" * 40)
    print("Done.")


if __name__ == "__main__":
    main()
