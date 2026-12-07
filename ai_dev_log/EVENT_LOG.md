# AI-assisted development log — event work (from 2026-12-05)

Everything in this file was done **during the hackathon**.

Only non-trivial engineering is logged: problems that needed diagnosis, design decisions,
and integrations. Each entry: problem → how AI helped → result → evidence.

---

## 2026-12-05 · RDK S100P bring-up: reaching the board from the dev laptop

**Problem.** The S100P was on the venue network, but the laptop could not reach it: no ping, no SSH,
not even the venue router answered. The Type-C debug port (CH340 serial) also never enumerated,
even with a cable verified on another device.

**How AI helped.** Systematic elimination instead of guessing:
1. Mapped the venue LAN: each device gets its own /28 subnet behind a router that answers nothing.
2. Scanned neighbouring subnets and IPv6 link-local multicast to locate SSH hosts.
3. Compared one TCP connect from two different parent processes at the same moment: it failed from the
   IDE-hosted agent, succeeded when launched via `launchd`. Root cause: **macOS Local Network privacy**
   blocks LAN access per app and surfaces as `No route to host` even with a valid route and resolved ARP.
4. Workaround without changing system settings: an SSH ControlMaster opened from a permitted app;
   all later commands and `rsync` share that socket.

**Result.** Board reachable over SSH. Inventory: Ubuntu 22.04.5, RT kernel 6.1.158, Python 3.10,
21 GiB RAM, D-Robotics `hobot-*` 4.0.5 stack and `hbm_runtime` present. Repo deployed, venv created
on top of the system BPU packages, test suite run: 36 passed.

**Evidence.** Setup steps in `README.md` §5.

---

## 2026-12-05 · First P7 motion: upward-only lift with a software watchdog

**Problem.** The arm ships with no hardware e-stop. The SDK has no forward or inverse kinematics, so
the joint targets of a Cartesian move can't be checked in advance. The arm started folded with J4 1°
from its hard limit.

**How AI helped.** Read the SDK source to choose the only move type that guarantees upward-only travel
(straight-line Cartesian, orientation fixed, slowest settings). Found that the linear-move call skips
the client-side controller check, and that planning retries could outlast the request timeout. Wrote a
tested watchdog (`reachmate/motion/p7_guard.py`, 11 tests) that polls every 20 ms and triggers the software e-stop on
any drop, overshoot, sideways drift or joint-limit approach. Staged the bring-up: read-only, then
hold-only, then motion.

**Result.** A 20 mm lift was rejected by the planner (no joint solution) with zero motion. A 5 mm lift
completed exactly on target with 0.0 mm drop, but J4 ended 0.01° from the watchdog limit. That proves
this fold can't be lifted with fixed orientation, which shaped the next step.

**Evidence.** `tools/p7_first_motion.py`, `reachmate/motion/p7_guard.py`, `tests/test_p7_guard.py`.

---

## 2026-12-06 · Coach voice: one speaker, no echo (a design that was tried and dropped)

**Problem.** Spoken guidance is essential for a patient who must look at the arm, not a screen. The first
version spoke live from the laptop; the team rejected it, because the voice must come from the screen the
patient faces. Moving the voice into the web page then caused an echo: every open copy spoke the same line.

**How AI helped.** Pre-rendered natural voice clips once (`tools/make_voice_clips.py`), served them from the board,
and traced the echo to several open tabs each polling the same state. Fix: the tabs elect a single speaker over
a `BroadcastChannel`; guidance is rate-limited (at most once a minute, one sound at a time).

**Manual check / correction.** The team listened with two tabs open and reported the echo; after the fix,
no further echo across a full session.

**Result / evidence.** Commits `ea4484f` → `6db4083` → `f96c3d1` → `b433f2e` (the dropped approach is kept in
history on purpose).

---

## 2026-12-06 · Live posture warnings, and a bystander counted as "lean"

**Problem.** Stroke patients compensate with the trunk or shoulder instead of extending the arm; rehabilitation
guidance says such reaches should not count. Early logs also showed a 58 cm "trunk lean", physically impossible
for a seated person.

**How AI helped.** Diagnosed the 58 cm from the recorded keypoints: a person walking behind the patient had been
tracked as the patient. Added a robust trunk filter and seat check, then a live red banner + voice when trunk lean
exceeds the gate (5 → 3 cm) or the shoulder hikes more than 10 cm; such touches are not counted.

**Manual check / correction.** Thresholds checked against real recordings before enabling; regression tests for
the bystander case and for small movements that must *not* warn (`tests/test_lean_watch.py`).

**Result.** Live run with 6 warnings, leaning touches excluded from the score; 0 false warnings in the final
check session (trunk 2.4 cm). Commit `a320d31`.

---

## 2026-12-06 · Rest pose with the gripper straight down: where the model search failed

**Problem.** Overnight the arm must rest safely, gripper pointing down, away from end stops, without hitting
itself or the table.

**How AI helped.** A model-based search over thousands of joint configurations (kinematics, self-collision,
margins). It only reached 46°, 66° and 71° downward.

**Manual check / correction.** The team suggested turning J7 first and then J6 by hand-chosen steps. The search
had missed it because its grid never sampled J7 near −80°. The suggested pose reached ≈ 90° down with ≥ 8° from
every end stop, checked step by step on the real arm.

**Result / evidence.** `night_park_flip_j7` in `config.yaml`; commits `8ac7644` → `a109a77`. Lesson recorded:
a coarse search grid can hide the best answer, so check it against human intuition.

---

## 2026-12-07 · Day-3 restart: creep and a moved camera caught before any session

**Problem.** After an overnight power-off the setup can't be assumed unchanged.

**How AI helped.** A read-only morning check: copy the calibration from the board, compare joint angles with the
recorded last stop, compare a fresh camera frame with the last calibration frame.
- J4 had crept 4.7° (limit 1.5°): a 3 s gravity-compensation reset with the wrist held.
- The image-shift estimate was unreliable (correlation 0.07), so the frames were compared by eye: the camera
  stand had been raised. New fit: the camera had moved ≈ 72 mm and 1.3°.

**Manual check / correction.** Each motion step was approved by the operator; the board's clock was found
stuck in 2025 (mislabelled logs) and set from the laptop.

**Result / evidence.** Calibration self-check 1.2 mm live; final session 3/3 touches, 0 e-stops.
`calib/T_cam_base_20261207.json`.

---

## 2026-12-07 · ReachMate MCP server: AI inside the product, without giving it the arm

**Problem.** A therapist should be able to ask an AI assistant about a patient's progress in plain language.
But an AI agent must never be able to start the arm next to a patient.

**How AI helped.** Designed a Model Context Protocol server over the logs the session already writes:
`live_status`, `list_sessions`, `get_session`, `reach_history` (weakest direction first) and `stop_session`
(the same safe brake as the page's Stop button). There is deliberately no start tool. Inputs are validated
(no path tricks); the data layer was tested first (8 tests).

**Manual check / correction.** Three real-world problems, each fixed and verified:
- The board has no internet, so the wheels were downloaded on the laptop and installed offline.
- MCP SDK 2.x renamed `FastMCP` to `MCPServer`, so the server was ported.
- The SDK's anyio pytest plugin broke the board's older pytest; it is disabled in `pytest.ini`, and the full
  suite passes again.

**Result / evidence.** A real MCP handshake from the laptop over SSH listed all 5 tools and returned live
status, recent sessions and the reach history from the board. Also used the official hackathon CLI and RDK Docs
MCP (both installed and self-checked) to confirm that our pose pipeline matches D-Robotics' official
YOLO11-pose sample for the S100. `tools/mcp_server.py`, `tools/reach_mcp_data.py`, `tests/test_mcp_server.py`.

---

## 2026-12-07 · Pose and segmentation code checked against the official RDK samples

**Problem.** Every perception number in this project rests on `reachmate/perception/pose.py` and `reachmate/perception/person_seg.py`. A subtle mistake in
preprocessing or decoding (resize mode, NV12 layout, thresholds) would quietly shift every keypoint.

**How AI helped.** Used the official RDK Docs MCP (`search_docs`, `get_page`) to find the S100 reference pages
for YOLO11 pose and YOLO11 segmentation, then compared them with our code line by line:
- Same model files.
- Same letterbox resize and split Y/UV NV12 input.
- Same DFL box and keypoint decoding, same mask decoding (threshold 0.5) with morphology.

Then ran the official sample class and our `PoseEstimator` side by side on the board
(`tools/verify_pose_official.py`).

**Manual check / correction.** The official sample code sets its NMS IoU threshold to the *score* threshold
(0.25), while its documentation says 0.7. We keep 0.7 (as documented) and ran both variants: on these images they
give the same detections. Our score threshold is 0.4 instead of the sample's 0.25 (fewer false people in a busy
venue); the comparison used the same thresholds for both.

**Result / evidence.** Identical keypoints, 0.000 px maximum difference, with the same number of people:
4 on the official test image and 1 on our 12-07 camera frame. Segmentation was checked at code level only.

---

## 2026-12-07 · Patient-facing prompts: count only real reaches, speak at once, praise, Chinese

**Problem.** On the live screen, the team found the patient experience muddled:
- The reach measurement showed "(1/3)" before any reach had happened.
- Spoken prompts came late or were silently skipped.
- Lines without a recording fell back to a second, robotic browser voice.
- Technical text such as "path 89 mm from you, need 100" reached the patient.
- The screen also spoke during the preview, before any session had started.

**How AI helped.** Traced each symptom to its cause and redesigned the flow:
- **Delay and dropped lines:** the page downloaded every clip at the moment it was needed, polled every 400 ms,
  and dropped any line arriving within 4 s of the previous sound.
- **Hold-then-count:** a reach counts only after the palm is seen out in front and held still for 0.8 s; then
  "Got it – n of 3" is said and the next reach waits for the hand to return.
- **Voice:** all clips are preloaded, the newest waiting line plays next, and only recorded voice is used.
- **When the voice speaks:** silent in preview, after Stop and after "Session complete".
- **Praise after a clean touch:** rotating lines and streaks (`reachmate/coach/praise.py`), plus separate lines for a touch with
  lean and for a miss.
- **Chinese:** a line under every instruction, with a 58 KB Noto Sans SC subset bundled because the board is
  offline.

**Manual check / correction.** The first simulator run never counted a reach, and debugging the simulated patient
exposed two real bugs:
- One rejected keypoint reading reset the hold.
- The resting spot was re-measured while the hand was still on its way back, so later reaches did not look like
  reaches.

Both were fixed: single bad readings are skipped and real gaps still reset the hold; the resting spot is measured
once. Review found one misleading line ("can't see your hand" when the hand was seen but not held), which now has
its own wording.

**Result / evidence.**
- Simulator: 3/3 reaches counted, each only after the hold; praise and miss lines in the right order; 0 e-stops.
- 247 tests pass on the board.
- Every patient instruction maps to a recorded clip and a Chinese line (checked programmatically).
- `reachmate/coach/hand_init.py`, `reachmate/coach/praise.py`, `tools/live_page.html`, `tests/test_praise_and_hold.py`.
