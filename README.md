# ReachMate – an adaptive robotic reach coach for stroke rehabilitation

**English** · [中文](README.zh-CN.md)

**Team Coders Cafe · D-Robotics Hackathon 2026 (地瓜机器人黑客松) at DDC 2026, Shanghai**

A robot arm that coaches stroke survivors through reach-and-touch therapy. It measures each patient's reach with a
depth camera, places targets around them in 3D, adapts every repetition, and refuses to count a reach that cheats
with the trunk or shoulder. **Everything runs on a D-Robotics RDK S100P – no cloud.**

![ReachMate as seen by the RDK S100P: BPU person mask, pose skeleton and 3D body cloud of a seated patient next to the AIRBOT P7](docs/images/perception_rdk.jpg)

> 8 complete live sessions on site: **90 of 96 touches, 0 emergency stops.** Pose 5 ms and segmentation 10 ms on the
> BPU, 3000-point body cloud in 14 ms, all on the board.

---

## Things used in this project

**Hardware**

| Component | Role |
|---|---|
| D-Robotics **RDK S100P** | the only computer: BPU runs the vision models, CPU runs 3D fusion, planning, coaching, 50 Hz arm control and the web screen |
| AIRBOT P7 7-DoF arm + G2P gripper | presents the targets; its joint efforts double as the touch sensor |
| Orbbec Gemini 336L | RGB 1280×720 + aligned depth, 30 fps, about 1 m from the patient |
| ArUco tag (4×4_50, 50 mm) | taped on the gripper for the camera-to-arm calibration check |
| Chair, screen | patient seat; any browser shows the live screen |

| AIRBOT P7 with the G2P gripper and ArUco tag | Orbbec Gemini 336L on its stand | D-Robotics RDK S100P |
|---|---|---|
| ![AIRBOT P7 arm at the venue](docs/images/photo_arm.jpg) | ![Orbbec Gemini 336L depth camera](docs/images/photo_camera.jpg) | ![RDK S100P board](docs/images/photo_rdk_s100p.jpg) |

**Software and services**

| Software | Used for |
|---|---|
| RDK S100P Ubuntu 22.04 image, `hbm_runtime` | BPU inference |
| YOLO11n-pose and YOLO11n-seg (`.hbm`, bundled with the image) | body keypoints and person mask |
| `arm_p7_sdk` 1.2.8, `pyorbbecsdk2` 2.1.3 | arm (gRPC) and camera |
| Python 3.10, NumPy, SciPy, OpenCV | 3D fusion, IK, planning, analysis |
| Model Context Protocol (`mcp` 2.3) | our MCP server for AI assistants |
| D-Robotics hackathon CLI, RDK Docs MCP | official docs lookups and the check against the official pose sample |

---

## The story

### Who we help and the problem we solve
**Target users:** stroke survivors in upper-limb rehabilitation (sub-acute and chronic), and the therapists who
supervise them – in rehab wards, community centres and, later, at home.

**The problem**

| Fact | Figure | Source |
|---|---|---|
| New strokes per year in China | ≈ 4.2 million | GBD 2023, via China stroke statistics (research notes) |
| People living with stroke in China | ≈ 28.8 million | GBD 2019, *Mil Med Res* 2023 (s40779-023-00463-x) |
| Survivors with lasting impairment | ≈ 3 in 4 | China Stroke Report, as quoted by Chinese media (secondary) |
| Arm repetitions in a typical therapy session | ≈ 32 | Lang et al., *Arch Phys Med Rehabil* 2009 (US data) |
| Rehabilitation therapists per 100,000 people (China, 2024) | ≈ 3.6 (2025 target: 12) | China Daily, 2025-03-06 (secondary) |

Recovery of reaching needs many guided, *challenging* repetitions; research also shows that raw repetition count alone
does not help unless difficulty keeps pace with the patient (dose-response RCT, NCT01146379). Therapists cannot
supervise every repetition, and fixed exercises are quickly too easy or too hard.

**The specific task:** seated reach-and-touch training of the affected arm – reaching to targets at different
distances, left/right and up/down – with the difficulty adapted every repetition and compensation detected
(trunk lean, shoulder hiking), as therapists do by eye.

---

### Why reach-and-touch training helps stroke recovery – and why ReachMate is worth building
Recovering a weak arm after a stroke is motor learning: the brain relearns a movement by practising it many times,
on tasks that are meaningful and hard enough. Reaching to touch a real object is exactly such a task – it is the
core of everyday actions like taking a cup, pressing a button or opening a door. The evidence, from our clinical
review (`reports/Clinical robotic reach training.md`, sources linked there):

| What the research shows | What ReachMate does about it |
|---|---|
| **Robot-assisted arm training helps.** Cochrane 2018 (45 trials, 1,619 people): better arm function (SMD 0.35), arm strength (0.46) and daily activities (0.31), with adverse events rare | Brings robot-presented reaching practice to a low-cost arm and an on-board computer |
| **Patients get too few repetitions.** Usual therapy gives about **32 arm repetitions** per session; structured programmes reach **289–322 per session** with good tolerance and 97 % attendance | A tireless coach: one reach-and-touch cycle takes seconds, so hundreds of repetitions per session are possible without a therapist at every rep |
| **More repetitions alone are not enough.** In the Lang dose-response trial, simply more reps did not give more recovery; difficulty must keep pace with the patient | A Bayesian reach model per direction keeps every target at the patient's **~80 % success point** – the rate rehab devices aim for (ReHapticKnob ~70 %, ROBiGAME 75 %, FINGER ~80 %) |
| **Compensation must be discouraged.** Trunk restraint, including **auditory** cues, has a moderate effect on arm impairment; an auditory trunk signal matched a physical stabiliser in a pilot RCT | A spoken "sit back" / "relax your shoulder" cue in real time, and a touch with trunk lean **does not count** |
| **Feedback on every attempt helps learning** (trends favour knowledge of results/performance and auditory feedback) | Every touch is detected from the arm's joint efforts and answered at once – praise for a clean touch, a hint after a lean, "nice try" after a miss |
| **Progress must be measured fairly** – adaptive targets change every session, so trends need identical re-test targets | The session ends with a re-test on exactly the baseline targets, plus movement-quality measures (smoothness, corrections, elbow extension, trunk lean) for the therapist |
| **Therapists are scarce:** about 3.6 rehabilitation therapists per 100,000 people in China (2024) | One therapist can supervise the session from the live screen or ask the board through an AI assistant, instead of counting every rep by eye |

**Why a real touch, not a screen.** A physical target in 3D space trains real reaching – distance, direction and
height – and the touch gives an exact end of the movement, so reaction time and movement time are measured
precisely. The arm can put the target anywhere around the patient, tailored to that patient's measured reach.

**What we do not claim.** The trials show gains in arm impairment; gains in daily-life function are not proven
(in RATULS the robot group did not beat enhanced therapy at the same dose). ReachMate is designed as a **dose
amplifier next to therapist-led care**, not a replacement, and it is a prototype, not a medical device.

### Our idea
A robot arm is a patient, tireless assistant for exactly this task: it can hold a target anywhere in 3D, wait,
and move it a little further the moment the patient is ready. The depth camera watches the whole body, so the coach
can see *how* the patient reached, not just whether they did. We built that coach on the RDK S100P in three days.

---

## How it works

Everything below runs on the board; no cloud. (Rendered by GitHub from the text below.)

```mermaid
flowchart LR
  CAM["Orbbec Gemini 336L<br/>RGB 1280x720 + aligned depth, 30 fps"] --> PRE["CPU: decode, resize,<br/>NV12 for the BPU"]
  PRE --> POSE["BPU: YOLO11n-pose<br/>17 keypoints, ~5 ms"]
  PRE --> SEG["BPU: YOLO11n-seg<br/>person mask, ~10 ms"]
  CAL[("camera-to-arm<br/>calibration")] --> K3D
  CAM -- depth --> K3D["3D keypoints<br/>in the robot frame"]
  POSE --> K3D
  SEG --> CLOUD["3D body cloud<br/>~3000 points, arm removed, ~14 ms"]
  CAM -- depth --> CLOUD
  K3D --> WATCH["Session watcher<br/>seat, hands at rest,<br/>trunk lean, shoulder hike"]
  K3D --> REACH["Reach measurement<br/>hold, then count"]
  CLOUD --> MON["Body monitor<br/>closest body to the arm"]
  REACH --> TGT["3D target search, 6 cores<br/>IK, joint margins, self-collision,<br/>body keep-out, smooth route"]
  TGT --> CORE["Adaptive coach<br/>Bayesian reach model per direction"]
  WATCH --> CORE
  CORE --> MOT["50 Hz jerk-limited<br/>servo stream + guards"]
  MON --> MOT
  WATCH --> MOT
  MOT --> ARM["AIRBOT P7 arm<br/>gRPC"]
  ARM -- joint efforts --> TOUCH["Touch detector"]
  TOUCH --> CORE
  CORE --> LIVE["Live state"]
  WATCH --> LIVE
  LIVE --> WEB["Live screen + voice<br/>English and Chinese"]
  LIVE --> MCP["MCP server<br/>for AI assistants"]
```

### What the board actually sees
One camera frame of a seated person holding the left hand out, processed on the board by
`tools/make_readme_figures.py` (the arm is not moved; its joint angles are read). Numbers in `docs/images/figures.json`.

![Camera frame with the BPU person mask, pose skeleton and 3D body cloud](docs/images/perception_rdk.jpg)
*BPU pose (5.0 ms) and person segmentation (9.8 ms); the 3D body cloud (3000 points, 14 ms on the CPU) is projected
back onto the image and coloured by its distance to the arm (green: more than 20 cm).*

![The patient's body as a 3D point cloud in the robot base frame, with the arm from its joint angles](docs/images/body_cloud_3d.png)
*The same frame in 3D, in the robot's coordinates: body cloud, pose keypoints, the arm from its measured joint angles
and the camera. The closest body surface was 334 mm from the gripper. This 3D picture is what the safety checks and
the target search work with.*

![Aligned depth image with the person outline from the BPU](docs/images/depth_view.jpg)
*Aligned depth from the Gemini 336L (0.7–4.0 m) with the BPU person outline.*

### The live screen
![The live screen during a real 12-repetition session on 12-06](docs/images/live_screen_session.png)
*A real screenshot from a 12-repetition session on 12-06 (an earlier version of the screen; the "turn voice on"
prompt sits in the middle). The 3D reach map shows 7 directions with start, now and best; below it the
same-target start-vs-end table and the movement quality of the last reach; the footer shows the board's own load
(BPU 23 %, CPU 41 %, body segmentation 8.9 ms, closest body 34 cm, 52 °C). Today's version adds a Chinese line
under every instruction and label, Title Case text and the Start Session button.*

### A session, step by step
1. **Preflight** – arm state, joint margins, brake creep; refuses (never e-stops) if anything is off.
2. **Calibration self-check** – the ArUco tag on the gripper must be within 10 mm of where the arm's kinematics and
   the camera calibration predict; otherwise the session refuses (catches a bumped camera).
3. **Seat check** – waits until the patient is seated (standing is detected) with the training shoulder 85–110 cm
   from the arm base, with spoken guidance.
4. **Reach measurement** – the patient reaches out to a comfortable distance and holds, 3 times; the camera
   measures it (the arm stays still). A reach counts only once the palm is seen out in front and held still
   (0.8 s); only then is "Got it – 1 of 3" said, and the next reach waits until the hand is back in the lap.
5. **3D target search** – a dense grid around the patient (60–115 % of the reach, azimuth ±50°, elevation ±30°),
   each candidate checked for inverse kinematics with the gripper *facing the patient*, joint limits and margins,
   self-collision, keep-out zones around head/torso/forearms/thighs, and a smooth route. Runs on 6 cores.
6. **Adaptive training** – warm-up → baseline probes → training at the patient's **80 % success point** with
   probes at 50 % → **re-test on exactly the baseline targets**. Each direction has its own Bayesian (Psi-style)
   model of P(clean touch | distance). A touch with trunk lean beyond the gate (5 cm, tightening to 3 cm) is
   **not counted**. No target repeats within 3 reps; directions rotate.
7. **Touch** – detected from the arm's joint efforts (axial force via the Jacobian, rising-edge detector), no extra
   sensor; touches faster than 0.3 s after the cue are ignored as not reactions.
8. **Feedback** – "Sit back" (trunk lean), "Relax your shoulder" (shoulder hiking > 4 cm); after each touch a
   rotating praise line for a clean touch ("Great reach!", streaks at 3/5/10), a note for a touch with trunk lean,
   "Nice try" for a miss (recorded clips, `reachmate/coach/praise.py`); level-ups, personal bests; if movement quality drops (slower, less smooth, more lean),
   a 10 s rest and two easier targets.
9. **Report** – per direction: start vs now vs best; same-target start-vs-end table; movement quality.

### Safety design (prototype level)
- Smooth S-curve (jerk-limited) setpoints, speed-aware tracking limits, shadow mode: model violations cause a
  **gentle stop** (decelerate and hold), never an e-stop from our code; the hardware e-stop stays available.
- Body-aware: every planned path is checked against the patient's 3D keypoint capsules (≥ 10 cm); moves wait or
  stop if a hand leaves the lap, a wrist is hidden, or the path is blocked, and resume when clear.
- BPU body monitor (monitor only for now): the closest *real body surface* (segmentation + depth) to the arm is
  logged for every move.
- Stop at any time: the page's **Stop session** button (or Ctrl-C) brakes the arm where it is.

---

## The RDK S100P – what the board does

- **BPU:** runs body pose and person segmentation on every camera frame (2.6 ms each in the benchmark; 5–10 ms including pre- and post-processing in the capture above).
- **CPU (6 × Cortex-A78AE):** depth fusion into a 3D body, calibration check, target search in parallel on all
  cores, the adaptive coach, movement analysis, 50 Hz arm streaming and all safety checks.
- **Web server:** the live screen (camera with skeleton and target, 3D reach map, current move, movement quality,
  on-board load) and the voice, viewed from any browser. Every instruction and label also has a Chinese line
  (bundled Noto Sans SC subset, works offline). Voice clips are preloaded and play the moment a prompt appears;
  the screen is silent in preview, after Stop, and after "Session complete".
- **MCP server** (`tools/mcp_server.py`, Model Context Protocol over SSH stdio): any MCP-capable AI assistant can
  ask the board *"how did today's session go?"* or *"which reach directions are weakest?"*. Tools:
  `live_status`, `list_sessions`, `get_session`, `reach_history` (read-only) and `stop_session` (brakes the arm
  where it is). **Starting motion is deliberately not exposed** – a session only starts from the live screen,
  next to the arm.

**Ask the board – a real exchange (2026-12-07, after a 3-rep session on the arm).** An AI assistant connected to
the MCP server was asked *"How did the last session go, and which direction is weakest?"*. It called two tools:

```text
get_session("20261207_110323")
  summary: 3 reps, 2 touches, 67 %, mean reaction 2.93 s, mean trunk shift 2.1 cm, 0 lean flags
  rep 1  100% az+0 el+0   touch  3.03 s  trunk 2.2 cm
  rep 2  100% az+0 el-20  touch  2.84 s  trunk 1.7 cm
  rep 3  105% az+0 el+0   miss            trunk 2.3 cm
reach_history("demo")      weakest first
  az+0 el+0    estimated edge  94 %   best 100 %
  az+0 el-20   estimated edge 100 %   best 100 %
```
Its answer: two clean touches and one miss at 105 % straight ahead; straight ahead is now the weakest direction
(edge 94 % of the measured reach), so the coach will bring the next target there slightly closer. The assistant can
read and stop – it cannot start the arm.

The pose pipeline follows D-Robotics' official S100 sample *Ultralytics YOLO11 pose on hbm_runtime*
([RDK S docs](https://developer.d-robotics.cc/rdk_s_doc/Algorithm_Application/Python_Sample/Ultralytics_YOLO11_Pose)),
found and checked with the official RDK Docs MCP. `tools/verify_pose_official.py` runs that official sample and our
`reachmate/perception/pose.py` side by side on the board: identical keypoints (0.000 px difference) on the official test image and on
our camera frame.

**Measured on the board**

| Stage | Result |
|---|---|
| YOLO11n-pose on the BPU | 2.65 ms per frame (p95 2.83 ms) |
| YOLO11n-seg on the BPU | 2.56 ms per frame |
| 3D body point cloud (CPU) | 12–14 ms |
| Full pipeline together (camera + pose + seg + cloud) | 30 fps each (camera limit), CPU 27 %, BPU 6.5 %, 52 °C |
| 3D target search, 60 candidates | 113 s on 1 core → 20 s on 6 cores (5.6×) |

Comparison with published figures for a typical single-board computer: `reports/RDK_vs_other_SBCs.md`.

---

## What we built at the event
**Existing foundation:** the BPU pose-model wrapper `reachmate/perception/pose.py` (adapted from D-Robotics' official YOLO11-pose
sample). Everything else in this repository was built at the event.

**Built on site (2026-12-05 → 12-07), all on the real hardware:**

| Area | On-site additions |
|---|---|
| Arm bring-up | P7 kinematics/IK, motion planning checks, guards, gravity-compensation tool, park poses, brake-creep handling |
| Calibration | arm-mesh ICP + ArUco tag combined fit (3.2 mm median), automatic tag self-check at every start |
| Touch | effort-based axial touch detector, live touch preview tool, replay tools |
| Motion | 50 Hz servo streaming with jerk-limited S-curves, gentle stops, shadow mode, preflight |
| Patient | seat check (standing detection), camera-measured reach, 3D target search on 6 cores, keep-out zones |
| Coach | Bayesian reach model, adaptive core (phases, 80 % point, probes, same-target re-test, demo mode, no repeats), compensation gating, quality-drop rest |
| Measurement | movement quality (SPARC smoothness, corrections, elbow/shoulder angles, trunk lean, shoulder hiking), robust trunk-lean filter |
| On-board AI | BPU person segmentation + depth body cloud, RDK load monitor, benchmark vs typical single-board computer |
| Experience | live web screen (3D reach map, current-move stepper, pill controls, full screen, New session / Clear history / Stop), recorded voice clips |
| Verification | simulator of arm + patient, 247 automated tests, session logs and per-rep 3D recordings |
| AI in the product | ReachMate MCP server (therapist's AI assistant reads results, can stop, never start); official RDK Docs MCP + hackathon CLI used for documentation lookups |
| Day 3 (12-07) patient experience | reach measured only after the palm is held still, praise after each clean touch, instant voice (preloaded clips, nothing dropped), Chinese on screen, silent preview |
| Day 3 (12-07 morning) | camera stand found raised ≈ 7 cm overnight → detected, recalibrated, verified live (tag 1.2 mm); final 3-rep session 3/3; board clock fixed |

### Team contributions
| Member | Role and contributions |
|---|---|
| Shebin Jose Jacob | System and architecture design; software, coaching logic, perception, safety, live screen, MCP server, testing and documentation |
| Nekhil | All hardware setup: robot arm, camera and board, arm calibration, power; demo video production |

---

## Results – how we prove it works
### Live sessions on the real arm (2026-12-06, 12 reps each, shadow mode)
| Session | Touches | Clean success | Mean reaction | E-stops |
|---|---|---|---|---|
| 06:35 | 12/12 | 90 % | 2.84 s | 0 |
| 06:59 | 10/12 | 80 % | 2.72 s | 0 |
| 08:20 | 11/12 | 70 % | 2.96 s | 0 |
| 08:45 | 12/12 | 100 % | 2.52 s | 0 |
| 08:57 | 9/12 | 60 % | 2.86 s | 0 |
| 09:04 | 12/12 | 100 % | 2.90 s | 0 |
| 09:10 | 12/12 | 100 % | 3.02 s | 0 |
| 10:09 | 12/12 | 90 % | 2.95 s | 0 |
| **Total** | **90/96 (94 %)** | | | **0** |

"Clean" = touched without trunk compensation. Logs: `logs/sessions/` on the board.

**2026-12-07, after recalibration:** final 3-rep check session 3/3 touches, mean reaction 3.06 s, trunk lean
2.4 cm, 0 e-stops; calibration self-check 1.2 mm over 30 frames.

### Calibration and measurement
- Camera-to-arm calibration: arm-mesh ICP median 3.2 mm, tag error 0.8–3.4 mm across 5 poses; live start check
  0.5–4.7 mm. Two camera knocks on site were detected by the start check (94–113 mm and 30 mm) and fixed by
  recalibration. On day 3 the camera stand had been raised ≈ 7 cm overnight: recalibrated (mesh median 3.3 mm,
  tag 1.5–2.4 mm), live check 1.2 mm.
- Movement quality validated on 12 recorded real reaches: after filtering, clean reaches show 1 movement unit and
  SPARC −1.6 to −1.8 (typical of smooth reaching); implausible speeds are flagged instead of reported.

### Software verification
- 247 automated tests (unit + regression + simulator) pass on the board (`python -m pytest -q tests/`, run on
  2026-12-07); a full-session simulator
  (`tools/sim_session.py`) runs the same code against a simulated arm and patient.

### Applicable conditions
- Seated adult, affected arm visible to one fixed RGB-D camera, shoulder 85–110 cm from the arm base (best ≈ 90 cm).
- Nobody else near the arm or behind the patient in the camera view; camera stand fixed (tape it).
- Prototype for supervised use; not a medical device.

### Known issues (recorded truthfully)
- Reach measurement varies between reaches (we saw 46–58 cm in one session) → instruct "straight elbow, no lean".
- Few target directions when seated far (≥ 105 cm) or when the measured reach is very long.
- A second person in view can be tracked as the patient (mitigated: seat check, robust trunk filter).
- Camera knocks require recalibration (≈ 5 min); the start check refuses until then.
- Brake creep > 1.5° after long idle requires a 5 s gravity-compensation reset (someone holds the wrist).
- One session's same-target re-test is too short to show clinical change; 30 fps is below the 60 Hz recommended
  for clinical kinematics.

### Next steps
Feasibility study with a rehab department (repetitions per session, adherence, then Fugl-Meyer upper extremity);
bystander safety zone using the BPU segmentation; functional grasp tasks with the gripper; home version.

---

## Build it yourself
### Hardware and connections
| Part | Connection |
|---|---|
| RDK S100P | Ethernet to the arm network; Wi-Fi/Ethernet to the laptop |
| AIRBOT P7 + G2P gripper | gRPC at `192.168.25.201:50071` (arm_p7_sdk 1.2.8) |
| Orbbec Gemini 336L | USB 3 on the RDK (port 2-1 was the stable one), mounted ≈ 1 m away looking down at patient and arm |
| ArUco tag | 4×4_50 id 0, 50 mm, taped on the gripper (`calib/aruco_4x4_50_id0_50mm.png`) |

### Software
- RDK S100P image with `hbm_runtime` and the bundled models in `/opt/hobot/model/s100/basic/`
  (`yolo11n_pose_nashe_640x640_nv12.hbm`, `yolo11n_seg_nashe_640x640_nv12.hbm`).
- Python 3.10 virtual environment on the board (`python3 -m venv --system-site-packages .venv`, so it sees
  `hbm_runtime`), then `pip install -r requirements.txt` plus the vendor wheels `arm-p7-sdk==1.2.8` and
  `pyorbbecsdk2` 2.1.3. RDK S100P only; other machines are not supported. numpy, scipy, OpenCV, PyYAML and
  pytest come with the RDK image; `requirements.txt` pins the rest at the board's versions and lists all of them. The board has no
  internet: fetch the board's wheels on another computer with `pip download -r requirements.txt --platform
  manylinux2014_aarch64 --python-version 3.10 --only-binary=:all: -d wheels`, copy `wheels/` to the board, then
  `pip install --no-index --find-links wheels -r requirements.txt` there.
- Configuration: `config.yaml` (joint limits, reach targets, named poses), calibration: `calib/T_cam_base.json`.

### Run
```bash
# on the RDK, in the project folder
python tools/live_server.py &                    # live screen on http://<board>:8080
python tools/live_preview.py &                   # camera + seat guidance between sessions

# calibration (nobody near the arm; arm moves through 5 poses)
python tools/p7_calib_capture.py --yes
cd logs/calib_fit_now && python ../../tools/calib_fit_arm.py ../.. ../../calib/meshes/p7_arm_v3 \
    ../calib2/*.npz --init-tag --tag            # then copy T_cam_base.json to calib/

# a session (or press "New session" on the live screen)
bash tools/run_session.sh --init-hand left --reps 12 --shadow --demo --patient demo --yes

# on the board, without the arm moving
python tools/sim_session.py --demo --reps 12     # full session vs simulated arm + patient
python -m pytest -q tests/                       # 247 tests
python tools/bench_compute.py                    # on-board benchmark
```

Connect any MCP-capable AI assistant or agent to the board (stdio over SSH) by adding this to its
`mcpServers` configuration:
```json
{"reachmate": {"command": "ssh",
               "args": ["sunrise@<board>", "cd ~/reach_coach && .venv/bin/python tools/mcp_server.py"]}}
```
Then ask e.g. *"Summarise the last three sessions and name the weakest direction."*

Voice clips are regenerated on a Mac with `python3 tools/make_voice_clips.py`.

---

## Code
| Path | What |
|---|---|
| `reachmate/perception/` | camera stream, BPU pose (`pose.py`) and person segmentation (`person_seg.py`), 3D body cloud (`body_cloud.py`), patient watchers (`session_watch.py`, `hand_rest.py`), body monitor, calibration check |
| `reachmate/motion/` | P7 kinematics and IK, path checks, guards, jerk-limited 50 Hz servo streaming, touch detection from joint efforts, simulated arm |
| `reachmate/coach/` | reach measurement (`hand_init.py`), personalised 3D targets, Bayesian reach model, adaptive core, movement quality, spoken praise |
| `reachmate/live/` | live-screen state, on-board load monitor, voice commands |
| `tools/p7_rehab_session.py`, `tools/run_session.sh` | the session (preflight → calibration check → seat → reach → targets → adaptive reps → report) |
| `tools/live_server.py`, `tools/live_page.html`, `tools/live_preview.py` | live screen (English + Chinese, recorded voice) and the between-sessions preview |
| `tools/p7_calib_capture.py`, `tools/calib_fit_arm.py` | camera-to-arm calibration (arm-mesh ICP + ArUco tag) |
| `tools/mcp_server.py`, `tools/reach_mcp_data.py` | MCP server for AI assistants (read results, safe stop, never start) |
| `tools/sim_session.py` | full session against a simulated arm and patient |
| `tools/make_readme_figures.py`, `tools/verify_pose_official.py`, `tools/bench_compute.py` | live captures in `docs/images/`, check against the official pose sample, on-board benchmark |
| `tests/` | 247 automated tests |
| `config.yaml`, `calib/` | arm limits, named poses, model path; calibration snapshots and arm meshes |

---

## Development process (AI-native)
Required by the competition: at least one complete loop of *requirement → assisted code/strategy development →
manual inspection and modification → real-machine verification*. Examples from this build (commits in this
repository show each step):

| Requirement | Development | Manual inspection / correction | Real-machine verification |
|---|---|---|---|
| Never e-stop during normal use | gentle stops, shadow mode, preflight that refuses | early versions e-stopped on a fixed 3° tracking limit and on start poses at a limit → made speed-aware, refuse instead | 8 sessions, 0 e-stops |
| Targets must vary in 3D | dense grid search, direction rotation, no repeats | user saw repeated targets → root cause: coarse grid + far seat; grid densified, demo mode | targets in up to 5 directions live |
| Trust the measurements | movement-quality metrics | real recordings showed 13 mm/frame keypoint jitter giving fake speeds → zero-phase low-pass, relative onset, plausibility gate; an earlier "improvement" claim was retracted | validated on 12 recorded reaches |
| Robust to the real room | seat check, robust trunk filter, retry logic | a bystander was tracked as the patient (58 cm "lean"); a camera knock; retries burned in 0.3 s → each fixed with a regression test | sessions after the fixes completed |
| Calibration you can trust | ICP + tag fit, start self-check | silent 11 cm error found early → combined fit + automatic check | knocks detected twice, recalibrated to 0.5 mm |
| Day-3 restart must be safe | morning checklist: copy calibration, brake-creep check, camera check | creep 4.7° on J4 → gravity-comp reset with the wrist held; a frame comparison showed the camera stand raised ≈ 7 cm → recalibration | tag check 1.2 mm live, 3/3 touches |
| Therapists should query results with AI | MCP server over the existing session logs; read-only + safe stop, no start | MCP SDK 2.x renamed its server class and its anyio plugin broke the board's pytest → ported, plugin disabled in `pytest.ini`; board offline → wheels copied from the laptop | real MCP handshake over SSH: 5 tools listed, live status, sessions and reach history returned from the board |
| Code must match the vendor's reference | RDK Docs MCP: search and read the official S100 YOLO11 pose and seg samples; compare with `reachmate/perception/pose.py` / `reachmate/perception/person_seg.py`; run both side by side | found the official sample passes its score threshold as NMS IoU while its docs say 0.7; we keep 0.7 and checked both variants | 0.000 px keypoint difference, same detections, on 2 images on the board |
| Clear instructions, instant voice | hold-then-count reach measurement, praise lines, preloaded clips, Chinese line, silent preview | team saw counts announced before any reach, prompts spoken late or not at all, a second robotic voice; the simulator then exposed two more bugs (one bad keypoint reset the hold; the rest spot was re-measured while the hand was still out) | simulator: 3/3 reaches counted only after holding, praise and miss lines in order; 247 tests on the board |

**Day 3:** adopted the official hackathon CLI and RDK Docs MCP; used them to verify the pose pipeline against
D-Robotics' official sample and to check the submission rules.

Detailed entries, how the team guided the AI and the mistakes we made: `ai_dev_log/EVENT_LOG.md` (中文: `ai_dev_log/EVENT_LOG.zh-CN.md`). How AI took part at each stage: `ai_dev_log/README.md`.

---

## Links
- Demo video (RedNote, #DDC2026 #DiguaRobot #SweetPotatoRobot #地瓜机器人): [Watch on RedNote](https://www.rednote.com/discovery/item/6b1629e7000000000a03a721?source=webshare&xhsshare=pc_web&xsec_token=YBdLrzxyCsgvXEjO0BKOjs9t29uiUxZ8hlgi3H_Dp81tM=&xsec_source=pc_share)
- Benchmark report: `reports/RDK_vs_other_SBCs.md` · research: `reports/`, `research_notes/`
