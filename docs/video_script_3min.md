# ReachMate – 3-minute demo video script (RedNote)

**Post caption hashtags:** #DDC2026 #SweetPotatoRobot #DiguaRobot  (rules show both spellings; keep all three or confirm with organisers)
**Length:** 3:00 · **Format:** voice-over + live footage + screen captures · **Recording status:** state on screen "Real hardware, recorded on site, no speed-up" (rules require the recording status).

Every number below was measured on our hardware on 2026-12-06 (logs in the repo). Do not add claims that were not measured.

---

## 0:00 – 0:20 · The problem (hook)

**Visual:** close-up of a hand reaching slowly; text overlay of the facts. Then wide shot of the arm + patient chair.

**VO:**
> "After a stroke, getting your arm back means thousands of reaching movements – but therapists can't be there for every one, and fixed exercises quickly become too easy or too hard.
> We built ReachMate: a robot arm that turns reaching practice into a coach that adapts to you, rep by rep."

**Overlay:** "Who: stroke survivors in upper-limb rehab · What: reach-and-touch training at home or in clinic"

---

## 0:20 – 0:50 · How it works (perception → decision → execution)

**Visual:** animated diagram (or slide) over the live screen:
`Depth camera → RDK S100P (BPU: body pose + body segmentation) → adaptive coach → AIRBOT P7 arm → touch sensed in the joints`

**VO:**
> "One depth camera watches the patient. On the RDK S100P, the BPU tracks the body in 3D and segments the person from the scene.
> The coach measures your comfortable reach – the arm doesn't move – then searches the 3D space around you for safe targets: left, right, high, low, near and far.
> The arm brings the gripper to a target, always facing you. You reach and touch it – and the touch is felt through the arm's own joint torques, no extra sensor."

---

## 0:50 – 1:45 · Live demo (the core – real footage, one continuous take if possible)

**Visual:** split screen – left: patient + arm (wide); right: the live screen (instruction, 3D reach map, current-move stepper, movement tiles). Let the coach's voice be audible.

**Beats to capture (in order), VO kept short:**
1. **Seat check + reach measurement** – screen says "Reach your left hand toward the gripper…".
   > "First it checks you're seated right, then measures your reach."
2. **Targets in different directions** – arm moves smoothly to a target; "REACH and touch" + chime; touch → "Touched".
   > "Each target is placed at your personal 80% success point."
3. **Adaptation visible** – a "Level up" / "New personal best 110% → 115%" event on screen.
   > "Succeed, and the next target moves further out."
4. **Compensation caught** – lean forward on purpose once → "Sit back – reach with your arm (not counted)"; lift the shoulder → "Relax your shoulder".
   > "Cheating with your trunk doesn't count – the coach tells you, in real time."
5. **Stop and resume (reliability)** – move a hand unexpectedly during a move → arm stops gently → resumes when hands are back.
   > "If you move unexpectedly, the arm stops gently and continues when you're ready."

**Overlay (small, bottom):** "12 reps · 12/12 touches · 0 emergency stops (session 2026-12-06 08:46)"

---

## 1:45 – 2:15 · What the RDK makes possible (real machine numbers)

**Visual:** the live screen's on-board strip (BPU %, CPU cores), then a simple results card.

**VO:**
> "Everything runs on the RDK S100P – no cloud.
> Pose and body segmentation each take about 2.6 milliseconds on the BPU. The full pipeline – camera, pose, segmentation and the 3D body point cloud – runs at the camera's 30 frames per second using only 27% of the CPU and 6.5% of the BPU, alongside 50 Hz arm control.
> Planning targets in parallel on all six cores is 5.6 times faster than on one."

**Card:**
| Measured on RDK S100P | |
|---|---|
| Pose model (BPU) | 2.65 ms |
| Body segmentation (BPU) | 2.56 ms |
| Full pipeline | 30 fps · CPU 27% · BPU 6.5% |
| Target search, 1 → 6 cores | 113 s → 20 s |

---

## 2:15 – 2:40 · Built on site + AI-native development

**Visual:** quick cuts – terminal with tests passing, simulator run, a commit list on GitHub, the calibration overlay image, a log with a found bug and its fix.

**VO:**
> "On site we added the adaptive coach, camera reach measurement, 3D target search, movement-quality analysis – smoothness, elbow and shoulder angles, trunk lean – the BPU body monitor and this live screen.
> We developed with an AI coding assistant: it proposed code and tests, every change was checked against a simulator and on the real arm, and we corrected it when the hardware disagreed – for example a camera bump caught by the calibration check, and a tracking glitch from a person standing behind the patient. 269 automated tests pass on the board."

> Note for the team: keep this section factual and in your own words; the rules ask to show "requirement → AI-assisted development → manual inspection → real-machine verification".

---

## 2:40 – 3:00 · Results, limits, close

**Visual:** the end-of-session report on screen ("Same target, start vs end"), then the team + arm, then the GitHub URL.

**VO:**
> "Every session ends with a fair re-test on the same targets, so progress is measured like for like.
> It's a prototype, not a medical device yet – next we want longer trials with therapists.
> ReachMate: rehab that adapts to you. Code and reproduction steps are on GitHub."

**End card:** ReachMate · github.com/<public repo> · #DDC2026 #SweetPotatoRobot

---

## Shot list / checklist before filming
- Tape the camera stand; nobody behind the patient or near the arm (both caused failures today).
- Seat: shoulder ≈ 86 cm from the arm base axis; reach with a straight elbow, same way each time.
- Page: reload, "Turn voice on" (full screen), "Test voice"; then **New session** (clears history).
- Film one full 12-rep session continuously; pick the beats above in editing. Keep the coach's voice audible.
- Capture B-roll: the live screen close-up, the arm moving to a high and a low target, a touch moment, the gentle stop.
- On screen once: "Real hardware, recorded on site, no speed-up".

## Facts to keep straight (do not overclaim)
- Measured: 12/12 touches and 0 emergency stops in the 08:46 session; personal bests up to 115% of measured reach; pipeline numbers above; 269 tests.
- Not proven: clinical improvement. One session's same-target re-test was mixed; say "measured like for like", not "patients improve X%".
- The repo must be **public** for submission (it is private now).
