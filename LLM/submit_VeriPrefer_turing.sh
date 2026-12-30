#!/usr/bin/env bash
set -euo pipefail

LLM_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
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

LOG_DIR="$LLM_DIR/run_logs/slurm"
mkdir -p "$LOG_DIR"

echo "Submitting ${#PROMPT_FILES[@]} prompt jobs:"
printf '  %s\n' "${PROMPT_FILES[@]}"
sbatch \
    --chdir="$LLM_DIR" \
    --array="0-$(( ${#PROMPT_FILES[@]} - 1 ))" \
    --output="$LOG_DIR/veriprefer-%A_%a.out" \
    --error="$LOG_DIR/veriprefer-%A_%a.err" \
    "$LLM_DIR/run_VeriPrefer_turing.sbatch"
