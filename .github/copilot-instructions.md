# Repository Overview

This is a mixed Keccak `chi` RTL/FPGA and LLM/EDA repository. The main work
is a 1600-bit, 5x5x64 `chi` state implementation, post-AGEMA masked GHPC and
GHPCLL netlists, Vivado/Xilinx test artifacts, and a VeriPrefer model runner.
Generated HDL and simulation outputs are checked into several directories, so
distinguish source RTL from generated netlists and reports.

## Build, Test, and Simulation Commands

### Reference Python model

Run the standalone NumPy implementation and its fixed-vector check:

```bash
python3 SimpleChi.py
```

This does not use the repository virtual environment and may fail if NumPy is
not installed.

### Yosys synthesis

From `AGEMA_chi/`:

```bash
tclsh yosys_wrapper.tcl
```

The wrapper reads `AGEMA_chi/synthesize.ys`, synthesizes `rtl/chi.v`, and writes
`flattened_output.v` in the current directory. The Yosys script uses Xilinx
mapping and flattening.

### Vivado simulation

Vivado/Vivado-Sim is used by the Tcl scripts. Run a full script with:

```bash
vivado -mode batch -source AGEMA_chi/tb/GHPC/run_tb_chi_GHPC.tcl
```

Equivalent entry points are:

- GHPC full-masked `chi` versus the unmasked golden model:
  `AGEMA_chi/tb/GHPC/run_tb_chi_GHPC.tcl`
- GHPCLL full-masked `chi`:
  `AGEMA_chi/tb/GHPCLL/run_tb_chi_GHPCLL.tcl`
- GHPC gadget Verilog versus VHDL:
  `Gadget_chi/GHPC/tb/run_LUT3_GHPC.tcl`
- GHPCLL gadget Verilog versus VHDL:
  `Gadget_chi/GHPCLL/tb/run_LUT3_GHPCLL.tcl`

To execute only the small GHPC gadget testbench through Vivado rather than the
repository script, compile and elaborate it manually:

```bash
xvlog -sv \
  Gadget_chi/GHPC/rtl/Verilog/AGEMA/GHPC_reg.v \
  Gadget_chi/GHPC/rtl/Verilog/AGEMA/GHPC_AND_reg.v \
  Gadget_chi/GHPC/rtl/Verilog/AGEMA/GHPC_Step2.v \
  Gadget_chi/GHPC/rtl/Verilog/AGEMA_FPGA/GHPC_Step1_LUT3.v \
  Gadget_chi/GHPC/rtl/Verilog/AGEMA_FPGA/GHPC_Gadget_LUT3.v \
  Gadget_chi/GHPC/rtl/Verilog/AGEMA_FPGA/LUT3_GHPC.v \
  Gadget_chi/GHPC/tb/tb_LUT3_GHPC.v
xelab -top tb_LUT3_GHPC -snapshot tb_LUT3_GHPC_snap \
  -lib vhdl_golden -L vhdl_golden -L work
xsim tb_LUT3_GHPC_snap -runall
```

The gadget testbench expects both Verilog and VHDL work libraries; it also
needs the matching VHDL hierarchy compiled as in
`Gadget_chi/GHPC/tb/run_LUT3_GHPC.tcl`.

Vivado synthesis entry points are
`AGEMA_chi/syn/GHPC_netlist/run_syn_GHPC.tcl` and
`AGEMA_chi/syn/GHPCLL_netlist/run_syn_GHPCLL.tcl`. Run Vivado with
`-source <script>`.

Several Tcl scripts currently set `REPO` to `$env(HOME)/BarberBerkofLeWeberMQP`.
When the checkout is elsewhere, update that script's `REPO` assignment or run
from a path that matches it.

### VeriPrefer LLM runner

Install the local environment with:

```bash
cd LLM
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
python3 run_VeriPrefer.py --prompt 01_rtl_generate_hygiene.txt
```

For WPI Turing, follow `LLM/TURING.md`; it requires a Turing-created
`.venv/bin/python`, CUDA modules, and an appropriate GPU. Submit with:

```bash
cd LLM
./submit_VeriPrefer_turing.sh
```

The runner loads `LLM-EDA/VeriPrefer-Qwen2.5-Coder-7B` in 4-bit NF4 mode and
uses an explicit, task-specific context allowlist. It validates the combined
input and output token budget before loading model weights. Direct runs write to
`LLM/model_outputs/`; the Turing array workflow groups responses and logs under
`LLM/run_logs/`. See `LLM/TURING.md` for current paths and retention policy.

## Issue and resolution log

Maintain a chronological, evidence-based `ISSUE_LOG.md` at the repository root
for problems the user encounters and their resolutions. Add an entry whenever
investigating a reported issue or a meaningful build, simulation, synthesis, or
LLM-run failure; record unresolved issues too, rather than silently omitting
them. Keep entries detailed enough to support later paper writing.

Each entry should include the date (and time zone when known), affected design
area and artifacts, run/job/tool identifiers and environment when available,
observed symptoms and evidence, root cause separated from hypotheses, the
solution and files changed, validation actually performed, remaining
limitations, and a concise technical takeaway. Link exact reports, logs,
commits, or source paths where possible. Update an existing entry with later
validation or follow-up without erasing its original history. Never describe a
proposed or unverified change as a confirmed resolution, and distinguish
functional results from masking-security or performance claims.

Do not record credentials, secrets, or unrelated personal information. Avoid
logging routine work that did not involve an issue; capture failures, blockers,
and meaningful fixes with enough context to reproduce or understand them.

## Architecture

- `AGEMA_chi/rtl/chi.v` is the canonical combinational, unmasked 1600-bit
  `chi` reference. `AGEMA_chi/rtl/chi_xilinx_netlist.v` is a Yosys-generated
  LUT representation.
- `AGEMA_chi/rtl/GHPC/` and `AGEMA_chi/rtl/GHPCLL/` contain flattened,
  post-AGEMA masked netlists and wrappers. They also depend on
  `Gadget_chi/{GHPC,GHPCLL}/rtl/` for gadget module definitions.
- `Gadget_chi/` mirrors each masked gadget as both Verilog and VHDL sources.
  The testbenches compare the Verilog implementation against the VHDL
  implementation and also provide synthesis scripts.
- `keccakChi/` is a separate Vivado project copy of the unmasked `chi`
  implementation and testbench.
- `LLM/context/` is the prompt corpus for VeriPrefer: source, masked netlist,
  gadget modules, testbenches, baseline reports, and the security contract.
- `LLM/prompts/` contains standalone RTL-generation task templates.
- `SimpleChi.py` is a NumPy fixed-vector reference, but it is separate from
  the HDL golden models.

## Key Conventions

- Preserve the exact bit indexing:
  `idx(x,y,z) = 64 * (5*x + y) + z`,
  `out[idx0] = in[idx0] ^ ((~in[idx1]) & in[idx2])`,
  `idx1 = y+1 mod 5`, and `idx2 = y+2 mod 5`. In generated HDL, bit 0 is the
  least-significant bit in the printed hexadecimal state.
- The unmasked state is `[1599:0]` with 1600 bits. Do not silently reshape or
  alter lane order.
- The GHPC design is first-order Boolean masking with exactly two shares.
  The baseline uses 1600 fresh bits and has two register stages.
- For GHPC optimization work, treat `LLM/context/SECURITY_CONTRACT.md` and
  `LLM/context/chi_prompt.txt` as binding. Public control logic is acceptable
  only if it is independent of both shares and fresh randomness.
- Do not modify or repurpose registers inside
  `Gadget_chi/GHPC/rtl/`, especially GHPC gadget pipeline stages, or change
  share crossing/fresh-randomness logic.
- Prefer editing the source gadget or unmasked source and regenerating the
  candidate netlist. Do not hand-edit the large flattened netlists in
  `AGEMA_chi/rtl/*/*__d1.v` unless the task explicitly requires a netlist-only
  experiment.
- A functional simulation or VHDL comparison does not establish masking
  security. VERICA must pass for the exact candidate artifact, and candidate
  claims should state that validation separately.
- When using `LLM/context/` with the runner, keep the prompt content and
  file-priority handling intact unless a prompt change explicitly requires
  otherwise.
