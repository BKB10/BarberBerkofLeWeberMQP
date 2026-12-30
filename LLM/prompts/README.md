# VeriPrefer-Qwen2.5-Coder-7B Chi prompt templates

- `01_rtl_generate_hygiene.txt` — RTL generate-loop and width hygiene
- `02_separate_linear_nonlinear.txt` — Explicit linear/nonlinear intermediate signals
- `03_yosys_structural_variants.txt` — Three equivalent structures for Yosys LUT comparison
- `04_preserve_synthesis_boundaries.txt` — Preserve nonlinear boundaries with synthesis attributes
- `05_folded_datapath.txt` — Sequentially folded Chi datapath
- `06_wrapper_glue_and_tb.txt` — Pipeline/randomness wrapper and self-checking testbench
- `07_vivado_feedback_edit.txt` — One minimal edit based on Vivado feedback

Recommended decoding temperatures: `0.1-0.2` for correctness-focused edits and `0.4-0.6` for structural variant generation. Run equivalence checking before AGEMA and Vivado; functional simulation alone does not establish masking security.
