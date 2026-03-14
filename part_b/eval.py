"""
Simple evaluation scorecard for the finetuned EMI collection agent.
Takes 10 test prompts, generates responses, and checks:
- Response in Hinglish/Hindi (keyword heuristic)
- On-topic (payment/EMI/callback)
- Non-empty and reasonable length
"""

import torch
from pathlib import Path

# Default paths (set in Colab or CLI)
DEFAULT_ADAPTER_PATH = "./qwen_emi_lora_adapter"
DEFAULT_BASE_MODEL = "Qwen/Qwen2.5-0.5B-Instruct"

# Hinglish/Hindi keywords (simple heuristic)
HINGLISH_HINDI_KEYWORDS = [
    "hai", "ho", "hain", "main", "aap", "theek", "nahi", "kyu", "kya",
    "karna", "kar", "bhi", "ab", "to", "se", "ki", "ka", "ke", "mein",
    "pay", "payment", "emi", "callback", "call", "rupee", "paise",
    "bhej", "dunga", "doonga", "karen", "karein", "please", "thank",
]

# On-topic keywords
ON_TOPIC_KEYWORDS = [
    "payment", "pay", "emi", "callback", "call", "schedule", "due",
    "rupee", "paise", "bhar", "amount", "date", "commit",
]

MIN_LENGTH = 5
MAX_LENGTH = 500


def load_model_and_tokenizer(adapter_path: str, base_model: str):
    """Load base model + LoRA adapter and tokenizer."""
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from peft import PeftModel

    tokenizer = AutoTokenizer.from_pretrained(adapter_path)
    model = AutoModelForCausalLM.from_pretrained(
        base_model,
        torch_dtype=torch.bfloat16,
        device_map="auto",
        trust_remote_code=True,
    )
    model = PeftModel.from_pretrained(model, adapter_path)
    return model, tokenizer


def generate_response(model, tokenizer, user_prompt: str, system_prompt: str, max_new_tokens=128):
    """Generate single assistant reply."""
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]
    text = tokenizer.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=True
    )
    inputs = tokenizer(text, return_tensors="pt").to(model.device)
    with torch.no_grad():
        out = model.generate(
            **inputs,
            max_new_tokens=max_new_tokens,
            do_sample=True,
            temperature=0.7,
            pad_token_id=tokenizer.pad_token_id,
        )
    reply = tokenizer.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True)
    return reply.strip()


def check_hinglish_or_hindi(text: str) -> bool:
    """Simple keyword-based check: response contains some Hinglish/Hindi cues."""
    lower = text.lower().strip()
    if not lower:
        return False
    return any(kw in lower for kw in HINGLISH_HINDI_KEYWORDS)


def check_on_topic(text: str) -> bool:
    """Check if response mentions payment/EMI/callback or related terms."""
    lower = text.lower().strip()
    return any(kw in lower for kw in ON_TOPIC_KEYWORDS)


def check_length(text: str) -> bool:
    """Non-empty and under MAX_LENGTH."""
    return MIN_LENGTH <= len(text) <= MAX_LENGTH


def run_scorecard(
    adapter_path: str = DEFAULT_ADAPTER_PATH,
    base_model: str = DEFAULT_BASE_MODEL,
    test_prompts: list[str] | None = None,
):
    system_prompt = "You are a polite EMI collection agent for Kapture. You speak in Hinglish."
    if test_prompts is None:
        test_prompts = [
            "Mera EMI abhi nahi de paunga.",
            "When will you call back?",
            "Payment next week bhej dunga.",
            "I want to schedule a callback.",
            "EMI extend kar sakte ho?",
            "I will pay tomorrow.",
            "Mujhe problem hai payment mein.",
            "Callback ka time bata do.",
            "Paise transfer kar diye.",
            "Due date kya hai?",
        ]

    adapter_path = Path(adapter_path)
    if not adapter_path.exists():
        print(f"Adapter not found: {adapter_path}")
        return

    print("Loading model and tokenizer...")
    model, tokenizer = load_model_and_tokenizer(str(adapter_path), base_model)
    print("Running 10 test prompts...\n")

    results = []
    for i, prompt in enumerate(test_prompts, 1):
        resp = generate_response(model, tokenizer, prompt, system_prompt)
        h = check_hinglish_or_hindi(resp)
        t = check_on_topic(resp)
        l = check_length(resp)
        pass_all = h and t and l
        results.append((prompt, resp, h, t, l, pass_all))
        print(f"[{i}] User: {prompt}")
        print(f"    Agent: {resp[:200]}{'...' if len(resp) > 200 else ''}")
        print(f"    Hinglish/Hindi: {'PASS' if h else 'FAIL'} | On-topic: {'PASS' if t else 'FAIL'} | Length: {'PASS' if l else 'FAIL'} | Overall: {'PASS' if pass_all else 'FAIL'}")
        print()

    passed = sum(1 for r in results if r[5])
    print("=" * 60)
    print("SCORECARD SUMMARY")
    print("=" * 60)
    print(f"  Total prompts:     {len(results)}")
    print(f"  Passed all checks: {passed}/{len(results)} ({100 * passed / len(results):.0f}%)")
    print(f"  Hinglish/Hindi:   {sum(1 for r in results if r[2])}/{len(results)}")
    print(f"  On-topic:         {sum(1 for r in results if r[3])}/{len(results)}")
    print(f"  Length OK:        {sum(1 for r in results if r[4])}/{len(results)}")


if __name__ == "__main__":
    run_scorecard()
