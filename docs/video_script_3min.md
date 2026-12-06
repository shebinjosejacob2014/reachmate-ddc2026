# ReachMate – 3-minute demo video: detailed script + shot plan

Post on RedNote with **#DDC2026 #SweetPotatoRobot #DiguaRobot** (rules show both spellings). Required content: problem,
solution, RDK real-machine effect, AI-native development, on-site additions. Judges score: reliability (repeatable,
stop/resume), scenario value, RDK + models + perception + execution integration, AI-native evidence, reproducibility.
All numbers below were measured on our hardware on 2026-12-06. Show once on screen: **"Real hardware, recorded on site, no speed-up."**

Cameras: **CAM A** phone on a tripod, wide (patient side-on, arm and screen in frame) · **CAM B** handheld phone for
close-ups · **SCR** Mac screen recording (QuickTime > New Screen Recording) of the live page / terminal / files.

---

## PART 1 – SHOOT PLAN (what to shoot now, in this order)

Total ≈ 60–75 min. Shots marked ⚙ move the arm: nobody near the arm except the seated patient; say "go" to the operator.

| # | Shot | Camera | Feature shown | How to trigger | Arm? |
|---|------|--------|---------------|----------------|------|
| S1 | **Full live session, one continuous take** (≈ 7 min) | CAM A + SCR at the same time | everything below in context | page → Turn voice on → **New session** → confirm | ⚙ |
| S2 | Seat check: patient walks in **standing**, voice says "Please sit down in the chair", sits, "seated" | CAM A | seat check + standing detection | it is the start of S1 – start CAM A before pressing New session | – |
| S3 | Tag check close-up: gripper with the ArUco tag, page/terminal "calibration OK: tag within x mm" | CAM B + SCR | camera-to-arm calibration self-check | start of S1 | – |
| S4 | Reach measurement: patient reaches 3×, arm stays still, voice prompts | CAM A | camera-measured reach, arm still | in S1 | – |
| S5 | Arm moving to a **high** target and to a **side** target, gripper always facing the patient | CAM B (follow gripper) | 3D targets, smooth motion, facing | during S1 reps | ⚙ |
| S6 | **Light fingertip touch** close-up → page "Touched", chime | CAM B macro | touch felt through joint torques, no sensor | during S1, any rep | ⚙ |
| S7 | **Lean forward** with the trunk on purpose → "Sit back – reach with your arm (not counted)" | CAM A + SCR | compensation gating | one rep in S1: lean on purpose | ⚙ |
| S8 | **Lift the shoulder** while reaching → "Relax your shoulder" | CAM A | shoulder-hiking detection | one rep in S1 | ⚙ |
| S9 | **Gentle stop + resume**: during an arm move, lift the hand from the lap → arm stops softly → hand back → continues | CAM A | safe stop/resume (no e-stop) | during a move in S1 | ⚙ |
| S10 | Page close-ups: 3D reach map rotating, current-move stepper, movement tiles, on-board strip (BPU/CPU), event "New personal best" / "Level up" | SCR (zoom in editing) | live screen, adaptation, RDK load | recorded in S1 | – |
| S11 | End-of-session report: "Same target, start vs end", success, reaction | SCR + terminal REPORT lines | fair re-test | end of S1 | – |
| S12 | Body segmentation overlay picture + closest-body numbers | SCR: open `logs/images/seg_overlay.jpg` | BPU person segmentation + depth body cloud | Finder/Preview | – |
| S13 | Calibration fit overlay (arm model drawn on the depth image) | SCR: `calib/captures_20261206/center0_fit.jpg` | 3 mm arm-shape calibration | Preview | – |
| S14 | Benchmark card + the report | SCR: `reports/RDK_vs_RaspberryPi.md`, `reports/bench_compute.json` | real RDK numbers | open files | – |
| S15 | Simulator run + tests passing | SCR: terminal `python tools/sim_session.py --demo --reps 4` (board), `pytest` → 269 passed | reproducibility, verification | terminal | – |
| S16 | Development evidence: GitHub commit list (fix: camera knock, trunk glitch, retry…), a log with the found bug, the fix diff | SCR: github.com repo commits page | AI-native development + manual verification | browser | – |
| S17 | Park at the end: arm folds to the rest pose, tag still facing the camera | CAM A | safe park | ask operator (planned move) | ⚙ |
| S18 | B-roll: RDK S100P board close-up (lights), depth camera on its stand, arm base, team at the workstation | CAM B | hardware | – | – |

Tips: tape the camera stand first; nobody behind the patient (it caused a tracking glitch today); seat with the shoulder
≈ 86 cm from the arm base; reach with a straight elbow, same each time. If a take fails, press **New session** again –
it clears the history so every take starts fresh.

---

## PART 2 – EDIT SCRIPT (3:00, shot by shot)

| Time | Shot(s) | On screen (picture) | Voice-over | Text overlay |
|------|---------|---------------------|------------|--------------|
| 0:00–0:08 | S18, S1 wide | arm idle, empty chair, hand close-up | "After a stroke, regaining arm movement takes thousands of reaching movements." | **ReachMate** |
| 0:08–0:18 | S1 wide | patient sits down | "Therapists can't supervise every one, and fixed exercises are soon too easy or too hard." | "Upper-limb rehab · stroke survivors" |
| 0:18–0:25 | logo/title over S10 | live screen | "ReachMate is a robot coach that adapts to you, rep by rep – all on one RDK S100P." | "Real hardware · recorded on site · no speed-up" |
| 0:25–0:40 | diagram over S12/S10 | camera → RDK (BPU) → coach → arm | "One depth camera. On the RDK's BPU we run body pose and person segmentation, and fuse them with depth into a 3D body." | "Perception: YOLO11 pose + seg on BPU" |
| 0:40–0:48 | S3 | tag close-up + "calibration OK" | "Every session starts by checking the camera-to-arm calibration with a tag on the gripper – if the camera was bumped, it refuses." | "Self-check: tag within 1–4 mm" |
| 0:48–0:58 | S2 | standing → "Please sit down" → seated | "It waits until you're seated at the right distance, and tells you what to do." | "Seat check" |
| 0:58–1:08 | S4 | 3 reaches, arm still | "Your reach is measured by the camera – the arm doesn't move." | "Reach measured: arm stays still" |
| 1:08–1:18 | S5 + S10 reach map | arm to high & side targets | "It then searches the 3D space around you – left, right, high, low – for safe targets, planned on all six cores." | "3D targets · 6-core planning" |
| 1:18–1:28 | S6 | fingertip touch, "Touched" | "You reach and touch the gripper. The touch is felt through the arm's own joint torques – no extra sensor." | "Touch from joint torques" |
| 1:28–1:40 | S10 events | "Level up", "New personal best 110 → 115%" | "Targets sit at your personal 80% success point. Succeed, and the next one moves further out." | "Adaptive: Bayesian reach model per direction" |
| 1:40–1:50 | S7 | lean → "Sit back (not counted)" | "Leaning with the trunk doesn't count – a classic stroke compensation." | "Compensation caught live" |
| 1:50–1:57 | S8 | "Relax your shoulder" | "Hiking the shoulder is flagged too." | – |
| 1:57–2:07 | S9 | arm stops softly, resumes | "If you move unexpectedly, the arm stops gently and continues when you're ready – no emergency stops in our sessions." | "12/12 touches · 0 e-stops" |
| 2:07–2:15 | S10 tiles | smoothness, corrections, elbow, shoulder | "Every reach is analysed in 3D: smoothness, corrections, elbow extension, trunk lean." | "Movement quality per reach" |
| 2:15–2:22 | S11 | Same target, start vs end | "The session ends with a fair re-test on the same targets, so change is measured like for like." | "Fair re-test" |
| 2:22–2:35 | S10 strip + S14 card | BPU %, CPU cores; card | "All on board: pose and segmentation take about 2.6 ms each on the BPU; the full pipeline runs at 30 fps with 27% CPU and 6.5% BPU, beside 50 Hz arm control. Planning is 5.6× faster on six cores." | card: 2.65 ms · 2.56 ms · 30 fps · 113 s → 20 s |
| 2:35–2:50 | S15, S16, S13 | sim, tests, commits, fit image | "Built on site with an AI coding assistant: every change went through a simulator, 269 automated tests and the real arm – and when the hardware disagreed, we fixed it, like a camera knock and a tracking glitch." | "Requirement → AI-assisted code → manual check → real arm" |
| 2:50–3:00 | S17, team, end card | arm parks; team | "ReachMate – rehab that adapts to you. A prototype today; next, trials with therapists. Code and steps on GitHub." | GitHub URL · #DDC2026 #SweetPotatoRobot |

**Voice:** keep the coach's own voice audible under the VO during S2–S9 (lower music). **Music:** soft, no lyrics.

---

## PART 3 – Feature checklist (each must appear at least once)
- [ ] Calibration self-check with the tag (S3) · arm-shape calibration image (S13)
- [ ] Seat check with spoken guidance, standing detection (S2)
- [ ] Camera-measured reach, arm still (S4)
- [ ] 3D target search, directions incl. high/side, gripper facing the patient, smooth motion (S5)
- [ ] Touch from joint torques (S6)
- [ ] Adaptive coach: level up, personal best, no repeated targets, warm-up → baseline → training → re-test (S10, S11)
- [ ] Trunk-lean gating (S7) · shoulder hiking (S8) · quality-drop rest + easier targets (appears if it triggers; else mention)
- [ ] Movement quality tiles (S10)
- [ ] Gentle stop + resume, 0 e-stops (S9)
- [ ] BPU segmentation + body cloud (S12, on-board strip)
- [ ] Live page: voice, full screen, 3D reach map, current-move stepper, New session / Clear history (S10)
- [ ] RDK numbers / Pi comparison (S14)
- [ ] Simulator + 269 tests + GitHub commits (S15, S16)
- [ ] Safe park with the tag facing the camera (S17)

## Facts – do not overclaim
- Measured: 12/12 touches, 0 e-stops (session 08:46); personal bests to 115% of the measured reach; pipeline numbers; 269 tests.
- Not proven: clinical improvement. Say "measured like for like", never "patients improve X%".
- Before submitting: the repo must be public, the README needs member contributions / on-site additions / test results.
