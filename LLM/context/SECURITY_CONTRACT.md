# Security Contract: `chi` Public Control Logic Simplification

This contract applies to every candidate derived from the `chi` design in
this context directory. The goal is to simplify public control logic to reduce
FPGA resource usage without changing the secure gadget behavior.

## Fixed security and functional requirements

1. **Masking order:** preserve first-order Boolean masking.
2. **Share count:** preserve exactly two shares throughout the masked design.
3. **Selected gadget:** optimize the GHPC `chi` design.
4. **Fresh randomness:** every fresh input must remain fresh and may not be
   reused. Preserve the baseline allocation and connectivity: GHPC has one
   fresh bit per gadget instance.
5. **Immutable gadget registers:** do not change, remove, add, retime, or
   repurpose registers inside the approved masked gadget implementation.
6. **No unauthorized cross-share logic:** do not introduce logic that
   combines shares outside the approved gadget modules. Public control logic
   must remain independent of secret data, shares, and fresh randomness.
7. **Latency:** preserve the GHPC baseline's two-register-stage latency. Any
   proposed latency change must be explicitly reported and approved before it
   is treated as an acceptable candidate.
8. **Functional behavior:** preserve the `chi` operation and its exact
   bit/lane indexing as defined by the pre-AGEMA source and
   `tb_chi_preAGEMA.sv`.

## Verification gate

Every candidate is considered **insecure until VERICA passes**. A functional
simulation pass, a comparison against the VHDL reference, or a favorable
synthesis report does not replace VERICA. Report VERICA results for the exact
candidate artifact being evaluated; do not infer security from the baseline or
from an earlier candidate.

## Scope of permitted optimization

Only simplify logic that is public and outside the protected gadget's
share-combining logic. Preserve gadget interfaces, share boundaries, fresh
input use, register placement, and selected-variant latency. If it is unclear
whether a signal is public or whether a transformation crosses a security
boundary, do not apply that transformation without an explicit security
review.
