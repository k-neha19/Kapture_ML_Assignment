# Part B — Finetuning Writeup

## Model choice

**Qwen2.5-0.5B-Instruct** was chosen because:

- It fits comfortably on a Colab T4 (16GB) when loaded in 4-bit with LoRA.
- It is instruction-tuned out of the box, so it follows chat format and responds to user/assistant turns.
- The 0.5B size keeps training fast and fits the assignment’s “working pipeline over fancy results” goal.

---

## LoRA configuration

- **Rank (r):** 16 — enough capacity for the small EMI-agent task without overfitting on ~70 examples.
- **Alpha:** 32 (2× rank) — standard scaling so LoRA updates are not too small.
- **Dropout:** 0.05 — light regularization.
- **Target modules:** `q_proj`, `v_proj`, `k_proj`, `o_proj` — attention projections only, to limit trainable parameters and memory.

Only these LoRA parameters are trained; the rest of the model is frozen (and quantized to 4-bit). This keeps training stable and within T4 memory.

---

## What went well / what didn’t

- **Went well:** End-to-end pipeline runs on Colab T4: 4-bit load, LoRA, training for 1 epoch, saving the adapter, and before/after inference. The cleaned Part A data converts cleanly to chat format with a system prompt.
- **What didn’t:** With only ~70 conversations and 1 epoch, the model may not strongly “speak Hinglish” or stick to EMI scripting; some outputs can still be generic. This is expected for the assignment’s scope.

---

## With more time and compute

- Train for 2–3 epochs and/or add more synthetic Hinglish EMI dialogues.
- Try slightly larger rank (e.g. 32) or add `gate_proj`, `up_proj`, `down_proj` to LoRA targets.
- Add validation split and early stopping; log loss curves.
- Run the evaluation scorecard (e.g. `eval.py`) and iterate on data or prompts to improve Hinglish and on-topic scores.

---

## Top 3 priorities for production-style quality

1. **Data:** More and diverse Hinglish EMI conversations (real or synthetic), with consistent style and coverage of outcomes (payment committed, callback, escalation, no resolution).
2. **Evaluation:** Automated checks (language, on-topic, tone) plus human review on a fixed test set; track these metrics as you add data or change LoRA/training.
3. **Safety and guardrails:** Post-generation checks or a small classifier to catch off-topic or inappropriate replies before they are shown to users.
