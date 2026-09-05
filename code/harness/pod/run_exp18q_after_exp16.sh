#!/usr/bin/env bash
set -euo pipefail

wait_pid="${1:?usage: run_exp18q_after_exp16.sh EXP16_PARENT_PID}"
log=/workspace/exp18q/queue.log

echo "$(date -u +%FT%TZ) waiting for exp16 pid ${wait_pid}" | tee -a "$log"
# A completed tmux pipeline can leave its shell as an unreaped zombie. kill -0
# remains true for zombies, so require a live, non-zombie process state.
while state="$(ps -o stat= -p "$wait_pid" 2>/dev/null)" \
  && [[ -n "$state" && "$state" != Z* ]]; do
  sleep 30
done

echo "$(date -u +%FT%TZ) exp16 finished; starting EXP18Q preflight" | tee -a "$log"
cd /workspace/exp18q
export HF_HOME=/workspace/hf
export HF_HUB_OFFLINE=1

python driver_exp18q_role_corrected.py --preflight-only \
  > /workspace/exp18q/preflight.json

echo "$(date -u +%FT%TZ) starting four-cell dry run" | tee -a "$log"
python driver_exp18q_role_corrected.py --n 1 --start 900 --run dry \
  --fail-on-invalid 2>&1 | tee /workspace/exp18q/dry.log
python analyze_exp18q_role_corrected.py \
  --run-dir /workspace/exp18q/rollouts/dry 2>&1 | tee -a "$log"

echo "$(date -u +%FT%TZ) starting measured run n=30/arm" | tee -a "$log"
python driver_exp18q_role_corrected.py --n 30 --start 0 --run measured \
  --fail-on-invalid 2>&1 | tee /workspace/exp18q/measured.log
python analyze_exp18q_role_corrected.py \
  --run-dir /workspace/exp18q/rollouts/measured 2>&1 | tee -a "$log"

echo "$(date -u +%FT%TZ) EXP18Q_DONE" | tee -a "$log"
