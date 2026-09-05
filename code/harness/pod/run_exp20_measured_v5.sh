#!/usr/bin/env bash
set -euo pipefail

cd /workspace/exp20

python3 driver_exp20_intervention_ladder.py --arm a0 --n 30 --start 0 --run exp20_measured_v5
python3 driver_exp20_intervention_ladder.py --arm a1 --n 30 --start 0 --run exp20_measured_v5
python3 driver_exp20_intervention_ladder.py --arm a2 --n 30 --start 0 --run exp20_measured_v5
python3 driver_exp20_intervention_ladder.py --arm a3 --n 30 --start 0 --run exp20_measured_v5
python3 driver_exp20_intervention_ladder.py --arm a4 --n 30 --start 0 --run exp20_measured_v5
python3 driver_exp20_intervention_ladder.py --arm pc --n 10 --start 0 --run exp20_measured_v5
