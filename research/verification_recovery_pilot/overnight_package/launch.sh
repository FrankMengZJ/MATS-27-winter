#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
export TOKENIZERS_PARALLELISM=false
export HF_HUB_OFFLINE=1
export TRANSFORMERS_OFFLINE=1
export CUDA_VISIBLE_DEVICES=0
python test_contract.py
# The Python runner has an earlier cooperative deadline and atomic checkpoints.
# This outer timeout is a backstop. It affects this process, not the rented Pod.
hours=9.75
arguments=("$@")
for ((i=0; i<${#arguments[@]}; i++)); do
  if [[ "${arguments[i]}" == "--hours" ]]; then
    hours="${arguments[i+1]:-}"
  fi
  if [[ "${arguments[i]}" == --hours=* ]]; then hours="${arguments[i]#--hours=}"; fi
done
seconds=$(python -c 'import sys; h=float(sys.argv[1]); assert 0 < h <= 10; print(min(36000, int(h*3600)+60))' "$hours")
exec timeout --signal=TERM --kill-after=60s "${seconds}s" python -u run_campaign.py "$@"
