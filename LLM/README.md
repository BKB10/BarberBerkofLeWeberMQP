# Keccak Chi RTL prompt templates

These standalone templates are tailored for `VeriPrefer-Qwen2.5-Coder-7B` in a Verilog -> Yosys -> AGEMA (GHPC/GHPCLL) -> Vivado workflow.

## Templates

1. [01_rtl_generate_hygiene.txt](./01_rtl_generate_hygiene.txt) — Clean up generate blocks, modulo indexing, and explicit widths.
2. [02_separate_linear_nonlinear.txt](./02_separate_linear_nonlinear.txt) — Expose inversion, nonlinear term, and output stages.
3. [03_yosys_structural_variants.txt](./03_yosys_structural_variants.txt) — Generate bit-sliced, row-oriented, and flattened-index variants.
4. [04_preserve_synthesis_boundaries.txt](./04_preserve_synthesis_boundaries.txt) — Preserve nonlinear intermediates and outputs with synthesis attributes.
5. [05_folded_datapath.txt](./05_folded_datapath.txt) — Fold the datapath into parameterized sequential chunks.
6. [06_wrapper_glue_and_tb.txt](./06_wrapper_glue_and_tb.txt) — Generate wrapper glue and a self-checking black-box testbench.
7. [07_vivado_feedback_edit.txt](./07_vivado_feedback_edit.txt) — Make one minimal RTL edit from Vivado feedback.

## Suggested decoding temperatures

- **0.1–0.2** for correctness-focused edits and RTL transformations.
- **0.4–0.6** for structural variant generation.

Run formal or simulation-based equivalence checking on each generated RTL change before passing it to AGEMA or Vivado.
