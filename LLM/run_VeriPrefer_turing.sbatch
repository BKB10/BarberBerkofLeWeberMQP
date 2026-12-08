#!/bin/bash
#SBATCH --job-name=veriprefer-14b
#SBATCH --partition=short
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --gres=gpu:1,gpumem:48G
#SBATCH --time=0-12:00:00
#SBATCH --output=veriprefer-%j.out
#SBATCH --error=veriprefer-%j.err

set -euo pipefail

if [[ -n "${SLURM_SUBMIT_DIR:-}" ]]; then
    LLM_DIR="$SLURM_SUBMIT_DIR"
else
    LLM_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
fi
cd "$LLM_DIR"

module load python
module load cuda

# Helps PyTorch reuse memory when generation needs differently sized allocations.
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True

VENV_PYTHON="$LLM_DIR/.venv/bin/python"
if [[ ! -d "$LLM_DIR/.venv" ]]; then
    echo "Virtual environment directory not found: $LLM_DIR/.venv" >&2
    echo "Create it on Turing in this checkout; see $LLM_DIR/TURING.md." >&2
    exit 1
fi

if [[ ! -x "$VENV_PYTHON" ]]; then
    echo "Virtual environment exists, but its Python executable is missing or not executable: $VENV_PYTHON" >&2
    echo "Recreate/install the environment on Turing as described in $LLM_DIR/TURING.md." >&2
    exit 1
fi

"$VENV_PYTHON" "$LLM_DIR/run_VeriPrefer.py"
