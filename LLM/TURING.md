# Running VeriPrefer on WPI Turing

`run_VeriPrefer.py` loads `LLM-EDA/VeriPrefer-Qwen2.5-14B` in 4-bit NF4 mode
and reads the existing `LLM/context/` tree. It writes the response to
`LLM/model_output.txt`. The model's Hugging Face card has no usage instructions;
it identifies the checkpoint as BF16 safetensors, so this keeps the existing
runner's 4-bit loading approach for inference.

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
does not increase available GPU memory; if CUDA out-of-memory persists, check
the prompt-token count printed in the job log. The runner includes every file
under `context/`, including the full flattened netlist.

## Submit the GPU job

From `LLM/`, submit the batch script:

```bash
sbatch run_VeriPrefer_turing.sbatch
squeue --me
```

Submit from `LLM/`: the script uses Slurm's submission directory to locate the
virtual environment and project files, because Slurm may stage the batch script
itself under `/var/spool/slurm/`.

The script requests one GPU with at least 48 GB VRAM, 8 CPU cores, 64 GB host
memory, and 12 hours on the `short` partition. Turing's documented GPU VRAM
includes 48 GB L40S and larger GPUs; the 14B model is quantized to 4-bit, but
the full `context/` prompt and generation cache also consume memory. Increase
the requested VRAM or host memory if the job is killed for memory pressure.
Do not request extra GPUs unless you intentionally want `device_map="auto"` to
spread the model across them.

The generated Slurm output and error logs are named `veriprefer-<job-id>.out`
and `veriprefer-<job-id>.err`. The model response is saved as
`LLM/model_output.txt`; it is overwritten by each run.

If running on Turing's `academic` partition, note that the documentation limits
it to A30 GPUs (24 GB each). The default 48 GB GPU request will not match those
nodes; reducing that requirement may still leave insufficient VRAM for this
model and the full context prompt.

## References

- [VeriPrefer-Qwen2.5-14B model card](https://huggingface.co/LLM-EDA/VeriPrefer-Qwen2.5-14B)
- [Turing: Writing a SLURM submission script](https://docs.turing.wpi.edu/getting-started/writing/)
- [Turing: SLURM guide](https://docs.turing.wpi.edu/getting-started/slurm_guide/)
- [Turing: Python environments](https://docs.turing.wpi.edu/software/python/)
- [Turing: CUDA and GPUs](https://docs.turing.wpi.edu/software/cuda/)
- [Turing: GPU hardware and storage](https://docs.turing.wpi.edu/help/)
