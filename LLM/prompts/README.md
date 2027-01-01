# VeriPrefer-Qwen2.5-Coder-7B Chi prompt templates

- `01_rtl_generate_hygiene.txt` — Uses `context/source/chi_pre_agema.v` and the bit-mapping reference in `context/tb_chi_preAGEMA.sv`.
- `02_separate_linear_nonlinear.txt` — Uses the same source RTL and functional reference testbench.
- `03_yosys_structural_variants.txt` — Uses the source RTL and testbench; the large netlist is not needed for equivalent source variants.
- `04_preserve_synthesis_boundaries.txt` — Uses the source RTL and testbench; the source has no named nonlinear intermediate wires, so only its output declaration is eligible.
- `05_folded_datapath.txt` — Uses the source RTL and functional reference testbench; the unmasked source has no randomness interface.
- `06_wrapper_glue_and_tb.txt` — Uses extracted GHPC/GHPCLL top and gadget declarations, exact latency/randomness widths, the security contract, and reference/gadget testbenches. It does not receive flattened netlists or gadget internals.
- `07_vivado_feedback_edit.txt` — Uses source/reference, security contract, and historical `context/baseline/GHPC/util_GHPC.rpt` and `timing_GHPC.rpt`. Fill in the current candidate's metrics, critical path, and bottleneck goal; the runner inserts the source RTL.

The context allowlist is maintained in `run_VeriPrefer.py`. The runner inserts only the active `chi` module from `context/source/chi_pre_agema.v` where RTL is required (excluding the commented-out alternate implementation), resolves prompt 06's interface/reference fields from repository files, and fails before model loading if any required placeholder remains. Adding a `.txt` prompt also requires adding its context mapping.

The runner assigns a larger output-token budget to prompts that return multiple modules, folded RTL, or wrapper/testbench pairs. Input plus output budget must still fit within the model's 32,768-token window.

Recommended decoding temperatures: `0.1-0.2` for correctness-focused edits and `0.4-0.6` for structural variant generation. Run equivalence checking before AGEMA and Vivado; functional simulation alone does not establish masking security.
