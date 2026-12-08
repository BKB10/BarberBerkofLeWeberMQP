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

LLM_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$LLM_DIR"

module load python
module load cuda

if [[ ! -x "$LLM_DIR/.venv/bin/python" ]]; then
    echo "Missing LLM/.venv. Follow the setup instructions in TURING.md." >&2
    exit 1
fi

"$LLM_DIR/.venv/bin/python" "$LLM_DIR/run_VeriPrefer.py"
