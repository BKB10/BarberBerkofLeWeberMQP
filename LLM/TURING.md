# Running VeriPrefer on WPI Turing

`run_VeriPrefer.py` loads `LLM-EDA/VeriPrefer-Qwen2.5-Coder-7B` in 4-bit NF4 mode.
It assembles only the source and reference files selected for that prompt; it
does not recursively include the whole `LLM/context/` tree. The Turing submission
helper creates one Slurm array task per `.txt` file directly under
`LLM/prompts/`. Each task loads the model and generates a response for only its
assigned prompt.

## One-time environment setup

From the Turing login node, in the repository's `LLM/` directory:

```bash
module load python
module load uv
uv venv .venv
uv pip install --python .venv/bin/python -r requirements-turing.txt
```

Keep the Python module consistent when creating the environment and submitting
the job. The model weights are approximately 15B BF16 parameters, so allow
roughly 30 GB or more for the Hugging Face download/cache. If your home
directory does not have enough space, set `HF_HOME` to an appropriate
user-writable storage location before submitting.

The batch script expects an executable at `LLM/.venv/bin/python` on the Turing
filesystem. A `.venv` created in a local WSL checkout, or a directory without
that executable, is not sufficient. To check the environment from the Turing
login node in `LLM/`, run:

```bash
ls -ld .venv
ls -l .venv/bin/python
```

If the Python executable is missing or not executable, repeat the setup above
on Turing using the same checkout and Python module used for the job.

The batch script enables PyTorch's expandable CUDA allocator segments to reduce
fragmentation during inference. This can help with allocator fragmentation, but
does not increase available GPU memory. The runner prints the selected-context token count and prompt-specific output
budget, and rejects inputs whose combined input and output budget exceeds the
model's 32,768-token window, before loading model weights. Empty responses and
responses that hit their generation cap are treated as failed tasks rather than
saved as successful results.

The per-prompt context is intentionally narrow:

- Prompts 01–05 receive `context/source/chi_pre_agema.v` in the RTL placeholder
  and `context/tb_chi_preAGEMA.sv` as the bit-mapping/reference testbench.
- Prompt 06 receives the security contract, extracted public port declarations
  for the GHPC/GHPCLL full-chi tops and LUT3 gadgets, the measured variant
  latencies/randomness widths, and the unmasked reference/gadget testbenches.
  The large flattened netlists are not included.
- Prompt 07 receives the source RTL, reference testbench, security contract, and
  baseline GHPC utilization/timing reports. Those reports are historical only;
  current-candidate metrics, critical path, and bottleneck goal must be filled
  into the prompt template. The runner refuses to start if required placeholders
  remain unfilled.

The mapping is explicit in `run_VeriPrefer.py`. A new prompt file must be added
to that mapping before submission; unsupported prompt files fail with an
actionable error instead of silently receiving all context.

## Submit one job per prompt

From `LLM/` on Turing, submit the prompt array:

```bash
./submit_VeriPrefer_turing.sh
squeue --me
```

The helper sorts the prompt filenames and maps one array index to each `.txt`
file. Add or remove prompt files and resubmit to update the array size. Each
submission gets its own run ID, and the helper creates its log directory before
submission because Slurm opens its output files before the batch script starts.

The helper archives the previous run under `history/` when a new array is
submitted. It keeps the three newest archived runs plus the current run (four
total). The current run directory is the only run under `run_logs/`; it contains
the responses, Python logs, and Slurm logs. The helper refuses to rotate logs
while the previous Slurm array is still active. The first submission using this
layout moves any existing legacy `run_logs/` contents into `history/`.

The script requests one GPU with at least 48 GB VRAM, 8 CPU cores, 64 GB host
memory, and 12 hours on the `short` partition. Turing's documented GPU VRAM
includes 48 GB L40S and larger GPUs. The model is quantized to 4-bit, and the
selected context plus generation cache also consume memory. If CUDA out-of-memory
persists after confirming the token count is below the context limit, increase
the requested VRAM or reduce the prompt context. Do not request extra GPUs unless
you intentionally want `device_map="auto"` to spread the model across them.

Files for the current run are grouped by run ID and prompt:

- Responses: `run_logs/<run-id>/results/<prompt-stem>/<job-id>_<array-index>/response.txt`
- Python stdout/stderr: `run_logs/<run-id>/prompts/<prompt-stem>/<job-id>_<array-index>.out`
  and `.err`
- Slurm stdout/stderr: `run_logs/<run-id>/slurm-<array-job-id>_<array-index>.out`
  and `.err`
- Archived runs: `history/<run-id>/` (the same directory structure as `run_logs/<run-id>/`)

The Slurm log includes the array index and prompt filename. Failed Python runs
retain their error log in the prompt-specific directory. If running on Turing's
`academic` partition, note that its documented GPU access is limited to A30
(24 GB); the default 48 GB VRAM request will not match those nodes.

## References

- [VeriPrefer-Qwen2.5-Coder-7B model](https://huggingface.co/LLM-EDA/VeriPrefer-Qwen2.5-Coder-7B)
- [Turing: Writing a SLURM submission script](https://docs.turing.wpi.edu/getting-started/writing/)
- [Turing: SLURM guide](https://docs.turing.wpi.edu/getting-started/slurm_guide/)
- [Turing: Python environments](https://docs.turing.wpi.edu/software/python/)
- [Turing: CUDA and GPUs](https://docs.turing.wpi.edu/software/cuda/)
- [Turing: GPU hardware and storage](https://docs.turing.wpi.edu/help/)
