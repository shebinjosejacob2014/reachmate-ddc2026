# Safe final approach of a gripper to a human palm with one fixed (eye-to-hand) RGB-D camera

Scope: AIRBOT P7 (7-DOF) with closed parallel gripper, Orbbec Gemini 336L about 1 m from the scene, target is fingertips about 2 cm from a seated person's raised palm. Known errors: camera-to-base calibration 1-2 cm, keypoint error 1-1.5 cm. The arm offers a planner mode and a streaming servo mode. Research done 2026-12-06. About 16 tool calls; several primary sources (ISO text, Chaumette & Hutchinson tutorials, ViSP docs) were not fetched. Those claims are marked as inference or gap.

## Q1. Eye-to-hand visual servoing where gripper and target are measured in the same camera (calibration cancellation, rates, gains, accuracy)

### Takeaway
The proven, simplest pattern is a "relative" position-based servo (PBVS). Measure the gripper tip and the target in the same camera frame, subtract them (delta_p = p_target - p_gripper), rotate the difference into the base frame, and command v = lambda * delta_p at low gain with a velocity cap. Translational calibration error cancels exactly. Rotational calibration error only scales the error vector by O(|dR| * |delta_p|), so it shrinks to near zero as the gap closes. A 2026 RGB-D eye-to-hand system using this method reached 6.6 mm closure error at 20 Hz, lambda = 0.5 1/s, |v| <= 0.05 m/s.

### Cited findings
- Hu, Cheng, Tan, Li, Shen, "Active Observation for Robust Visual Servoing in Robotic Manipulation" (arXiv 2611.30658, 2026 preprint):
  - Both target and gripper tip are detected in the same RGB-D image and back-projected to 3D in the camera frame. The paper defines a "Relative Servo Error" delta_p_C = p_T - p_G, then rotates it into the base frame (e_p = R_BC * delta_p_C). "This displacement is computed before either point is transformed into a robot base frame." — [arXiv 2611.30658](https://arxiv.org/pdf/2611.30658)
  - "Residual rotational calibration error dR biases e_p by O(||dR|| ||delta_p_C||), and this bias shrinks as the gripper approaches the target." — [arXiv 2611.30658](https://arxiv.org/pdf/2611.30658)
  - Control law: v = g(t) * lambda * e_p with lambda = 0.5 s^-1, Cartesian speed cap ||v|| <= 0.05 m/s, pure P control ("target is stationary and measurements are low-pass filtered"). A 3-DOF Cartesian command is mapped to joints by damped-least-squares resolved rate, with orientation held fixed. — [arXiv 2611.30658](https://arxiv.org/pdf/2611.30658)
  - Confidence gate: motion runs only while sqrt(c_T * c_G) >= c_gate = 0.5. Recovery triggers if confidence < 0.6 for 15 cycles, and resumes at >= 0.8 for 5 cycles. Timeout 10 s. — [arXiv 2611.30658](https://arxiv.org/pdf/2611.30658)
  - Three phases: (1) full 3D approach; (2) fine alignment inside a proximity zone, with one axis locked and a range gate requiring K_stable = 3 consecutive in-window frames; (3) "blind" final move below eps_g = 0.02 m, where lateral commands are frozen and only approach-axis motion continues. — [arXiv 2611.30658](https://arxiv.org/pdf/2611.30658)
  - Loop rate: PBVS at 20 Hz. Hardware: Intel RealSense D435i and 6-DoF Piper arms. Perception: GroundingDINO + CSRT tracker. — [arXiv 2611.30658](https://arxiv.org/pdf/2611.30658)
  - Results (50 trials x 9 objects): with the relative error, a fixed eye-to-hand camera reached 64% success at 12.7 mm closure error, and the full active-observer system reached 94% at 6.6 mm. Removing the relative error (transforming each point to base separately) raised error from 6.6 mm to 14.5 mm and dropped success from 94% to 76%. Eye-in-hand wrist camera: 52% at 18.3 mm. — [arXiv 2611.30658](https://arxiv.org/pdf/2611.30658)
  - Calibration stress test: random translational hand-eye offsets of 10, 20 and 30 mm were injected. With the relative error the system kept 86% success at 30 mm. Without it, success fell to 30%. — [arXiv 2611.30658](https://arxiv.org/pdf/2611.30658)
  - Safety in the same paper: link capsules (radius 0.035 m) with stop/slow thresholds of 0.05/0.15 m and linear velocity scaling in between. — [arXiv 2611.30658](https://arxiv.org/pdf/2611.30658)
- Classic analysis (Chesi & Hashimoto 2004, via search abstract): static-eye and hand-eye configurations with position-based and image-based laws are locally stable under small calibration errors, but the hand-eye position-based configuration shows a steady-state error. — [Search abstract, Fuji Press JRM](https://www.fujipress.jp/jrm/rb/robot001600020178/) (abstract only, full text not read)
- Taylor et al.: a controller that regulates both translation and rotation can be robust to large calibration errors. — [Taylor ICRA00](https://www.seas.upenn.edu/~cjtaylor/PUBLICATIONS/pdfs/TaylorICRA00.pdf) (snippet only)

### Inferences
- For this project, compute e = R_base_cam * (p_palm_target_cam - p_tip_cam), where both points come from the same RGB-D frame. Send v = clip(lambda * e, 0.05 m/s) on the streaming Cartesian servo. The 1-2 cm ICP calibration error then drops out, except for its rotational part. Example: a 2 degree rotation error (0.035 rad) at a 30 cm gap biases the command direction by about 1 cm, and at a 5 cm gap by about 1.7 mm. The servo is self-correcting because each new frame re-measures both points.
- Remaining error budget at the final gap = tip measurement error + palm measurement error + rotational bias. With 1-1.5 cm keypoint error on the hand, keypoint noise becomes the limiting term, not calibration. Average over N frames (median of 5-10) and use a depth-plane fit on the palm rather than a single keypoint (see Q5).
- Use PBVS with a 3-DOF translational error and keep orientation fixed (palm-normal approach pose computed once). This is simpler than IBVS (no interaction matrix or depth estimation) and is what the cited system did. Expected accuracy with an eye-to-hand RGB-D camera is about 7-13 mm (cited range). That fits a 2 cm stop-short target if a safety margin is held (for example aim for 3 cm and let the human close the gap).
- 20 Hz with lambda = 0.5 1/s is very conservative. The time constant is 2 s, so 30 cm of travel takes about 6 s (speed-capped). At 30 fps camera, 10-20 Hz Python on aarch64 is feasible. Latency of about 100 ms with lambda = 0.5 gives a loop phase margin far from instability. Keep lambda * latency << 1 (inference, standard discrete-time P-loop reasoning).
- Measure p_tip in each frame. Do not assume it from forward kinematics. Using FK for the tip reintroduces the calibration error, which is the whole point of same-frame measurement. A hybrid that is still robust: measure the tip optically when visible, and when occluded propagate tip = last_measured_tip + (FK_now - FK_at_last_measurement). Only the relative FK motion is used, which is accurate.

### Gaps
- Did not fetch Chaumette & Hutchinson "Visual Servo Control Part I/II" (IEEE RAM 2006/2007) or the ViSP eye-to-hand tutorial, so their specific gain and rate recommendations are not cited here.
- arXiv 2611.30658 is a preprint (not peer-reviewed) with a moving observer arm. The "Fixed" row (64% / 12.7 mm) is the most comparable to this setup. Its targets were tabletop objects, not hands.
- No source found that does eye-to-hand relative PBVS toward a human hand specifically.

## Q2. Measuring the gripper tip in the image (markers vs model projection + depth)

### Takeaway
A fiducial (AprilTag 36h11 or ArUco) rigidly mounted on the gripper, facing the camera, with a measured fixed offset from tag to fingertip, is the fastest reliable 1-day option. Combine tag corners with aligned depth instead of trusting monocular tag pose. Model-based tracking (render mesh, ICP) is more accurate in principle but more work.

### Cited findings
- Gemini 336L depth intrinsics: fx = fy = 620 px at 1280x800, 410.7 px at 848x480, 310 px at 640x400. Baseline 95 mm. Depth FOV 90 x 65 degrees. — [Orbbec Gemini 330 Series Datasheet V1.6](https://download.kamami.pl/p1203693-Gemini-330-series-Datasheet-V1.6.pdf)
- 336L RGB module is global shutter (rolling on 336 non-L), with up to 1280x800 @ 30 fps. Depth also up to 1280x800 @ 30 fps. — [Orbbec Datasheet V1.6](https://download.kamami.pl/p1203693-Gemini-330-series-Datasheet-V1.6.pdf)
- AprilTag accuracy evidence is weak. A 2026 quadruped/UAV paper reports p95 aligned position errors of about 30 mm and 45 mm across resolutions, with error growing with distance. — [arXiv 2610.06215](https://arxiv.org/pdf/2610.06215) (search snippet only). TopoTag's comparison ranks AprilTag 36h11 lowest error among AprilTag/ArUco families. — [TopoTag arXiv 1908.01450](https://arxiv.org/pdf/1908.01450) (snippet). Rankings between ArUco and AprilTag conflict across studies (search summary).
- Precedent for learned detection of the gripper: the relative-servo paper detected the gripper tip with GroundingDINO + CSRT tracking, not a marker, and still achieved 6.6-12.7 mm. — [arXiv 2611.30658](https://arxiv.org/pdf/2611.30658)

### Inferences
- Pixel footprint at 1 m: 1280x800 gives about 1.6 mm/px and 848x480 about 2.4 mm/px (1000/fx). Tag corner detection is subpixel, so lateral (x,y) error of a 4-5 cm tag at 1 m should be a few mm. Monocular tag depth (z) is the weak axis. Use the depth map median over the tag interior for z, which the 336L gives at about 2 mm RMS at 1 m (see Q5).
- Practical tips:
  - Use a matte, flat tag of at least 40-50 mm, mounted on the gripper's camera-facing side or on a small bracket. Measure tag-to-fingertip offset in the gripper frame once with calipers. Tip = tag_pose * offset. Errors in tag orientation multiply the offset length, so keep the offset short (< 10 cm).
  - Alternatively put the tag at the closed fingertips themselves, for example a small cube with tags on two faces so one stays visible as the wrist rotates.
  - Align depth to color (hardware D2C available on 336L per datasheet tables 4-6-3/4-6-4) before reading depth at tag pixels.
  - Avoid IR-reflective or glossy tag surfaces. The 336L IR projector may wash out stereo matching on shiny plastic.
  - Detection fails if the tag is too oblique (more than about 60-70 degrees). Orient it toward the camera along the final approach pose.
- The no-marker option is mesh-projection: project the gripper CAD mesh using FK + calibration, then run local ICP on the depth points inside the projected silhouette to get a corrected tip. More robust to occlusion but 0.5-1 day of extra work. Only worth it if the tag is unacceptable.
- The hybrid FK-delta trick from Q1 covers short tag dropouts (for example when the hand passes in front).

### Gaps
- No reliable published number found for AprilTag/ArUco position error specifically at 1 m with an RGB-D camera. Validate on-site by touching the tip to a known point.
- Did not fetch ViSP's model-based tracker (vpMbGenericTracker) accuracy figures.

## Q3. Approach strategies for reaching a human (standoff then creep, palm-normal approach, speed vs distance, handover last 10 cm)

### Takeaway
Use the same staged pattern that works in grasping and handover papers. (1) Planner moves to a standoff pose about 10-15 cm out along the palm normal. (2) Closed-loop relative servo with a confidence gate and a speed cap of about 5 cm/s. (3) Final creep at 1-2 cm/s along the palm-normal axis only, with lateral frozen, stopping at the gap threshold. Freeze on any lost detection or hand motion. Then the person closes the last 2 cm.

### Cited findings
- The staged approach, fine alignment and blind final axis-only motion below 2 cm, with confidence gating and capsule slow/stop at 0.15/0.05 m, is the scheme used in [arXiv 2611.30658](https://arxiv.org/pdf/2611.30658) (details in Q1). In ablation, removing the two-phase structure cut success from 94% to 80% and raised error to 8.7 mm. Removing uncertainty handling gave 86% at 7.8 mm. — [arXiv 2611.30658](https://arxiv.org/pdf/2611.30658)
- In human-to-robot handover with a gripper-mounted RGB-D camera, hand and body segmentation masks (egohands_ros, bodyparts_ros) are updated in real time, and human pixels are excluded from grasp candidates. 81.9% success over 13 objects. — [Rosenberger et al., arXiv 2006.01797 / RA-L 2021](https://arxiv.org/abs/2006.01797v2)
- A UR3 handover with multiple Kinects reported that the 0.25 m/s collaborative velocity cap caused a waiting phase before handover, meaning slow approach is noticeable but acceptable. — [Scimmi et al. ICCAD 2019](https://iris.polito.it/bitstream/11583/2805652/1/ICCAD19_paper_82.pdf) (snippet)
- A study of robot-giver Cartesian velocity in handover found too-slow trajectories hinder the partner and too-fast ones reduce fluency. — [Tietz MSc 2021, Uni Hamburg](https://tams.informatik.uni-hamburg.de/publications/2021/MSc_Jonas_Tietz.pdf) (abstract snippet)
- Human handover motion has been modeled as Gaussian-shaped submovements for human-like robot timing. — [Lockwood et al. PETRA'22](https://par.nsf.gov/servlets/purl/10357669) (snippet)
- Handover review (Ortenzi et al.) splits the process into pre-handover and physical handover phases. — [arXiv 2007.12952](https://arxiv.org/pdf/2007.12952.pdf)

### Inferences
Recommended speed-vs-distance profile (engineering choice, not from a standard). Speeds are far below the PFL limits in Q4, which suits a rehab population.

| Gap (tip to palm plane) | Mode | Speed cap | Notes |
|---|---|---|---|
| > 15 cm | planner to standoff pose on palm normal | 10-15 cm/s | open-loop target from base frame, so 2 cm error is harmless here |
| 15 to 5 cm | relative PBVS 3-DOF, lambda 0.5-1.0 1/s | 5 cm/s | confidence gate; freeze if hand moves > ~1 cm between frames |
| 5 to stop gap (about 2-3 cm) | approach-axis only, lateral frozen | 1-2 cm/s | stop when measured gap <= threshold for 3 consecutive frames |
| hold | zero velocity, brakes or position hold | 0 | person touches; any force/current spike triggers retreat 5 cm |

- Approach along the palm normal: estimate it from a plane fit to depth points in the palm region (RANSAC or SVD on palm keypoint polygon). Approach from the front so the fingertips meet the palm face-on and the arm body stays away from the person's face and torso.
- Re-check hand stillness at each frame: if the palm centroid moves more than about 1 cm or the plane normal changes by more than about 10 degrees, freeze and re-plan rather than chase.
- Have the person do the final contact (human-closes-gap). This removes the need for the robot to reach millimetre-accurate contact and matches the rehab "reach" exercise intent.

### Gaps
- No handover paper found that gives explicit speed numbers for the last 10 cm of a robot-to-human approach. The table above is a design proposal.
- Did not find rehab-specific approach-speed guidance (stroke patients, startle response).

## Q4. ISO/TS 15066 and ISO 10218-2:2025 (SSM and PFL) for hands/fingers, and what a demo should implement

### Takeaway
Hand and finger PFL limits are generous compared with the planned speeds. Quasi-static limit is 140 N for all hand regions, transient limits 2x. Tabulated permissible transient speed for the hand is about 2 m/s. So a 1-5 cm/s creep is two orders of magnitude below the threshold. These limits were developed for healthy adult workers, are partly preliminary, and do not cover patients. ISO/TS 15066 content now lives in ISO 10218-2:2025. A demo should implement a minimal software SSM-like speed scaling plus hard caps, a stop-on-lost-tracking rule, and a physical E-stop.

### Cited findings
- ISO/TS 15066 Table A.2 quasi-static limits (secondary reproduction): forefinger pad dominant 300 N/cm2 / 140 N; non-dominant 270 / 140; forefinger end joint 280 / 140 (dominant), 220 / 140 (non-dominant); thenar eminence 200 / 140; palm 260 / 140 (both hands); back of hand 200 / 140 (dominant), 190 / 140 (non-dominant). Transient limits are 2x force and pressure. — [robotic-industries.com, ISO/TS 15066 force limits](https://robotic-industries.com/collaborative-robots/iso-ts-15066-force-limits/)
- Hand model parameters: effective spring constant 75 N/mm, effective mass 0.6 kg, max energy 0.49 J. Permissible hand/finger transient speed (Table A.5) 2400 / 2200 / 2000 / 2000 / 2000 / 1900 mm/s for robot effective masses of 1 / 2 / 5 / 10 / 15 / 20 kg, assuming 1 cm2 contact area. Narrower edges give lower speeds. — [robotic-industries.com](https://robotic-industries.com/collaborative-robots/iso-ts-15066-force-limits/)
- Conflict: another secondary source lists palm quasi-static 70 N and transient 140 N. A Denso COBOTTA manual excerpt gives palm 140 N quasi-static with transient multiplier 2. Treat 140 N quasi-static as the more consistent figure, but verify against the standard. — [search summary of Robolist / COBOTTA manual](http://eidtech.dyndns-at-work.com/support/cobotta_manual/007496.html) (COBOTTA page failed to load; claim from search snippet)
- Most limits in ISO/TS 15066 are preliminary, based on unverified literature data. — [DGUV FP430 report](https://www.dguv.de/projektdatenbank/0430/ab_18.12.2019_fp430_englisch.pdf) (snippet)
- The 250 mm/s figure is the ISO 10218-1 reduced-speed (manual mode) limit, not a hand contact limit. — search summary (secondary, not primary-verified)
- ISO 10218-2:2025 absorbs ISO/TS 15066 collaborative content. Part 2 grew from 72 to 223 pages. — [Automate.org](https://www.automate.org/robotics/news/updated-iso-10218-major-advancements-in-industrial-robot-safety-standards-now-available/anc); [Universal Robots blog](https://universal-robots.com/blog/safer-clearer-and-more-explicit-iso-10218-gets-a-makeover). PFL limit values carried over unchanged. — [robotic-industries.com](https://robotic-industries.com/collaborative-robots/iso-ts-15066-force-limits/). One secondary source says they now sit in informative Annex M (unverified).
- Comparative analysis of ISO 10218 2011 vs 2025 + TS 15066 integration: Hartmann et al., Results in Engineering 2026, DOI 10.1016/j.rineng.2026.110486. — [arXiv 2602.17822](https://arxiv.org/abs/2602.17822) (abstract only)
- SSM: protective separation distance S_p = S_h + S_r + S_s + C + Z_d + Z_r (operator motion, robot reaction, robot stopping, intrusion distance, human and robot position uncertainty). Default human speed 1.6 m/s if not monitored. — [Marvel & Norcross, NIST, PMC5117641](https://pmc.ncbi.nlm.nih.gov/articles/PMC5117641) (via search snippet; full equation not read)

### Inferences
- Robot stopping distance at 5 cm/s is millimetres, so S_s and S_r are small. The dominant SSM terms here are Z_d and Z_r (perception uncertainty about 1-2 cm each) and the human's own reach toward the robot. In SSM logic the robot must already be slow or stopped when the human closes the gap, so stop-and-hold before the person moves is SSM-compatible.
- Minimal demo safety set (recommended):
  1. Hard Cartesian speed cap in the servo loop (for example 5 cm/s within 15 cm of the hand, 1-2 cm/s within 5 cm).
  2. Separation-based scaling: v_max = clip(k * (d - d_stop), 0, v_cap) with d_stop about 2-3 cm and d measured tip-to-palm in camera frame.
  3. Watchdog: zero velocity if the vision loop misses more than about 3 frames (about 100-150 ms), if either detection confidence drops, or if hand motion jumps.
  4. Hold at the stop gap. Never command into the palm plane.
  5. Torque/current or external-force monitoring on the arm if the AIRBOT SDK exposes it. Retreat on spike.
  6. Operator with a physical E-stop. Seated person briefed, keep the closed gripper (no pinch points; parallel jaws closed and powered off or with low grip force).
- ISO limits are for healthy workers in industrial settings. A rehab demo with patients needs a more conservative stance (lower speeds, no clamping configurations, human closes the gap). This is not a certified safety function. Software-only monitoring on a Python loop is not a safety-rated control.

### Gaps
- Primary ISO text (TS 15066 Annex A, ISO 10218-2:2025) is paywalled and was not read. Numbers come from secondary sources and should be checked before any claim of compliance.
- AIRBOT P7 payload, effective mass, stopping times and any built-in collision detection were not researched.
- Did not fetch UR or Franka docs on recommended approach speeds.

## Q5. Depth-only gap measurement near contact (min range, occlusion)

### Takeaway
Minimum range is not the problem (camera about 1 m away, 336L Min-Z is 0.17-0.25 m depending on mode). The problems are depth precision (about 2 mm at 1 m) and occlusion: when the gripper is between camera and palm, the palm pixels behind the tip disappear. Use a fitted palm plane (from palm pixels around the tip, or remembered from before the occlusion) and measure the tip's distance to that plane, rather than differencing two raw depth pixels.

### Cited findings
- Gemini 335L/336L working range 0.17-20 m+, ideal range 0.25-6 m. Depth accuracy <= ±1% at 2 m. Spatial precision <= 0.8% at 2 m (1280x800, 90% ROI). Temporal precision <= 0.4% at 2 m. Fill rate >= 99.5%. — [Orbbec Datasheet V1.6](https://download.kamami.pl/p1203693-Gemini-330-series-Datasheet-V1.6.pdf)
- Min-Z for 335L/336L: 0.25 m at 1280x800 (disparity search range 256), 0.5 m (128), 1 m (64). At 848x480 0.34 m, 640x480 0.3 m, 424x240 0.17 m (default disparity range). — [Orbbec Datasheet V1.6, Table 4-6-1](https://download.kamami.pl/p1203693-Gemini-330-series-Datasheet-V1.6.pdf)
- Orbbec notes actual range and accuracy vary with ambient light and object surfaces. — [Orbbec Datasheet V1.6](https://download.kamami.pl/p1203693-Gemini-330-series-Datasheet-V1.6.pdf)

### Inferences
- Watch out for the disparity-range setting. At 1280x800 with disparity search range 64, Min-Z is 1 m, which would blank out the scene at about 1 m. Use the 256 setting (0.25 m) or 848x480 (0.34 m).
- Stereo depth error grows roughly with z². 0.8% at 2 m (16 mm) suggests about 4 mm at 1 m, or about 0.4% (rough inference). Temporal noise is about 2 mm at 1 m. Averaging 5-10 frames and many pixels (plane fit) brings palm-plane distance error to about 1-2 mm. That is good enough to stop at 2-3 cm with margin.
- Occlusion geometry: with a palm-normal approach and the camera off to the side (about 1 m away), the tip is seen against the palm at an angle. Palm pixels around the tip stay visible unless the camera looks straight down the approach axis. Place the camera roughly 45-90 degrees off the approach axis so the gap is visible "in profile", which makes the gap directly measurable as image distance. Avoid a line of sight along the approach axis, where the gripper hides the palm and gap becomes a depth difference with edge artifacts.
- Edge artifacts: stereo depth produces flying pixels and invalid holes at the gripper silhouette. Erode the gripper mask by a few pixels and take palm points at least about 1 cm away from the tip silhouette for the plane fit.
- Fallback when the palm is occluded: freeze the palm plane fitted at the standoff pose (person is asked to hold still), and continue the final creep against the tag-measured tip only. Combine with the stillness check from Q3.
- Hand skin is a good stereo surface. The black gripper or glossy metal may have holes. The tag gives tip position independent of gripper depth quality.

### Gaps
- No published measurement found of 336L depth quality on skin at about 1 m, or of flying-pixel width at object edges. Measure on-site (static hand, record 100 frames, check std of plane distance).
- Did not find studies directly measuring fingertip-to-palm gap from a single external depth camera.

## Ranked options for a 1-day build (synthesis)

1. Relative PBVS with an AprilTag on the gripper plus palm plane from depth, staged speed profile, and stop at about 2.5 cm (recommended). Cancels translational calibration error. Cited RGB-D precedent shows 6.6-12.7 mm closure error. Uses streaming Cartesian servo at 10-20 Hz, lambda 0.5-1.0 1/s, cap 5 cm/s then 1-2 cm/s.
2. Same as 1 but with the tip from FK + calibration and a one-shot "tag touch-up" offset correction at the standoff pose (measure the tip in camera once, compute the base-frame bias, then finish open loop). Simpler loop, but the bias only holds near the correction pose. Acceptable if the final move is < 10-15 cm.
3. Open-loop planner move to the base-frame target with a larger stop gap (5 cm) and the human closing the rest. Zero extra work, but cannot reliably hit a 2 cm gap given 2-3 cm combined error.
4. Model-based gripper tracking (mesh ICP per frame) plus IBVS/hybrid. Most accurate on paper but too much for one day.
