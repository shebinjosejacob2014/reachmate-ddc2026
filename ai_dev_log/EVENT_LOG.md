# AI-assisted development log — event work (2026-12-05 → 12-07)

**English** · [中文](EVENT_LOG.zh-CN.md)

Everything in this file was done **during the hackathon**, by the team working with an AI coding agent in the
terminal (connected to the RDK S100P over SSH). The team set the goals, approved every arm motion and corrected the
agent when it was wrong; the agent researched, wrote code, ran the tools and read the logs. Failures are recorded as
honestly as successes.

Each entry: **problem → how AI helped → manual check / correction → result → evidence**.

## How the team guided the AI

| When (local) | What the team said | What changed |
|---|---|---|
| 12-05, throughout | Motion only after an explicit go from the person at the arm ("nothing around", "holding the wrist") | Every move was proposed first with what would move; nothing moved unattended. On 12-07 the team simplified it: a plain "go" is the approval. |
| 12-05 19:57 | "Make complex moves very slowly without affecting anything" | Staged bring-up: read-only → hold → 5 mm lift → single joints at low speed |
| 12-05 20:19 | "Start movements of each joint from its min to maximum slowly" | Joint-by-joint sweeps; the team fixed the safe box per joint from what it saw (J1, J4 −90…−20, J2 −65…0) |
| 12-05 21:48 | "Build random complicated movement inside this safe zone – and how will we prevent the collision itself?" | Self-collision capsules and floor clearance in the motion planner, then random-motion tests |
| 12-06 00:10 | "Why the hell is it getting e-stopped" | E-stops from our code replaced by gentle stops; preflight refuses instead of stopping mid-move |
| 12-06 09:32 | "There's no room for any more errors … find a more suitable way with only 1 camera" | Research on single-camera hand localisation before any new code (`reports/Single camera hand reach design.md`) |
| 12-06 09:36 | "Instead of a fixed planning, can we plan dynamically using the feedback from the camera?" | Camera-measured reach and personalised targets instead of fixed positions |
| 12-06 10:14 | "Do a deep research, we're going to push it to a clinical level; no movement till I approve" | Clinical evidence review (`reports/Clinical robotic reach training.md`) → 80 % success point, trunk-compensation gating, re-test on the baseline targets |
| 12-06 12:23 | "False touch detected" | Touch detector rebuilt from recorded taps (entry below) |
| 12-06 13:07 | "Do good research before proposing something, with proper evidence" | Standing rule from then on: measure first, show the evidence, then propose |
| 12-06 15:15 | "No, you'll make an e-stop – what if we increase the speed to 10 %?" | Speed-aware tracking limits instead of a fixed tolerance |
| 12-06 16:00 | "You're doing something wrong, I'm just 14 cm away from the arm" | Found two different distance definitions (chair edge vs shoulder-to-base); one definition, shown on screen |
| 12-06 16:33 | "Why are you just repeating targets – disperse them in 3D" | Denser 3D target grid, direction rotation, no repeats within 3 reps, demo mode |
| 12-06 18:51 | "Why are you asking me to sit too close, further in than the arm can reach?" | Seat range fixed by the team at 85–110 cm shoulder-to-base |
| 12-06 19:54 | "2 voices, why" | One voice only: recorded clips on the page, a single speaking tab |
| 12-06 evening | Turn J7, then J6, for the rest pose | Gripper-straight-down park pose the model search had missed (entry below) |
| 12-07 morning | Instructions only during a session; count a reach only after the palm is detected; praise after each touch; Chinese on screen | Patient-facing prompts reworked (last entry) |

## Mistakes we made (and what fixed them)

| Mistake | How it showed | Fix |
|---|---|---|
| Fixed 3° tracking limit and start poses at a joint limit | E-stops in normal moves (12-05) | Speed-aware limits, gentle stop, preflight that refuses |
| First touch threshold too sensitive | "False touch detected" while the patient was still | Baseline re-taken when disturbed, hysteresis, refractory period, threshold from recorded taps |
| Two distance definitions | Screen said "move closer" while the team was 14 cm from the arm | One definition (training shoulder to arm base), seat range 85–110 cm |
| Coarse target grid + far seat | The same target again and again | Denser grid, rotation, no repeats |
| A bystander tracked as the patient | A 58 cm "lean" | Seat check, robust trunk filter, regression test |
| Keypoint jitter read as speed | Implausible hand speeds; an "improvement" claim that was not real | Zero-phase low-pass, plausibility gate; the claim was retracted (entry below) |
| Laptop voice, then the page voice in every open tab | Robotic voice; an echo | Recorded clips; one speaking tab |
| Model search grid missed J7 near −80° | Rest pose only 46–71° down | The team's manual J7/J6 suggestion |
| Live page opened at the board's IP | "Page not reachable" on 12-07 | The page is reached through an SSH tunnel at 127.0.0.1:8080 |
| Two programs opened the camera at once | The camera dropped off USB on 12-07 | USB controller reset; the capture tool can no longer start or stop the preview |
| Counted "1/3" before any reach; a "can't see your hand" line when the hand was seen | Confusing prompts | Hold-then-count; separate "let's try once more" line |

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

## 2026-12-05/06 · Camera-to-arm calibration you can trust

**Problem.** Every safety distance and every target depends on knowing where the camera is relative to the arm.
The first calibration looked fine but placed the arm about 11 cm away from where it really was – a silent error that
would have put targets in the wrong place without any warning.

**How AI helped.** Built a calibration that checks itself:
- The arm moves through 5 poses while the camera records depth.
- The P7's own link meshes, placed by its kinematics, are fitted to the depth point cloud (trimmed ICP).
- An ArUco tag on the gripper is fitted at the same time, as a second, independent measurement.
- At the start of every session the tag must be within 10 mm of where the calibration predicts, otherwise the session
  refuses.

**Manual check / correction.** The team mounted the camera rigidly and taped the tag where the agent showed on a
camera frame. The camera was knocked twice on site (94–113 mm and 30 mm); both times the start check refused, as
designed, and a recalibration fixed it. On 12-07 the stand had been raised overnight and was caught the same way.

**Result / evidence.** Arm-mesh fit median 3.2 mm, tag 0.8–3.4 mm across 5 poses, start check 0.5–4.7 mm; after the
12-07 recalibration 1.2 mm live. `tools/p7_calib_capture.py`, `tools/calib_fit_arm.py`,
`reachmate/perception/calib_check.py`, `calib/`.

---

## 2026-12-06 · Touch detection from the arm's own joint efforts (and a false touch)

**Problem.** The patient touches the gripper; the system must notice reliably, with no extra sensor, and never
"see" a touch that did not happen.

**How AI helped.** Recorded the team tapping the gripper at several positions with a live bar display (threshold in
the middle, a counter of detected touches), then built a detector from those recordings: the joint efforts are turned
into an axial force through the arm's Jacobian, a rising-edge detector fires on a clear jump above the resting
baseline, and the baseline is re-measured at every pose.

**Manual check / correction.** The team reported "false touch detected" while nobody touched the arm. The
recordings showed why: after a tap the efforts rebound and drift slowly, and a baseline measured while someone touched
(or while the arm settled) set the level wrong. Fix, each case covered by a test (resting noise, light tap, offset with
rebound, slow drift, pull direction, joint weights): a touch is released only once the signal has dropped back, a 0.6 s
refractory period follows each touch, a disturbed baseline is detected and measured again, and touches faster than
0.3 s after the cue are ignored as not real reactions. Replayed on all recordings: 0 false touches in 40 s untouched,
13 of about 14 very light taps found. A shorter refractory period caught one more tap but started double-counting, so
the safer setting was kept. The team then re-tested live at four positions: 15 s without touching (the counter had to
stay at 0), then light and normal taps.

**Result / evidence.** No false touches in the following live sessions; real taps measured 1.4–17× the resting
noise, live touches 1.2–7× the threshold. `reachmate/motion/touch_detect.py`, `tests/test_touch_detect.py`.

---

## 2026-12-06 · The adaptive coach: from a fixed staircase to a Bayesian reach model

**Problem.** Targets that stay the same become too easy or too hard within minutes, and research says repetition only
helps if difficulty keeps pace with the patient.

**How AI helped.** After the team asked for clinical-level research, the agent reviewed the evidence on robot-aided
reach training and proposed the design:
- First a simple staircase (3 clean successes → 5 % further, 1 failure → 5 % closer).
- Then, because a staircase wastes reps finding the edge, a Psi-style Bayesian model per direction:
  P(clean touch | distance), updated after every rep.
- Training targets sit at the predicted **80 % success** point, with a probe near 50 % every few reps.
- A touch with trunk lean beyond the gate is **not counted** (a "clean" touch only).
- The session ends with a re-test on exactly the baseline targets, so start and end can be compared fairly.

**Manual check / correction.** The team saw the same target repeated and asked for targets spread in 3D; the agent
found the cause (coarse grid plus a far seat), densified the grid, rotated directions and banned repeats within 3
reps. The team also set the demo rules: every direction unlocked, no repeats, no carry-over from earlier sessions.

**Result / evidence.** Live sessions with targets in up to 7 directions, 90/96 touches over 8 sessions.
`reachmate/coach/reach_model.py`, `reachmate/coach/adapt_core.py`, `tests/test_reach_model.py`,
`tests/test_adapt_core.py`, `reports/Clinical robotic reach training.md`.

---

## 2026-12-06 · Movement quality: a claim we had to retract

**Problem.** Therapists judge *how* a patient reaches: smoothness, number of corrections, elbow extension, trunk lean,
shoulder hiking. We wanted the same numbers from one camera.

**How AI helped.** Implemented the standard measures (SPARC smoothness, movement units, joint angles, trunk shift)
from the 3D keypoints of every rep.

**Manual check / correction.** An early report said movement quality had "improved" during a session. Checked
against the real recordings, it did not hold: the keypoints jitter about 13 mm per frame, which the speed estimate
turned into fake speed peaks. The claim was retracted. Fix: a zero-phase low-pass filter, the reach onset measured
relative to the hand's own rest, and a plausibility gate that flags impossible speeds instead of reporting them. The
report now only compares first and last thirds on different targets as "indicative".

**Result / evidence.** On 12 recorded real reaches, clean reaches show 1 movement unit and SPARC −1.6 to −1.8, typical
of smooth reaching. `reachmate/coach/movement_quality.py`, `tests/test_movement_quality.py`, `data/recordings/`.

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
