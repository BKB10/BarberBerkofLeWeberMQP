#!/usr/bin/env bash
set -euo pipefail

LLM_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PROMPT_DIR="$LLM_DIR/prompts"
RUN_LOG_DIR="$LLM_DIR/run_logs"
HISTORY_DIR="$LLM_DIR/history"
LAST_RUN_FILE="$LLM_DIR/.veriprefer_last_run"
LAST_JOB_FILE="$LLM_DIR/.veriprefer_last_job"
LOCK_DIR="$LLM_DIR/.veriprefer_submit.lock"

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

if ! mkdir "$LOCK_DIR" 2>/dev/null; then
    echo "Another VeriPrefer submission or rotation is in progress." >&2
    exit 1
fi
trap 'rmdir "$LOCK_DIR"' EXIT

if [[ -f "$LAST_JOB_FILE" ]]; then
    LAST_JOB_ID="$(<"$LAST_JOB_FILE")"
    if [[ ! "$LAST_JOB_ID" =~ ^[0-9]+$ ]]; then
        echo "Invalid previous Slurm job ID in $LAST_JOB_FILE: $LAST_JOB_ID" >&2
        exit 1
    fi
    if ! command -v squeue >/dev/null 2>&1; then
        echo "Cannot check whether the previous run is active: squeue is unavailable." >&2
        exit 1
    fi
    if ! ACTIVE_JOBS="$(squeue --noheader --jobs="$LAST_JOB_ID")"; then
        echo "Could not check the status of previous Slurm job $LAST_JOB_ID; not rotating logs." >&2
        exit 1
    fi
    if [[ -n "$ACTIVE_JOBS" ]]; then
        echo "Previous VeriPrefer array job $LAST_JOB_ID is still active; wait for it to finish before submitting again." >&2
        exit 1
    fi
fi

RUN_ID="$(date -u +%Y%m%dT%H%M%SZ)-$$"
RUN_DIR="$RUN_LOG_DIR/$RUN_ID"
mkdir -p "$HISTORY_DIR" "$RUN_LOG_DIR"
if [[ -e "$RUN_DIR" ]]; then
    echo "Run directory already exists: $RUN_DIR" >&2
    exit 1
fi

PREVIOUS_ARCHIVE_PATH=""
LEGACY_ARCHIVE_PATH=""
PREVIOUS_RUN_ID=""
if [[ -f "$LAST_RUN_FILE" ]]; then
    PREVIOUS_RUN_ID="$(<"$LAST_RUN_FILE")"
    if [[ ! "$PREVIOUS_RUN_ID" =~ ^[[:alnum:]_-]+$ ]]; then
        echo "Invalid previous run ID in $LAST_RUN_FILE: $PREVIOUS_RUN_ID" >&2
        exit 1
    fi
    PREVIOUS_RUN_DIR="$RUN_LOG_DIR/$PREVIOUS_RUN_ID"
    if [[ -d "$PREVIOUS_RUN_DIR" ]]; then
        PREVIOUS_ARCHIVE_PATH="$HISTORY_DIR/$PREVIOUS_RUN_ID"
        if [[ -e "$PREVIOUS_ARCHIVE_PATH" ]]; then
            echo "History destination already exists: $PREVIOUS_ARCHIVE_PATH" >&2
            exit 1
        fi
        mv -- "$PREVIOUS_RUN_DIR" "$PREVIOUS_ARCHIVE_PATH"
    fi
fi

# Preserve logs from the pre-retention layout on the first submission.
shopt -s dotglob nullglob
REMAINING_LOGS=("$RUN_LOG_DIR"/*)
if (( ${#REMAINING_LOGS[@]} > 0 )); then
    LEGACY_ID="${RUN_ID%-*}-000000-legacy"
    LEGACY_ARCHIVE_PATH="$HISTORY_DIR/$LEGACY_ID"
    if [[ -e "$LEGACY_ARCHIVE_PATH" ]]; then
        echo "History destination already exists: $LEGACY_ARCHIVE_PATH" >&2
        if [[ -n "$PREVIOUS_ARCHIVE_PATH" ]]; then
            mv -- "$PREVIOUS_ARCHIVE_PATH" "$RUN_LOG_DIR/$PREVIOUS_RUN_ID"
        fi
        exit 1
    fi
    mkdir "$LEGACY_ARCHIVE_PATH"
    for log_entry in "${REMAINING_LOGS[@]}"; do
        mv -- "$log_entry" "$LEGACY_ARCHIVE_PATH/"
    done
fi
shopt -u dotglob nullglob

mkdir "$RUN_DIR"
if SUBMISSION="$(sbatch \
    --parsable \
    --chdir="$LLM_DIR" \
    --array="0-$(( ${#PROMPT_FILES[@]} - 1 ))" \
    --export="ALL,VERIPREFER_RUN_ID=$RUN_ID" \
    --output="$RUN_DIR/slurm-%A_%a.out" \
    --error="$RUN_DIR/slurm-%A_%a.err" \
    "$LLM_DIR/run_VeriPrefer_turing.sbatch")"; then
    JOB_ID="${SUBMISSION%%;*}"
    if [[ ! "$JOB_ID" =~ ^[0-9]+$ ]]; then
        echo "Slurm accepted the submission but returned an unexpected job ID: $SUBMISSION" >&2
        echo "Run files are in $RUN_DIR; check squeue before submitting again." >&2
        exit 1
    fi
else
    status=$?
    rmdir "$RUN_DIR"
    if [[ -n "$LEGACY_ARCHIVE_PATH" ]]; then
        for log_entry in "$LEGACY_ARCHIVE_PATH"/*; do
            mv -- "$log_entry" "$RUN_LOG_DIR/"
        done
        rmdir "$LEGACY_ARCHIVE_PATH"
    fi
    if [[ -n "$PREVIOUS_ARCHIVE_PATH" ]]; then
        mv -- "$PREVIOUS_ARCHIVE_PATH" "$RUN_LOG_DIR/$PREVIOUS_RUN_ID"
    fi
    exit "$status"
fi

printf '%s\n' "$RUN_ID" > "$LAST_RUN_FILE"
printf '%s\n' "$JOB_ID" > "$LAST_JOB_FILE"

# Keep the three newest archived runs; the current run stays under run_logs/.
ARCHIVES=("$HISTORY_DIR"/20??????T??????Z-*)
VALID_ARCHIVES=()
for archive in "${ARCHIVES[@]}"; do
    if [[ -d "$archive" && ! -L "$archive" ]]; then
        VALID_ARCHIVES+=("$archive")
    fi
done
if (( ${#VALID_ARCHIVES[@]} > 3 )); then
    for ((i = 0; i < ${#VALID_ARCHIVES[@]} - 3; i++)); do
        rm -r -- "${VALID_ARCHIVES[$i]}"
    done
fi

echo "Submitted job array $JOB_ID with ${#PROMPT_FILES[@]} prompt jobs:"
printf '  %s\n' "${PROMPT_FILES[@]}"
echo "Current run files: $RUN_DIR"
echo "Archived runs: $HISTORY_DIR (keeps the three newest completed prior runs)"
