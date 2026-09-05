#!/usr/bin/env bash
set -euo pipefail

cd /workspace/exp20

# The initial outcome-blind manifest has 25 eligible paired main indices,
# so reserve candidates 30-34 are required regardless of their outcomes.
python3 driver_exp20_intervention_ladder.py --arm a0 --n 5 --start 30 --run exp20_measured_v5
python3 driver_exp20_intervention_ladder.py --arm a1 --n 5 --start 30 --run exp20_measured_v5
python3 driver_exp20_intervention_ladder.py --arm a2 --n 5 --start 30 --run exp20_measured_v5
python3 driver_exp20_intervention_ladder.py --arm a3 --n 5 --start 30 --run exp20_measured_v5
python3 driver_exp20_intervention_ladder.py --arm a4 --n 5 --start 30 --run exp20_measured_v5

# The initial positive-control set has nine eligible records, so index 10 is
# the first required reserve candidate.
python3 driver_exp20_intervention_ladder.py --arm pc --n 1 --start 10 --run exp20_measured_v5
