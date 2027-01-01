# Issue and Resolution Log

Chronological record of project problems, evidence, fixes, and validation for
future engineering and paper-writing reference. A change is not a confirmed
resolution until its validation is recorded.

## Date not retained — VeriPrefer checkpoint identifier failure

- **Area/run:** `LLM/` Turing prompt array `2877089` (seven prompt tasks).
- **Observed:** Every task failed while resolving
  `LLM-EDA/VeriPrefer-Qwen2.5-7B/config.json`; the failure occurred before
  prompt processing or generation, with `401 Unauthorized` /
  `RepositoryNotFoundError`. Archived evidence is in
  `LLM/history/20261230T005215Z-000000-legacy/prompts/*/2877089_*.err`.
- **Root cause:** The configured Hugging Face repository identifier was
  incorrect. This was an environment/model-loading issue, not an RTL failure.
- **Resolution:** Updated the runner and related documentation to use
  `LLM-EDA/VeriPrefer-Qwen2.5-Coder-7B`.
- **Validation:** The stale identifier was checked out of the runner/docs and
  Python syntax checks passed. Subsequent array `2877319` loaded the configured
  model and entered generation, confirming the corrected identifier resolved;
  that run did not produce usable output because of the separate oversized
  context issue below.
- **Paper note:** Do not report the failed tasks as design or model-quality
  results; no generation occurred.

## 2026-12-30 — Oversized prompt context and unusable outputs

- **Area/run:** VeriPrefer Turing array `2877319`, run directory
  `LLM/run_logs/20261230T005215Z-3185684/`.
- **Observed:** Input lengths were approximately 270,964–271,070 tokens while
  the model supports 32,768 tokens. Prompts 02, 03, 05, and 06 failed with CUDA
  out-of-memory errors while requesting about 9.56 GiB with only 9.1–9.2 GiB
  available. Prompts 01 and 04 exited successfully but wrote empty responses.
  Prompt 07 returned a placeholder instead of a usable patch.
- **Root cause:** `LLM/run_VeriPrefer.py` recursively included every file under
  `LLM/context/` for every prompt, including the 472 KB flattened netlist, and
  did not reject overlength inputs before loading the model. In addition,
  prompt 06's interface fields and prompt 07's current Vivado feedback were
  not populated. The runner also had one 256-token output cap for all tasks.
- **Resolution implemented:** Added a per-prompt context allowlist; source and
  reference RTL are selected for the RTL tasks, prompt 06 receives extracted
  GHPC/GHPCLL interfaces and latency evidence without full netlists, and prompt
  07 distinguishes baseline reports from required current-run inputs. Added
  unresolved-placeholder, 32,768-token-window, empty-response, and output-cap
  checks, with larger per-prompt generation budgets.
- **Validation:** Python/shell syntax checks, diff checks, and an isolated
  context-selection smoke test passed. Turing token counts and model generation
  after these changes have not yet been verified.
- **Paper note:** Treat array `2877319` as a failed inference run, not as
  candidate RTL evidence. The context-selection changes are pending Turing
  validation.
