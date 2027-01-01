# Public Control Logic Simplification Context

This directory contains the GHPC source, post-AGEMA design, gadget modules,
verification collateral, and synthesis baselines for the Keccak `chi` design
in `Gadget_chi`.

## Context files

- `source/chi_pre_agema.v` is the secure-annotated `chi` RTL supplied to
  AGEMA. It defines the unmasked Boolean function; it is not itself a
  first-order masked implementation.
- `netlists/chi_xilinx_netlist_GHPC__d1.v` is the post-AGEMA structural
  netlist. It instantiates `LUT3_GHPC` gadgets and must be read with its
  matching module set under `modules/GHPC/`.
- `modules/GHPC/` contains the Verilog gadget hierarchy and the corresponding
  VHDL reference hierarchy from `Gadget_chi`.
- `Library.txt` contains the AGEMA cell metadata: cell type, register-stage
  count, variants, and input/output names and widths.
- `tests/tb_LUT3_GHPC.v` compares the Verilog gadget implementation against
  its VHDL reference. It is a gadget-level test, not a proof of masking
  security or full-netlist equivalence.
- `tb_chi_preAGEMA.sv` checks the unmasked `chi` function and its bit indexing.
  It is useful as a functional reference, but it does not verify a masked
  candidate by itself.
- `baseline/GHPC/` contains the original utilization and timing reports.
- `SECURITY_CONTRACT.md` defines the constraints that every optimization
  candidate must preserve.
- `chi_prompt.txt` is the task prompt for public control logic simplification
  and directs the model to follow `SECURITY_CONTRACT.md`.

## Baseline notes

The post-AGEMA GHPC netlist targets the 1600-bit `chi` state and uses 1600
`LUT3_GHPC` instances. It has a 1600-bit `Fresh` input and declares two
register stages. Its utilization report records 35,200 Slice LUTs and 33,600
Slice Registers. The timing report has +5.930 ns setup WNS but fails hold
timing (-0.319 ns WHS, 13,366 failing endpoints).

The provided gadget testbenches compare Verilog and VHDL implementations;
they do not independently establish security. Treat every edited candidate as
insecure until VERICA passes.

## Prompt construction

[`../run_VeriPrefer.py`](../run_VeriPrefer.py) uses an explicit allowlist for
each prompt in `../prompts/`. Prompts 01–05 use the unmasked source and its
functional reference testbench. Prompt 06 uses only public top/gadget port
declarations, latency/randomness metadata, the security contract, and relevant
testbenches; it does not include either flattened netlist. Prompt 07 uses the
source, reference testbench, security contract, and baseline GHPC reports, while
requiring current-candidate Vivado feedback to be supplied in the template.

The GHPC-specific `chi_prompt.txt`, full flattened netlist, and unrelated
gadget implementations remain available in this context corpus but are not
automatically sent with every task. The runner checks the tokenized task against
the model's 32,768-token context window before loading model weights.
