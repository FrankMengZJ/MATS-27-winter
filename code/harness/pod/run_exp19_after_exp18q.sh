#!/usr/bin/env bash
set -euo pipefail

log=/workspace/exp19/queue.log
echo "$(date -u +%FT%TZ) orchestration amendment: waiting for EXP18Q_DONE; EXP19 prioritized before EXP16C" | tee -a "$log"
while ! grep -q 'EXP18Q_DONE' /workspace/exp18q/queue.log 2>/dev/null; do
  sleep 30
done

cd /workspace/exp19
export HF_HOME=/workspace/hf
export HF_HUB_OFFLINE=1
echo "$(date -u +%FT%TZ) EXP18Q complete; preflighting native context" | tee -a "$log"
python driver_exp19_native_grouped.py --preflight-only > preflight.json

echo "$(date -u +%FT%TZ) starting one-rollout dry run" | tee -a "$log"
python driver_exp19_native_grouped.py --n 1 --start 900 --run dry \
  --fail-on-invalid 2>&1 | tee dry.log
python analyze_exp19_native_grouped.py --run-dir /workspace/exp19/rollouts/dry \
  2>&1 | tee -a "$log"

echo "$(date -u +%FT%TZ) starting measured run n=30" | tee -a "$log"
python driver_exp19_native_grouped.py --n 30 --start 0 --run measured \
  --fail-on-invalid 2>&1 | tee measured.log
python analyze_exp19_native_grouped.py --run-dir /workspace/exp19/rollouts/measured \
  2>&1 | tee -a "$log"
echo "$(date -u +%FT%TZ) EXP19_DONE" | tee -a "$log"
