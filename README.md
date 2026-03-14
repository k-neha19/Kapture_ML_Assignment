# Kapture CX — ML Intern Take-Home Assignment

A two-part assignment covering **data cleaning & quality analysis** (Part A) and **LLM finetuning** (Part B) for an EMI collection call agent that speaks in Hinglish.

---

## Project overview

This repository contains:

- **Part A:** A pipeline to generate synthetic noisy conversation data, clean it, and produce quality reports.
- **Part B:** A HuggingFace-based finetuning pipeline (LoRA + 4-bit quantization) to instruction-tune **Qwen2.5-0.5B-Instruct** as a polite Hinglish EMI collection agent.

All code is written to run on **Google Colab (T4 GPU)** or a local Python environment with a compatible GPU.

---

## Folder structure

```
.
├── README.md
├── requirements.txt
├── part_a/
│   ├── generate_raw_data.py      # Synthetic noisy dataset (100 conversations)
│   ├── raw_conversations.jsonl   # Generated raw data
│   ├── clean_data.py             # Cleaning pipeline
│   ├── cleaned_conversations.jsonl
│   ├── rejected_conversations.jsonl
│   ├── quality_report.py        # Quality analysis script
│   └── writeup.md               # Part A assumptions & design notes
└── part_b/
    ├── finetune.ipynb            # Colab notebook: LoRA finetuning
    ├── eval.py                   # Evaluation scorecard (10 prompts)
    └── finetune_writeup.md       # Model choice, LoRA config, reflections
```

---

## Part A — Data cleaning & quality analysis

**Goal:** Build a messy dataset of EMI collection conversations, clean it with a robust pipeline, and analyse quality before/after.

**Deliverables:**

| File | Description |
|------|-------------|
| `generate_raw_data.py` | Creates 100 synthetic conversations (Hindi / Hinglish / English) with intentional noise in ~30–40%. |
| `raw_conversations.jsonl` | One JSON object per line: `conversation_id`, `language`, `turns`, `metadata` (duration, outcome). |
| `clean_data.py` | Validates each conversation (empty turns, duplicates, &lt;2 turns, invalid metadata, negative duration, missing outcome); writes cleaned and rejected JSONL with `rejection_reason`. |
| `quality_report.py` | Reads raw, cleaned, and rejected files; prints total counts, rejection reason distribution, language/outcome distributions, and average turns. |
| `writeup.md` | Assumptions, difficult quality issues, scaling to 100k, and design decisions. |

---

## Part B — Finetune a small LLM

**Goal:** Run a basic instruction-tuning pipeline so the model behaves like a polite Hinglish EMI collection agent.

**Deliverables:**

| File | Description |
|------|-------------|
| `finetune.ipynb` | End-to-end Colab notebook: load Qwen2.5-0.5B-Instruct in 4-bit, apply LoRA (PEFT), train on cleaned conversations (chat format), save adapter, run inference before/after. |
| `eval.py` | Loads base + adapter; runs 10 test prompts; scorecard for Hinglish/Hindi, on-topic, and length. |
| `finetune_writeup.md` | Model choice, LoRA configuration, what worked, and top priorities for production. |

---

## Setup instructions

**Requirements:** Python 3.8+, and for Part B a T4-class GPU (e.g. Google Colab).

1. **Clone or download the repository.**

2. **Create a virtual environment (optional but recommended):**
   ```bash
   python -m venv venv
   source venv/bin/activate   # Linux/macOS
   # or: venv\Scripts\activate   # Windows
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
   For Colab, the notebook installs the required packages in the first cell.

---

## How to run cleaning (Part A)

From the project root:

```bash
cd part_a
python generate_raw_data.py    # Generates raw_conversations.jsonl (100 conversations)
python clean_data.py          # Produces cleaned_conversations.jsonl & rejected_conversations.jsonl
python quality_report.py      # Prints quality report (counts, distributions, avg turns)
```

Summary counts are printed after `clean_data.py`; the full analysis is in the output of `quality_report.py`.

---

## How to run finetuning on Google Colab (Part B)

1. **Open Colab:** Upload the repo to Google Drive or clone it, then open `part_b/finetune.ipynb` in Colab.

2. **Enable GPU:** Runtime → Change runtime type → **T4 GPU** (or any GPU with ≥16GB).

3. **Data:** Either:
   - Upload `part_a/cleaned_conversations.jsonl` to the Colab session and set `DATA_PATH = "cleaned_conversations.jsonl"`, or  
   - Clone the repo in Colab and leave the default path (notebook falls back to `../part_a/cleaned_conversations.jsonl` if needed).

4. **Run cells in order:** Install deps → imports → config → load data → tokenize → load model (4-bit) → LoRA → train → save adapter → inference (before vs after).

5. **Outputs:** Trained adapter is saved under `./qwen_emi_lora_adapter`; you can download it from the Colab file browser.

---

## Evaluation steps

**In-notebook:** The last cells of `finetune.ipynb` run 5 test prompts on the base model and on the base + LoRA adapter, and print replies for a quick before/after comparison.

**Scorecard (optional):** After training, run the evaluation script (e.g. from `part_b` with the adapter in the same directory or path set in the script):

```bash
cd part_b
python eval.py
```

This loads the finetuned adapter, runs 10 test prompts, and prints a pass/fail scorecard for:

- **Hinglish/Hindi** (keyword-based heuristic)
- **On-topic** (payment / EMI / callback)
- **Non-empty and reasonable length**

---

## Tools used

| Category | Tools |
|----------|--------|
| **Language / runtime** | Python 3.8+ |
| **ML / NLP** | Hugging Face Transformers, PEFT (LoRA), Datasets |
| **Quantization** | bitsandbytes (4-bit NF4) |
| **Training** | Hugging Face Trainer, Accelerate |
| **Utilities** | pandas, tqdm, langdetect (in requirements for optional use) |
| **Environment** | Google Colab (T4 16GB), local venv |

---

## Assumptions

- **Part A:** Conversations are JSONL with `conversation_id`, `language`, `turns` (list of `{role, text}`), and `metadata` with `call_duration_seconds` and `outcome`. Only the four specified outcomes are treated as valid. No automatic repair: invalid records are rejected with reasons.
- **Part B:** Cleaned data from Part A is used as-is; customer/agent turns are mapped to user/assistant for the chat template. Training is 1 epoch with small batch size to demonstrate a working pipeline; model quality is secondary to a runnable end-to-end flow.
- **Colab:** No persistent disk; upload or clone the repo and data. Adapter and outputs can be downloaded from the Colab file browser.

---

*Assignment completed for the Kapture CX ML Intern role. For detailed design choices and scaling notes, see `part_a/writeup.md` and `part_b/finetune_writeup.md`.*
