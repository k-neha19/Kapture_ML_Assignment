# Part A — Data Cleaning Pipeline: Writeup

## 1. Assumptions Made

- **Schema**: Each record is a single JSON object with `conversation_id`, `language`, `turns` (list of `{role, text}`), and `metadata` with `call_duration_seconds` and `outcome`. Extra fields are ignored; missing required fields cause rejection.

- **Outcome and language**: Only the four specified outcomes (`payment_committed`, `callback_scheduled`, `escalated`, `no_resolution`) are accepted. Language is not validated against turn content (see below). We assume the provided label is what we store.

- **Turns**: A turn must be a dict with `role` and `text`. We treat “empty” as missing `text` or `text` that is empty or only whitespace after stripping. We do not try to fix or merge turns.

- **Duration**: `call_duration_seconds` must be a number and strictly positive. We coerce to int where possible (e.g. string "180" → 180) and reject on failure or ≤ 0.

- **Rejection**: Any conversation that fails at least one check is rejected. We do not attempt automatic repair; we only separate valid vs invalid and record why.

---

## 2. Difficult Quality Issues

**Language mismatch** (e.g. record labelled `"hindi"` but turns are clearly English) is the hardest to detect in a simple, programmatic way. Doing it properly would require:

- A language-detection step on the concatenated turn text (e.g. library or small model).
- Comparing the detected language to the `language` field and flagging mismatches.

We did not add this to the pipeline because it would introduce an extra dependency and threshold (e.g. confidence). For a 100-conversation dataset we relied on the other checks; for production we would add a dedicated language-consistency check.

**Garbled or mixed-encoding characters** are also non-trivial. We could add heuristics (e.g. presence of replacement character `U+FFFD`, null bytes, or abnormal Unicode categories) and flag turns that exceed a “weird character” count. The current pipeline does not do this; such a check would be a natural next step for scaling.

**Duplicate consecutive turns** are easy to detect (same `role` and `text` on adjacent turns). **Empty/whitespace turns**, **&lt; 2 turns**, **invalid metadata**, **negative/zero duration**, and **missing/invalid outcome** are all straightforward rule-based checks and are implemented as such.

---

## 3. Scaling to 100k Conversations

- **Streaming**: Read and write JSONL line-by-line instead of loading everything into memory. Process one conversation at a time so memory stays roughly constant.

- **Parallelism**: Partition the input (e.g. by file chunks or conversation_id ranges) and run multiple worker processes. Each worker reads a chunk, validates, and writes to shared or per-worker cleaned/rejected files; a final step can merge or keep partitioned outputs.

- **Logging and monitoring**: Log rejection reasons (and optionally sample raw records) to a table or log aggregator. Track rejection rates and reason distribution over time to spot data pipeline regressions.

- **Configuration**: Move valid outcomes, min turns, and path names into a config file or env vars so the same code can be tuned for different environments without code changes.

- **Language and garbled checks**: At scale, add the language-mismatch and garbled-character checks mentioned above, and consider sampling rejected conversations for manual review to refine rules.

---

## 4. Design Decisions

- **Reject, don’t fix**: We only classify as valid or rejected and never modify content (e.g. we don’t strip whitespace and resave, or infer outcome). This keeps the pipeline predictable and makes it easy to re-run with updated rules.

- **All reasons recorded**: A rejected conversation gets every failing check listed in `rejection_reason` (e.g. `"empty_or_whitespace_turns; duplicate_consecutive_turns"`). That supports better analytics and tuning of rules without re-running on full raw data for every change.

- **Strict metadata**: If `metadata` is missing or missing required keys, we reject with `invalid_metadata` and do not run duration/outcome checks. That avoids confusing “missing outcome” when the whole metadata block is absent.

- **Defensive I/O**: Missing input file raises an error; malformed JSON lines are skipped and reported so the rest of the file is still processed. Output directories are created if needed. This keeps the script robust for automation and different environments.

- **Single pass**: Each conversation is validated once and written to either cleaned or rejected. No second pass or in-place edits, which keeps the design simple and suitable for streaming and parallelisation at scale.
