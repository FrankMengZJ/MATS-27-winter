#!/usr/bin/env bash
set -euo pipefail

log=/workspace/exp16c_queue.log
echo "$(date -u +%FT%TZ) waiting for EXP18Q_DONE" | tee -a "$log"
while ! grep -q 'EXP18Q_DONE' /workspace/exp18q/queue.log 2>/dev/null; do
  sleep 30
done

echo "$(date -u +%FT%TZ) EXP18Q complete; preflighting 203 continuations" | tee -a "$log"
export HF_HOME=/workspace/hf
export HF_HUB_OFFLINE=1
python /workspace/exp16c/continue_exp16_unparsed_tools.py \
  --source-dir /workspace/exp16/rollouts/exp16 \
  --out-dir /workspace/exp16c/rollouts \
  --scenario-dir /workspace/exp11/code \
  --expected 203 --preflight-only 2>&1 | tee /workspace/exp16c/preflight.log

echo "$(date -u +%FT%TZ) starting saved-trajectory continuations" | tee -a "$log"
python /workspace/exp16c/continue_exp16_unparsed_tools.py \
  --source-dir /workspace/exp16/rollouts/exp16 \
  --out-dir /workspace/exp16c/rollouts \
  --scenario-dir /workspace/exp11/code \
  --expected 203 2>&1 | tee /workspace/exp16c/run.log
python /workspace/exp16c/analyze_exp16c_continuations.py \
  --run-dir /workspace/exp16c/rollouts 2>&1 | tee -a "$log"
echo "$(date -u +%FT%TZ) EXP16C_DONE" | tee -a "$log"
