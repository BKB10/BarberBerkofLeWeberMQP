#!/bin/bash
#SBATCH --job-name=veriprefer-7b
#SBATCH --partition=short
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --gres=gpu:1,gpumem:48G
#SBATCH --time=0-12:00:00
#SBATCH --output=run_logs/slurm-%A_%a.out
#SBATCH --error=run_logs/slurm-%A_%a.err

set -euo pipefail

LLM_DIR="${SLURM_SUBMIT_DIR:-$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)}"
cd "$LLM_DIR"

PROMPT_DIR="$LLM_DIR/prompts"
if [[ ! -d "$PROMPT_DIR" ]]; then
    echo "Prompt directory not found: $PROMPT_DIR" >&2
    exit 1
fi

shopt -s nullglob
export LC_COLLATE=C
PROMPT_FILES=()
for prompt_path in "$PROMPT_DIR"/*.txt; do
    if [[ -f "$prompt_path" ]]; then
        PROMPT_FILES+=("${prompt_path##*/}")
    fi
done
if (( ${#PROMPT_FILES[@]} == 0 )); then
    echo "No .txt prompts found under: $PROMPT_DIR" >&2
    exit 1
fi

if [[ ! "${SLURM_ARRAY_TASK_ID:-}" =~ ^[0-9]+$ ]]; then
    echo "Submit this script as a Slurm array; use submit_VeriPrefer_turing.sh." >&2
    exit 1
fi

PROMPT_INDEX="$SLURM_ARRAY_TASK_ID"
if (( PROMPT_INDEX >= ${#PROMPT_FILES[@]} )); then
    echo "Array task index $PROMPT_INDEX has no matching prompt (found ${#PROMPT_FILES[@]})." >&2
    exit 1
fi

PROMPT_NAME="${PROMPT_FILES[$PROMPT_INDEX]}"
PROMPT_STEM="${PROMPT_NAME%.txt}"
RUN_ID="${VERIPREFER_RUN_ID:-${SLURM_ARRAY_JOB_ID:-manual}}"
if [[ ! "$RUN_ID" =~ ^[[:alnum:]_-]+$ ]]; then
    echo "Invalid run ID: $RUN_ID" >&2
    exit 1
fi

RUN_DIR="$LLM_DIR/run_logs/$RUN_ID"
TASK_ID="${SLURM_ARRAY_JOB_ID:-${SLURM_JOB_ID:-manual}}_${PROMPT_INDEX}"
RESULT_DIR="$RUN_DIR/results/$PROMPT_STEM/$TASK_ID"
PROMPT_LOG_DIR="$RUN_DIR/prompts/$PROMPT_STEM"
mkdir -p "$RESULT_DIR" "$PROMPT_LOG_DIR"

echo "Array task $PROMPT_INDEX is running prompt: $PROMPT_NAME"

module load python
module load cuda

# Helps PyTorch reuse memory when generation needs differently sized allocations.
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
export PYTHONUNBUFFERED=1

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

if "$VENV_PYTHON" "$LLM_DIR/run_VeriPrefer.py" \
    --prompt "$PROMPT_NAME" \
    --output-dir "$RESULT_DIR" \
    > "$PROMPT_LOG_DIR/$TASK_ID.out" \
    2> "$PROMPT_LOG_DIR/$TASK_ID.err"; then
    echo "Response: $RESULT_DIR/response.txt"
    echo "Prompt logs: $PROMPT_LOG_DIR/$TASK_ID.out and $PROMPT_LOG_DIR/$TASK_ID.err"
else
    status=$?
    echo "Prompt job failed with exit status $status; see $PROMPT_LOG_DIR/$TASK_ID.err" >&2
    exit "$status"
fi
