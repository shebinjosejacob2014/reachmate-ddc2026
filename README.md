# ReachMate - adaptive robotic reach-rehab coach

D-Robotics Hackathon 2026 (Shanghai). Upper-limb reach training for stroke rehabilitation: a robot arm presents
targets in 3D around a seated patient, the patient reaches and touches the gripper, and an adaptive coach keeps
every target at the edge of what the patient can do cleanly.

## Hardware
- AIRBOT P7 arm + G2P gripper (gRPC SDK `arm_p7_sdk`)
- Orbbec Gemini 336L RGB-D camera, one fixed camera, calibrated to the arm (arm-mesh ICP + ArUco tag)
- D-Robotics RDK S100P: everything runs on-board, no cloud

## What it does
1. **Measures the patient's reach with the camera** (the arm stays still): 3 forward reaches, furthest palm point.
2. **Finds safe 3D targets** around that reach (60-115 % of reach, left/right/up/down), checking IK, facing,
   self-collision and keep-out zones around the body; the search runs on all 6 CPU cores.
3. **Adaptive core** (`adapt_core.py`, `reach_model.py`): a Bayesian reach model per direction; warm-up ->
   baseline -> training at the patient's 80 % success point -> re-test on the *same* targets as the baseline.
   Trunk-lean compensation makes a touch not count; no target repeats within 3 reps.
4. **Touch detection** from joint efforts (`touch_detect.py`), smooth jerk-limited servo streaming
   (`servo_traj.py`, `servo_stream.py`), gentle stops instead of e-stops, preflight checks.
5. **Movement quality** from 3D keypoints (`movement_quality.py`): smoothness (SPARC), corrections,
   elbow/shoulder angles, trunk lean, shoulder hiking; quality drops trigger a short rest and easier targets.
6. **On-board AI**: YOLO11n-pose and YOLO11n-seg on the BPU, segmentation + depth -> 3D body point cloud
   (`person_seg.py`, `body_cloud.py`, `body_monitor.py`); see `reports/RDK_vs_RaspberryPi.md`.
7. **Live screen with voice** (`tools/live_server.py`, `tools/live_page.html`).

## Run (on the RDK)
```
python tools/live_server.py &                     # live screen on :8080
python tools/p7_rehab_session.py --init-hand left --reps 12 --shadow --demo --patient demo --yes
python tools/sim_session.py --demo                # full session against a simulated arm + patient
python -m pytest -q tests/ --ignore=tests/test_arm.py
```
