"""
Quality report for EMI collection call conversation datasets.
Reads raw, cleaned, and rejected JSONL files and prints summary statistics.
"""

import json
from collections import Counter
from pathlib import Path
from statistics import fmean

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

RAW_FILE = "raw_conversations.jsonl"
CLEANED_FILE = "cleaned_conversations.jsonl"
REJECTED_FILE = "rejected_conversations.jsonl"


# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------


def load_jsonl_safe(path: Path) -> list[dict]:
    """
    Load JSONL file. Returns list of dicts; skips bad lines and empty file.
    Does not raise; returns empty list on missing file or read errors.
    """
    if not path.exists():
        return []
    records = []
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
    except OSError:
        pass
    return records


def count_turns(conv: dict) -> int:
    """Return number of turns; 0 if missing or invalid."""
    turns = conv.get("turns")
    if isinstance(turns, list):
        return len(turns)
    return 0


def get_language(conv: dict) -> str:
    """Return language key or 'unknown'."""
    lang = conv.get("language")
    if isinstance(lang, str) and lang.strip():
        return lang.strip().lower()
    return "unknown"


def get_outcome(conv: dict) -> str:
    """Return outcome from metadata or 'missing'."""
    meta = conv.get("metadata")
    if not isinstance(meta, dict):
        return "missing"
    outcome = meta.get("outcome")
    if outcome is None or (isinstance(outcome, str) and not outcome.strip()):
        return "missing"
    if isinstance(outcome, str):
        return outcome.strip()
    return "invalid"


def get_rejection_reasons(rejected: list[dict]) -> Counter:
    """
    Parse rejection_reason from each rejected record.
    One record can have multiple reasons (separated by ';'); count each.
    """
    counter = Counter()
    for conv in rejected:
        reason_str = conv.get("rejection_reason") or ""
        for part in reason_str.split(";"):
            part = part.strip()
            if part:
                counter[part] += 1
    return counter


# ---------------------------------------------------------------------------
# Report printing
# ---------------------------------------------------------------------------


def print_section(title: str) -> None:
    print()
    print("=" * 60)
    print(title)
    print("=" * 60)


def print_counts(raw: list, cleaned: list, rejected: list) -> None:
    """Print total counts for raw, cleaned, rejected."""
    print_section("TOTAL COUNTS")
    total_raw = len(raw)
    total_cleaned = len(cleaned)
    total_rejected = len(rejected)
    print(f"  Raw:              {total_raw:>6}")
    print(f"  Cleaned:          {total_cleaned:>6}")
    print(f"  Rejected:         {total_rejected:>6}")
    if total_raw:
        print(f"  Cleaned %:        {100 * total_cleaned / total_raw:>5.1f}%")
        print(f"  Rejected %:      {100 * total_rejected / total_raw:>5.1f}%")


def print_rejection_distribution(rejected: list) -> None:
    """Print rejection reason counts and percentages."""
    print_section("REJECTION REASON DISTRIBUTION")
    if not rejected:
        print("  (No rejected conversations)")
        return
    reasons = get_rejection_reasons(rejected)
    total = sum(reasons.values())
    # Sort by count descending
    for reason, count in reasons.most_common():
        pct = 100 * count / total if total else 0
        print(f"  {reason:<35} {count:>4}  ({pct:>5.1f}%)")
    print(f"  {'(Total reason occurrences)':<35} {total:>4}")


def print_language_distribution(raw: list, cleaned: list) -> None:
    """Print language distribution before and after cleaning."""
    print_section("LANGUAGE DISTRIBUTION")
    lang_raw = Counter(get_language(c) for c in raw)
    lang_cleaned = Counter(get_language(c) for c in cleaned)
    all_keys = sorted(set(lang_raw) | set(lang_cleaned))
    print("  Language    |  Raw (count)   Raw (%)   |  Cleaned (count)  Cleaned (%)")
    print("  " + "-" * 58)
    n_raw = len(raw)
    n_cleaned = len(cleaned)
    for key in all_keys:
        r_c = lang_raw[key]
        c_c = lang_cleaned[key]
        r_pct = 100 * r_c / n_raw if n_raw else 0
        c_pct = 100 * c_c / n_cleaned if n_cleaned else 0
        print(f"  {key:<10}  |  {r_c:>10}   {r_pct:>6.1f}%   |  {c_c:>10}   {c_pct:>6.1f}%")


def print_outcome_distribution(raw: list, cleaned: list) -> None:
    """Print outcome distribution before and after cleaning."""
    print_section("OUTCOME DISTRIBUTION")
    out_raw = Counter(get_outcome(c) for c in raw)
    out_cleaned = Counter(get_outcome(c) for c in cleaned)
    all_keys = sorted(set(out_raw) | set(out_cleaned))
    print("  Outcome              |  Raw (count)   Raw (%)   |  Cleaned (count)  Cleaned (%)")
    print("  " + "-" * 62)
    n_raw = len(raw)
    n_cleaned = len(cleaned)
    for key in all_keys:
        r_c = out_raw[key]
        c_c = out_cleaned[key]
        r_pct = 100 * r_c / n_raw if n_raw else 0
        c_pct = 100 * c_c / n_cleaned if n_cleaned else 0
        print(f"  {key:<20}  |  {r_c:>10}   {r_pct:>6.1f}%   |  {c_c:>10}   {c_pct:>6.1f}%")


def print_avg_turns(raw: list, cleaned: list) -> None:
    """Print average turns per conversation before and after cleaning."""
    print_section("AVERAGE TURNS PER CONVERSATION")
    if not raw:
        raw_avg = 0.0
    else:
        raw_turns = [count_turns(c) for c in raw]
        raw_avg = fmean(raw_turns) if raw_turns else 0.0
    if not cleaned:
        cleaned_avg = 0.0
    else:
        cleaned_turns = [count_turns(c) for c in cleaned]
        cleaned_avg = fmean(cleaned_turns) if cleaned_turns else 0.0
    print(f"  Raw:     {raw_avg:.2f} turns per conversation")
    print(f"  Cleaned: {cleaned_avg:.2f} turns per conversation")


def run_report(
    raw_path: Path,
    cleaned_path: Path,
    rejected_path: Path,
) -> None:
    """Load all three files and print full report."""
    raw = load_jsonl_safe(raw_path)
    cleaned = load_jsonl_safe(cleaned_path)
    rejected = load_jsonl_safe(rejected_path)

    print("\n*** Conversation dataset quality report ***")
    print_counts(raw, cleaned, rejected)
    print_rejection_distribution(rejected)
    print_language_distribution(raw, cleaned)
    print_outcome_distribution(raw, cleaned)
    print_avg_turns(raw, cleaned)
    print()


def main() -> None:
    """Entry point: resolve paths and run report."""
    script_dir = Path(__file__).resolve().parent
    raw_path = script_dir / RAW_FILE
    cleaned_path = script_dir / CLEANED_FILE
    rejected_path = script_dir / REJECTED_FILE

    if not raw_path.exists():
        print(f"Error: {RAW_FILE} not found in {script_dir}")
        return

    run_report(raw_path, cleaned_path, rejected_path)


if __name__ == "__main__":
    main()
