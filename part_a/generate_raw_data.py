"""
Generate synthetic noisy EMI collection call dataset (100 conversations).
Intentionally injects quality issues into ~30-40% of conversations.
Output: raw_conversations.jsonl

Documented injected issues (per assignment):
- Empty or whitespace-only turns
- Duplicate consecutive turns (same speaker, same text)
- Conversations with fewer than 2 turns
- Missing or invalid metadata (null outcome, negative/zero duration)
- Language label mismatches (e.g. labelled "hindi" but text is English)
- Mixed encoding / garbled characters in some turns
"""

import json
import random
from typing import Any

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

LANGUAGES = ["hindi", "hinglish", "english"]
OUTCOMES = ["payment_committed", "callback_scheduled", "escalated", "no_resolution"]

# Sample turns per language (role, text) - used to build conversations
SAMPLE_TURNS = {
    "hindi": [
        ("agent", "Namaste, main Kapture se bol raha hoon. Aapka EMI payment due hai."),
        ("customer", "Haan, mujhe pata hai. Main is hafte bhar doonga."),
        ("agent", "Theek hai. Kya aap aaj payment kar sakte hain?"),
        ("customer", "Abhi paise nahi hain. Agle mahine bataata hoon."),
        ("agent", "Samajh gaya. Hum callback schedule kar lete hain?"),
        ("customer", "Haan, kal subah call karna."),
    ],
    "hinglish": [
        ("agent", "Hello, Kapture se call. Aapka EMI due hai, kab pay karoge?"),
        ("customer", "Yaar abhi time nahi hai. Next week try karunga."),
        ("agent", "Theek hai bhai, koi date fix karte hain?"),
        ("customer", "Friday tak bhar dunga, pakka."),
        ("agent", "Done. Agar issue aaye toh call karna."),
        ("customer", "Okay thanks."),
    ],
    "english": [
        ("agent", "Hello, this is Kapture calling regarding your EMI payment."),
        ("customer", "Yes, I know. I will pay by end of week."),
        ("agent", "Would you like to schedule a callback?"),
        ("customer", "Please call me tomorrow morning."),
        ("agent", "Noted. We will call you then. Thank you."),
        ("customer", "Thank you."),
    ],
}

# Garbled character snippets to inject (encoding/unicode noise)
GARBLED_SNIPPETS = [
    "\ufffd\ufffd",
    "\x00\x00",
    "???",
    "\u200b\u200c",  # zero-width space, zero-width non-joiner
    "Ã©",
    "Ã¼",
]

# Documented noise types (for tracking what we inject)
NOISE_TYPES = [
    "empty_or_whitespace_turns",
    "duplicate_consecutive_turns",
    "fewer_than_2_turns",
    "negative_or_zero_duration",
    "missing_outcome",
    "language_mismatch",
    "garbled_characters",
]


def _pick_turns(lang: str, min_turns: int, max_turns: int) -> list[dict[str, str]]:
    """Pick random consecutive turns from SAMPLE_TURNS for the given language."""
    pool = SAMPLE_TURNS[lang]
    n = random.randint(min_turns, min(max_turns, len(pool)))
    start = random.randint(0, len(pool) - n) if len(pool) > n else 0
    selected = pool[start : start + n]
    return [{"role": r, "text": t} for r, t in selected]


def _random_duration() -> int:
    """Return a plausible call duration in seconds (e.g. 30–600)."""
    return random.randint(30, 600)


def make_clean_conversation(conv_id: str) -> dict[str, Any]:
    """Build one valid conversation with consistent language and metadata."""
    lang = random.choice(LANGUAGES)
    turns = _pick_turns(lang, 2, 6)
    duration = _random_duration()
    outcome = random.choice(OUTCOMES)
    return {
        "conversation_id": conv_id,
        "language": lang,
        "turns": turns,
        "metadata": {
            "call_duration_seconds": duration,
            "outcome": outcome,
        },
    }


# ---------------------------------------------------------------------------
# Noise injection functions (each modifies the conversation in place)
# ---------------------------------------------------------------------------


def inject_empty_or_whitespace_turns(conv: dict[str, Any]) -> None:
    """Insert empty or whitespace-only turns in 1–2 places."""
    turns = conv["turns"]
    if len(turns) < 2:
        return
    indices = random.sample(range(len(turns)), min(2, len(turns)))
    for i in indices:
        choice = random.choice(["empty", "spaces", "tab"])
        if choice == "empty":
            turns[i]["text"] = ""
        elif choice == "spaces":
            turns[i]["text"] = "   \t  "
        else:
            turns[i]["text"] = "\t\n"


def inject_duplicate_consecutive_turns(conv: dict[str, Any]) -> None:
    """Duplicate one or two consecutive turn(s) right after themselves."""
    turns = conv["turns"]
    if len(turns) < 2:
        return
    idx = random.randint(0, len(turns) - 1)
    dup = dict(turns[idx])
    turns.insert(idx + 1, dup)


def inject_fewer_than_2_turns(conv: dict[str, Any]) -> None:
    """Replace turns with 0 or 1 turn."""
    n = random.choice([0, 1])
    if n == 0:
        conv["turns"] = []
    else:
        lang = conv["language"]
        pool = SAMPLE_TURNS[lang]
        r, t = random.choice(pool)
        conv["turns"] = [{"role": r, "text": t}]


def inject_negative_or_zero_duration(conv: dict[str, Any]) -> None:
    """Set call_duration_seconds to zero or negative."""
    conv["metadata"]["call_duration_seconds"] = random.choice([0, -10, -60])


def inject_missing_outcome(conv: dict[str, Any]) -> None:
    """Set outcome to null or remove key."""
    if random.random() < 0.5:
        conv["metadata"]["outcome"] = None
    else:
        conv["metadata"].pop("outcome", None)


def inject_language_mismatch(conv: dict[str, Any]) -> None:
    """Set language label to something that doesn't match the text (e.g. label hindi but use English turns)."""
    current_lang = conv["language"]
    other_langs = [l for l in LANGUAGES if l != current_lang]
    wrong_lang = random.choice(other_langs)
    conv["language"] = wrong_lang
    # Keep existing turns (they're in current_lang), so label mismatches content


def inject_garbled_characters(conv: dict[str, Any]) -> None:
    """Insert garbled or mixed-encoding characters into 1–2 turns."""
    turns = conv["turns"]
    if not turns:
        return
    indices = random.sample(range(len(turns)), min(2, len(turns)))
    for i in indices:
        snippet = random.choice(GARBLED_SNIPPETS)
        # Prepend or append or replace middle
        text = turns[i]["text"]
        if not text:
            text = "x"
        pos = random.choice(["start", "end", "middle"])
        if pos == "start":
            turns[i]["text"] = snippet + text
        elif pos == "end":
            turns[i]["text"] = text + snippet
        else:
            mid = len(text) // 2
            turns[i]["text"] = text[:mid] + snippet + text[mid:]


# ---------------------------------------------------------------------------
# High-level: select and apply noise
# ---------------------------------------------------------------------------


def apply_noise(conv: dict[str, Any], noise_type: str) -> None:
    """Apply a single noise type by name."""
    fns = {
        "empty_or_whitespace_turns": inject_empty_or_whitespace_turns,
        "duplicate_consecutive_turns": inject_duplicate_consecutive_turns,
        "fewer_than_2_turns": inject_fewer_than_2_turns,
        "negative_or_zero_duration": inject_negative_or_zero_duration,
        "missing_outcome": inject_missing_outcome,
        "language_mismatch": inject_language_mismatch,
        "garbled_characters": inject_garbled_characters,
    }
    fn = fns.get(noise_type)
    if fn:
        fn(conv)


def inject_random_noise(conv: dict[str, Any]) -> list[str]:
    """
    Inject 1–3 random noise types into the conversation.
    Returns list of applied noise type names (for optional documentation).
    """
    num_noises = random.randint(1, 3)
    chosen = random.sample(NOISE_TYPES, min(num_noises, len(NOISE_TYPES)))
    for noise_type in chosen:
        apply_noise(conv, noise_type)
    return chosen


# ---------------------------------------------------------------------------
# Main generation and I/O
# ---------------------------------------------------------------------------


def generate_conversations(n_total: int = 100, noise_fraction: float = 0.35) -> list[dict[str, Any]]:
    """
    Generate n_total conversations. About noise_fraction (e.g. 0.30–0.40) get noise.
    """
    conversations = []
    n_noisy = max(1, int(n_total * noise_fraction))
    noisy_indices = set(random.sample(range(n_total), n_noisy))

    for i in range(n_total):
        conv_id = f"conv_{i + 1:03d}"
        conv = make_clean_conversation(conv_id)
        if i in noisy_indices:
            inject_random_noise(conv)
        conversations.append(conv)

    return conversations


def save_jsonl(conversations: list[dict[str, Any]], path: str) -> None:
    """Write one JSON object per line to path."""
    with open(path, "w", encoding="utf-8") as f:
        for conv in conversations:
            f.write(json.dumps(conv, ensure_ascii=False) + "\n")


def main() -> None:
    output_path = "raw_conversations.jsonl"
    random.seed(42)
    conversations = generate_conversations(n_total=100, noise_fraction=0.35)
    save_jsonl(conversations, output_path)
    print(f"Wrote {len(conversations)} conversations to {output_path}")


if __name__ == "__main__":
    main()
