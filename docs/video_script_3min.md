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

## PART 2 – THE SCRIPT (spoken voice-over, ~440 words ≈ 3:00 at 150 wpm; shot cues in [brackets])

### 1 · The gravity of the problem (0:00 – 0:40)

[S18: empty chair beside the still arm, slow push-in. Black title: "4.2 million"]
> Every year, about **4.2 million people in China have a stroke**. Nearly **29 million** are living with its after-effects today.
> [close-up: a hand trying to reach a cup]
> Three out of four survivors are left with some impairment – and for many, it is the arm: reaching for a glass, a door handle, a hand to hold.
> [title cards, one per line]
> The arm can relearn – but only through thousands of guided, challenging repetitions. A typical therapy session manages about **thirty**.
> And there are only around **3.6 rehabilitation therapists for every 100,000 people** – far below the national target of 12.
> So most of the practice that recovery needs simply never happens.

Sources (keep in the video description): GBD 2023 via China stroke statistics; China Stroke Report (via 环球网); China Daily 2025-03-06 (3.57/100k, 2024); Lang et al., Arch Phys Med Rehabil 2009 (≈32 reps/session, US data).

### 2 · Our solution: ReachMate (0:40 – 1:00)

[S1 wide: patient sits down, the arm wakes up; title "ReachMate"]
> We built **ReachMate**: a robot arm and a depth camera that turn reaching practice into a coach – one that measures you, challenges you, and adapts to you, rep by rep.
> Research shows it isn't just the number of repetitions that matters, but keeping each one at the right difficulty. That is exactly what ReachMate automates – so one therapist can supervise several patients, and practice can continue between visits.

### 3 · How it works, step by step (1:00 – 2:10)

[S3: gripper tag close-up + "calibration OK"]
> Every session starts with a self-check: a marker on the gripper confirms the camera and the arm still agree to within a few millimetres. If anything was bumped, it refuses to start.
[S2: patient standing → "Please sit down in the chair" → seated]
> The coach waits until you are seated at the right distance – and tells you what to do.
[S4: three reaches, arm still]
> Then it measures your comfortable reach with the camera alone. The arm doesn't move.
[S5: arm to a side target and a high target, gripper facing the patient; S10 3D reach map]
> From that, it searches the space around you – left, right, high and low – for targets that are safe and that the gripper can present facing you, and moves there smoothly.
[S6: fingertip touch close-up, chime, "Touched"]
> You reach out and touch the gripper. The touch is felt through the arm's own joint torques – no extra sensor.
[S10: "Level up", "New personal best 110% → 115%"]
> Each target sits at your personal eighty-percent success point. Succeed, and the next one moves further out; struggle, and it comes back.
[S7: lean → "Sit back – not counted"; S8: "Relax your shoulder"]
> Stroke survivors often cheat with the trunk or hike the shoulder. ReachMate sees it in 3D, tells you instantly, and doesn't count that touch.
[S9: hand lifted mid-move → soft stop → resume]
> If you move unexpectedly, the arm stops gently and continues when you're ready.
[S10 movement tiles; S11 report]
> Every reach is analysed – smoothness, corrections, elbow extension, trunk lean – and each session ends by repeating the starting targets, so change is measured like for like.

### 4 · Powered by the RDK S100P (2:10 – 2:30)

[S10 on-board strip, S12 segmentation overlay, S14 numbers card]
> Everything runs on one RDK S100P – no cloud. Its BPU runs body pose and person segmentation in about **2.6 milliseconds each**; fused with depth, they give a live 3D model of the patient. The whole pipeline runs at the camera's 30 frames per second using just **27% of the CPU and 6.5% of the BPU**, alongside 50-hertz arm control – and planning on all six cores is **5.6 times faster**.

### 5 · Built and verified on site (2:30 – 2:48)

[S15 simulator + "269 passed"; S16 commit list; S13 calibration image]
> We built ReachMate on site with an AI coding assistant. Every change went through a full simulator, 269 automated tests and the real arm – and when the hardware disagreed, we found out why and fixed it: a camera knock, a tracking glitch from someone standing behind the patient. In our final session: **twelve touches out of twelve, zero emergency stops**.

### 6 · Close (2:48 – 3:00)

[S17 arm folds to rest; team; end card with GitHub URL + hashtags]
> ReachMate is a prototype today. Next: trials with therapists, and a coach in every rehab ward and every home that needs one.
> **ReachMate – rehab that adapts to you.**

On-screen once (any section): "Real hardware · recorded on site · no speed-up".
Coach voice: keep it audible under the VO in section 3 (duck the VO music, not the coach).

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
