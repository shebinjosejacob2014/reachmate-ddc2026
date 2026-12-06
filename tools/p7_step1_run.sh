#!/bin/bash
# Contact test step 1: move home, then trusted slow single-joint moves at 1% and 5% while recording efforts.
# Stops at the first failing move. Every move tool keeps its own watchdog.
cd ~/reach_coach || exit 1
PY=.venv/bin/python
$PY tools/p7_effort_record.py --tag step1 --seconds 600 &
REC=$!
sleep 1
step() { echo "=== STEP: $* ==="; "$@" || { echo "=== FAILED: $* ==="; touch ~/reach_coach/STOP_REC; wait $REC; exit 1; }; sleep 2; }
step $PY tools/p7_random_motion.py --waypoints 0 --speed 0.05 --yes
for sp in 0.01 0.05; do
  step $PY tools/p7_move_joint.py --joint 1 --delta 10 --speed $sp --yes
  step $PY tools/p7_move_joint.py --joint 1 --delta -10 --speed $sp --yes
  step $PY tools/p7_move_joint.py --joint 4 --delta -10 --speed $sp --yes
  step $PY tools/p7_move_joint.py --joint 4 --delta 10 --speed $sp --floor-mm 280 --yes
done
echo "=== ALL STEPS DONE ==="
touch ~/reach_coach/STOP_REC
wait $REC
