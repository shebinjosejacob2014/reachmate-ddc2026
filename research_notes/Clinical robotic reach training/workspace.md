# Patient-specific reach workspace estimation and safe target placement (robot arm + one RGB-D camera)

Scope: seated patient about 1 m from the base of a 7-DOF arm (AIRBOT P7, reach about 0.6-0.7 m per the brief). One fixed RGB-D camera running YOLO11n-pose (shoulders, elbows, wrists, hips, nose; 3D from depth with about 1-2 cm error). The robot's closed gripper is the target.

Research note: PMC/PubMed and HAL pages refused automated fetches during this session. Several primary papers could therefore only be confirmed through search snippets, and those are flagged. The Kurillo-group papers and the anthropometric table were read in full text from PDFs.

---

## 1. Estimating arm length and reachable workspace from pose keypoints; seated reach anthropometrics

### Takeaway
The validated clinical method is the Kurillo/Han "reachable workspace" protocol. It puts the coordinate origin at the shoulder joint, normalizes reach by arm length, projects maximal-reach hand positions onto a sphere, outlines them with an alpha shape, and reports a relative surface area (RSA, 0-1) per quadrant. Healthy total RSA is about 0.59 (stereo camera with markers) and about 0.77-0.83 (Kinect v2). Test-retest ICC is 0.76-0.97. For a per-patient envelope, measure arm length from keypoints (shoulder-elbow plus elbow-wrist, plus a hand-length offset) and check it against US anthropometric percentiles: upper-limb length is about 72-79 cm at the 50th percentile.

### Cited Findings
**Kurillo et al. 2012, PLoS ONE 7(9):e45341. Stereo camera; the method later ported to Kinect**
- Arm length was measured anthropometrically as the distance from the acromion process to the tip of the middle finger. — [Kurillo et al. 2012 (eScholarship)](https://escholarship.org/uc/item/8bm5b387)
- Setup: "Subjects were seated in a chair, located about 2 m from the camera, with their arms at their sides" (neutral start). The chairs had no armrests, wheelchair users had their armrests removed, and "a strap was applied below the axilla to minimize the movement of the trunk." — [Kurillo et al. 2012](https://escholarship.org/uc/item/8bm5b387)
- Protocol: lift the arm from rest to above the head with the elbow extended, in vertical planes at about 0, 45, 90 and 135 degrees. Then do horizontal sweeps at umbilicus and shoulder level. The whole sequence took under 1 minute and was repeated 3 times per arm. Subjects were told to "reach as far as they can while keeping the elbow straight". Shoulder extension was limited by the chair back. — [Kurillo et al. 2012](https://escholarship.org/uc/item/8bm5b387)
- Algorithm: hand points are expressed in a shoulder-centred frame and projected onto a sphere, with outliers removed. The resulting 2D (vertical angle, horizontal angle) set is outlined with an alpha shape whose circumscribed-circle radius is π/4. Sphere surface quads whose centres fall inside the alpha shape are kept. Quadrants are split by the sagittal plane through the shoulder (ipsi/contralateral) and the horizontal plane at shoulder height (upper/lower). Area is normalized by the area of a unit hemisphere, so RSA ranges from 0 to 1, where 1.0 is the whole frontal hemisphere. — [Kurillo et al. 2012](https://escholarship.org/uc/item/8bm5b387)
- Accuracy: the average hand trajectory error against motion capture, in the shoulder frame, was about 4 cm, or about 5% of arm length (33 ± 12 mm over 4 subjects × 3 trials). Errors were largest near occlusion. The system ran at about 15 fps. — [Kurillo et al. 2012](https://escholarship.org/uc/item/8bm5b387)
- Healthy RSA was 0.618 ± 0.09 (right) and 0.552 ± 0.092 (left). Neuromuscular disease patients ranged from 0.03-0.09 (most severe) to 0.62/0.50 (mild). Patients with severe weakness moved "largely limited to the ipsilateral lower quadrant". — [Kurillo et al. 2012](https://escholarship.org/uc/item/8bm5b387)
- Follow-up validation (PLoS Currents MD; stereo camera): arm length was measured manually as acromion→olecranon plus olecranon→middle fingertip, which the authors say avoids errors from elbow contractures. Normalization was by a hemisphere of radius r = arm length, area 2πr². Healthy control RSA (n = 40 arm-sides): total 0.586 ± 0.085; Q1 0.070 ± 0.031, Q2 0.035 ± 0.016, Q3 0.248 ± 0.054, Q4 0.234 ± 0.031. ICC for total was 0.97, Bland-Altman mean difference 0.014. Trials were redone if the evaluator saw trunk rotation or leaning. The method was recommended for Brooke grade ≤3. — [Han/Kurillo et al., PLoS Currents MD](https://currents.plos.org/md/article/validity-reliability-and-sensitivity-of-a-3d-vision-sensor-based-upper-extremity-reachable-workspace-evaluation-in-neuromuscular-diseases/)
- An earlier Kinect vs. motion-capture comparison found envelopes with "high agreement" and correlation between trials of 0.86-0.93 (search snippet only, Technology and Health Care 2013). — [search result listing, PMC3871415](https://pmc.ncbi.nlm.nih.gov/articles/PMC3871415)

**Chan et al. 2022, Medicine 101(30), Kinect v2, elderly (n = 61 aged ≥65 vs 39 younger)**
- Kinect v2 was placed 230 cm in front of the participant. The chair was a standard upright chair without armrests, seat height 46 cm. The protocol (≈1.5 min, same movements as above) was demonstrated by video, and participants were cautioned against compensatory movements. — [Chan et al. 2022](https://escholarship.org/uc/item/9ft1m935)
- Quadrant numbering relative to each arm: 1 = medial upper, 2 = medial lower, 3 = lateral upper, 4 = lateral lower. Each quadrant has a maximum of 0.25. — [Chan et al. 2022](https://escholarship.org/uc/item/9ft1m935)
- Total RSA was 0.774 ± 0.09 (elderly) vs 0.830 ± 0.07 (younger). Test-retest ICC for total was 0.762 (dominant) and 0.776 (non-dominant). Q2 and Q4 were only moderately reliable (ICC 0.48-0.58). — [Chan et al. 2022](https://escholarship.org/uc/item/9ft1m935)
- The ALS Kinect study reports RSA of 0.579 ± 0.226 (ALS) vs 0.786 ± 0.069 (controls) (search snippet). — [search result, PMC4770889](https://pmc.ncbi.nlm.nih.gov/articles/PMC4770889)
- In a hemiplegic stroke Kinect study, quadrants 1, 3, 4 and total RSA on the paretic side were significantly reduced compared with the non-paretic side (search snippet). — [Springer 10.1007/978-3-319-16199-0_40](https://www.doi.org/10.1007/978-3-319-16199-0_40)

**Reach envelope geometry and anthropometrics**
- A simple model of maximal reach is an arc whose radius equals arm length, centred on the shoulder. Experimental reach envelopes deviate from this model. — [arXiv 1512.08557](https://arxiv.org/pdf/1512.08557)
- AMRL (USAF) seated grasping-reach envelopes give the 5th/50th/95th percentile boundaries, referenced to the Seat Reference Point, in 5-inch horizontal slices. — [DTIC AD0608269](https://apps.dtic.mil/sti/pdfs/AD0608269.pdf)
- FAA definition: functional reach is the horizontal distance from a wall to the tip of the index finger, with the shoulders against the wall and the arm extended. — [FAA HFDS App. B](https://hf.tc.faa.gov/hfds/download-hfds/hfds_pdfs/App_B_Tech_Ops_Anthropometrics.pdf)
- US adult anthropometry, from ANSUR II 2012 (Gordon et al. 2014) via the NCSU Ergonomics Center (11/2024). Converted from inches (×2.54); 5th / 50th / 95th percentile in cm. — [NCSU Ergonomics Center summary tables](https://ergocenter.ncsu.edu/wp-content/uploads/sites/358/2026/02/01-Anthropometry-Summary-Tables.pdf)

| Dimension | Men 5/50/95 | Women 5/50/95 |
|---|---|---|
| Upper limb length (shoulder to fingertip) | 72.4 / 78.6 / 85.3 | 66.3 / 72.0 / 78.5 |
| Shoulder-grip length | 65.4 / 71.1 / 77.3 | 59.7 / 65.0 / 71.3 |
| Forward grip reach | 68.7 / 75.6 / 83.1 | 62.3 / 69.1 / 76.5 |
| Shoulder-elbow length | 33.4 / 36.3 / 39.4 | 30.7 / 33.4 / 36.3 |
| Elbow-fingertip length | 44.4 / 48.0 / 52.0 | 40.4 / 43.8 / 48.0 |
| Hand length | 17.7 / 19.3 / 21.0 | 16.5 / 18.0 / 19.9 |
| Sitting shoulder height (above seat) | 55.2 / 60.3 / 65.3 | 51.5 / 56.4 / 60.9 |
| Sitting eye height (above seat) | 75.0 / 80.4 / 86.0 | 69.8 / 74.8 / 79.9 |
| Biacromial breadth | 38.4 / 41.5 / 44.7 | 33.5 / 36.5 / 39.6 |
| Vertical grip reach, sitting | 119.2 / 130.2 / 141.6 | 109.3 / 119.5 / 129.9 |

### Inferences
- **Arm length from keypoints.** Use `L_arm = median_t(|S−E|) + median_t(|E−W|) + h_hand`, where S, E and W are the 3D shoulder, elbow and wrist. Take medians over many frames in which the elbow is visibly extended and confidence is high. Using the sum of segments rather than |S−W| means elbow flexion or contracture does not shrink the estimate, which is the same reasoning as the PLoS Currents protocol. Wrist keypoints sit at the wrist crease, so add a hand offset for a fingertip touch (about 18-19 cm, ≈ hand length from the table) or about half of that for a palm/grip contact. Sanity-check the result against the table: flag L_arm < 60 cm or > 90 cm as likely keypoint/depth error.
- **Error budget.** With 1-2 cm error per keypoint, the sum of two segments carries roughly 2-4 cm error before temporal medians, and less after them. That is similar to the ≈4 cm (5% of arm length) error Kurillo accepted. The resulting uncertainty is roughly ±5% of arm length, so a target set at "90%" may really sit at 85-95%.
- **Shoulder keypoint bias.** COCO/YOLO "shoulder" lies near the acromion surface, not the glenohumeral joint centre, so measured reach radii are approximate. Depth on the shoulder can also jump to the chair back or background at silhouette edges. Use the median depth of a small patch, and reject frames where the shoulder depth jumps by more than about 5 cm.
- **Workspace capture.** Run a short calibration that mirrors the Kurillo protocol, scaled down: arm raises in the 0/45/90/135° planes plus horizontal sweeps at umbilicus and shoulder height, elbow straight, 3 repetitions. Convert wrist (plus offset) positions to shoulder-centred spherical coordinates (azimuth, elevation, r/L_arm). Store, per angular bin, the maximum normalized radius r_max(az, el). That bin map is the patient-specific envelope. RSA/quadrant values computed from it can be compared with the norms above.
- **Clean trunk-free data needs a fixed trunk.** Kurillo used an axillary strap. Without a strap, track shoulder displacement relative to the hips during calibration and drop samples where the shoulder moved more than a few cm. No source above gives a specific cm cut-off; see section 2.

### Gaps
- No paper found that validates YOLO/COCO-17 keypoints (as opposed to Kinect SDK joints) for the reachable workspace metric. Accuracy is extrapolated.
- The ISO 7250-1 text itself (definitions of measured dimensions) was not retrieved. Its numbers were not used; ANSUR II was used instead. ANSUR II is a military population, younger and fitter than typical stroke or elderly patients.
- Stroke-specific Kinect RSA values for the paretic arm were not retrieved (only the snippet above).

---

## 2. Target layouts used clinically (distance as % arm length, directions, heights, challenge beyond reach)

### Takeaway
Clinical reaching studies place targets at fractions of the patient's own arm length. Common values are 50-60% (near), about 90% (far, within reach) and >100% (beyond reach, which deliberately requires trunk recruitment). Heights are usually anchored to body landmarks (shoulder, xiphoid, knee). Healthy people barely use the trunk for targets within arm length, while people with hemiparesis do. Targets at 100% and beyond therefore train or provoke trunk compensation, and the trunk should be monitored or constrained at those distances.

### Cited Findings
- Mandon et al. (chronic spastic stroke) used targets at 60% and 90% of arm length, at preferred and maximal speed, with and without a trunk strap (search summary; HAL full text blocked). — [Mandon et al., HAL](https://hal.sorbonne-universite.fr/hal-01289428v1/document)
- In a bimanual reaching study, virtual targets were placed at 90% of arm length at shoulder, xiphoid and knee height, and at 50% of arm length at xiphoid height. Stroke survivors showed more trunk displacement than controls (search snippet). — [PMC4554010 (search listing)](https://pmc.ncbi.nlm.nih.gov/articles/PMC4554010)
- In a trunk-restraint training trial, targets were placed "within arm's length", with arm length measured on the non-affected arm from the medial border of the axilla to the distal wrist crease (search snippet). — [PMC search listing](https://pmc.ncbi.nlm.nih.gov/articles/PMC2866301)
- Beyond-reach paradigm: targets at 160% of functional arm length. When reaching beyond arm's length, trunk use in hemiparesis is inversely related to the ability to extend the elbow (search snippet). — [PMC search listing](https://pmc.ncbi.nlm.nih.gov/articles/PMC1752211)
- Levin et al. 2002 (Exp Brain Res 143:171-180) compared targets within and beyond arm length. Healthy participants barely moved the trunk for targets within arm length, and trunk displacement grew with distance beyond it. In hemiparesis the trunk contributed much more, and earlier in the reach (search summary). — [Springer](https://link.springer.com/doi/10.1007/s00221-001-0976-6)
- In healthy beyond-reach movements the trunk adds to hand transport only after peak hand velocity. In stroke it contributes from movement onset (search summary). — [PMC1752211](https://pmc.ncbi.nlm.nih.gov/articles/PMC1752211)
- Some hemiparetic patients use the trunk even for targets well within reach. — [UBC CARIS](https://caris.mech.ubc.ca/files/2017/03/Use-of-Trunk-Compensation-Bim-JMB_AM2-1.pdf)
- A systematic review of reach-to-target kinematics after stroke catalogues targets at 60% and 90% of arm length. — [ResearchGate, systematic review](https://www.researchgate.net/publication/325970237_Kinematic_Components_of_the_Reach-to-Target_Movement_After_Stroke_for_Focused_Rehabilitation_Interventions_Systematic_Review_and_Meta-Analysis)
- Closest analogue to this project: a 2025 patient-centred system pairs a collaborative robot arm (force sensor plus gripper) with functional objects. It "constantly assesses the user's extent of reach" and presents objects at positions "within and slightly beyond the user's reach" (abstract via search; full text not fetched). — [PubMed 40644179](https://pubmed.ncbi.nlm.nih.gov/40644179/)
- In a planar-robot protocol, if the patient has not started moving within a set interval after the target appears (e.g., 2 s), the robot assists toward the target. — [ClinicalTrials NCT02747433](https://clinicaltrials.gov/study/NCT02747433)
- Healthy Kurillo norms: the lateral quadrants (Q3 upper-lateral ≈0.25 and Q4 lower-lateral ≈0.23) are nearly full, while the medial/contralateral quadrants are smaller (Q1 ≈0.07, Q2 ≈0.035 on the stereo system). Cross-body targets are therefore intrinsically harder even for healthy people. — [PLoS Currents MD](https://currents.plos.org/md/article/validity-reliability-and-sensitivity-of-a-3d-vision-sensor-based-upper-extremity-reachable-workspace-evaluation-in-neuromuscular-diseases/)

### Inferences (proposed layout, derived from the above)
- **Frame.** Origin at the affected shoulder S. x points forward (the normal to the shoulder line, in the horizontal plane), y points toward the ipsilateral side, z points up. Target `T = S + d·L_arm·[cos(el)cos(az), sin(az)cos(el), sin(el)]`.
- **Directions.** Use a centre-out fan in the frontal hemisphere, e.g. az ∈ {−30° (contralateral), 0°, +30°, +60° (ipsilateral)}. Weight toward ipsilateral and forward, since those quadrants are largest in norms and in impaired patients. Add contralateral targets only once the forward ones are achieved.
- **Distances.** Start at d = 0.5-0.6 (easy) and progress to d = 0.8-0.9 (the "far but within reach" standard). Use d ≈ 1.0 only for deliberate challenge, with trunk monitoring. Keep d ≤ r_max(az, el) measured for that bin, plus a small progression step (e.g., +5% of L_arm, about one measurement error). This mirrors "slightly beyond the user's reach". Avoid beyond-arm-length (>1.0) targets unless trunk recruitment is the explicit goal.
- **Heights.** Anchor to landmarks: el ≈ 0° (shoulder height), a target at xiphoid/chest height (roughly 15-25 cm below the shoulder, inferred from the table: sitting shoulder height minus sitting elbow height ≈ 45-50 cm, so xiphoid lies in between), and table height. Heights above the shoulder are harder for weak patients (upper quadrants drop first).
- **Compensation flag.** Healthy people use almost no trunk within arm length, so flag a reach as compensated if the shoulder keypoint (or shoulder midpoint) moves forward more than about 5 cm (≈ keypoint noise ×2-3) during a target at d ≤ 0.9. Treat this as a tunable threshold, not a published one.

### Gaps
- No exact cm thresholds for "trunk compensation" were retrievable (the Levin 2002 full text was not accessible).
- InMotion/Armeo manuals and their target geometry (e.g., the InMotion planar 8-target, 14 cm layout) could not be confirmed from primary documents in this session.

---

## 3. Safety geometry: clearance from face/head and torso, robot placement, seating

### Takeaway
Under ISO/TS 15066 the head region is the most protected body region. Contact with the head is effectively not permitted in collaborative applications, and the published biomechanical limits are provisional. Because there are no standard "cm clearances" for rehab target presentation, use a sensed keep-out volume around the nose/head and torso, sized from anthropometrics plus sensing error plus the robot's stopping distance. Seating in the reference protocols is a chair without armrests, about 46 cm seat height, with the trunk strapped or monitored.

### Cited Findings
- ISO/TS 15066's body model lists "skull and forehead" (middle of forehead, temple) as body regions. A Fraunhofer IFF presentation states that, as the standard stood, impacts to the head/neck region "are currently not allowed". — [Scribd: ISO TS 15066 status slides](https://www.scribd.com/document/480453527/05-ISO-TS15066-Status)
- ISO/TS 15066 limits were estimated from literature data and are described as preliminary. The standard distinguishes transient contact (the person can move away) from quasi-static contact (clamping). — [Frontiers in Robotics and AI 2024](https://doi.org/10.3389/frobt.2024.1374999); [DGUV FP430 report](https://www.dguv.de/projektdatenbank/0430/ab_18.12.2019_fp430_englisch.pdf)
- Measured forehead pressure pain thresholds are about 100-120 N/cm² (quasi-static values, 90 adults). — [Frontiers 2024](https://www.frontiersin.org/articles/10.3389/frobt.2024.1374999/pdf)
- Robot-assisted feeding (the closest analogue for a robot near the face): a spoon pre-feeding pose was set 30 cm in front of the mouth. The robot advanced only when the user opened their mouth, and retreated if the head turned or the mouth closed. Face detection was flagged as unreliable when the face was <40 cm from the camera. — [Idiap/IRI IROS 2018 workshop paper](https://www.idiap.ch/workshop/iros2018/files/05f-mvila_iros_ws2018_final.pdf/@@download/file/05f-mvila_IROS_WS2018_final.pdf)
- Another feeding system combined passive safety (robot compliance) with active safety (a limit on maximum force) and used RGB-D with OpenFace/OpenPose for head orientation. — [IRI UPC "Towards safety in physically assistive robots: eating assistance"](https://www.iri.upc.edu/files/scidoc/2100-Towards-safety-in-Physically-Assistive-Robots:-eating-assistance.pdf)
- Reference seating: a chair without armrests, wheelchair armrests removed, and an axillary strap to limit trunk motion ([Kurillo 2012](https://escholarship.org/uc/item/8bm5b387)). A standard upright chair without armrests, seat height 46 cm ([Chan 2022](https://escholarship.org/uc/item/9ft1m935)).
- Head size: head length (front-back) 19-21 cm in men and 18-20 cm in women; head breadth 14.6-16.3 cm in men and 14.0-15.6 cm in women (5th-95th percentile). Sitting eye height above the seat is 70-86 cm. — [NCSU/ANSUR II](https://ergocenter.ncsu.edu/wp-content/uploads/sites/358/2026/02/01-Anthropometry-Summary-Tables.pdf)

### Inferences
- **Head keep-out.** Use a sphere centred about 8-10 cm behind the nose keypoint (approximately the head centre, from head length ≈ 19 cm). Set its radius as R_head ≈ 12 cm (half head length plus margin) + 2-4 cm (keypoint/depth error) + robot stopping distance + a comfort margin. Applying the feeding precedent (30 cm pre-pose in front of the mouth) as a minimum comfort distance gives a nose-to-gripper keep-out of about 30 cm. Also forbid all targets above shoulder height on the contralateral side of the face midline when they are within 35 cm of the nose.
- **Torso keep-out.** Model the torso as a box or capsule from the hip midpoint to the shoulder midpoint. Width = measured shoulder width + 10 cm; front face at the shoulder line + chest depth (≈ 20-30 cm from chest-depth data, 8-12 in in the table) + margin. Practically, impose a minimum gripper distance of about 15-20 cm from the torso front plane. Combined with d ≥ 0.5·L_arm, this means near targets should not be closer than about 35 cm from the shoulder.
- **No target in the approach corridor to the face.** The final segment of the robot's approach path should come from the robot side (front/below), never descend toward the head. Approach the target pose with low speed and force limits (transient contact by the hand is acceptable; head contact is not).
- **Placement.** Frontal placement (robot base across the table, ~1 m from the patient) lets one camera see both and keeps the robot's own body far from the patient. A side/ipsilateral offset of the base increases coverage of the ipsilateral hemifield, which is the most trained (see section 4).
- **Seating.** Use a fixed (non-wheeled), armless chair about 46 cm high, with the table at about elbow height. Use an optional trunk strap only under clinician supervision. Mark the chair position on the floor so that the shoulder-to-robot-base geometry is repeatable between sessions.

### Gaps
- The numerical ISO/TS 15066 Annex A limits for the skull/forehead were not retrieved, and standards text is paywalled.
- No rehab-robot manual (InMotion, Armeo Power/Spring, Kinova Jaco) giving explicit face/torso clearances in cm was found. The numbers above are engineering inferences, not published standards.

---

## 4. Handling the robot's own reach limits; mapping patient-space targets to the robot workspace

### Takeaway
Treat target selection as an intersection of three sets: the patient's envelope (r ≤ r_max(az, el)·L_arm around the shoulder), the robot's reachable and IK-feasible set (inside about 0.6-0.7 m of the base, within joint limits and away from singularities), and the free space outside the head/torso keep-out zones. When a desired target falls outside this intersection, project it to the nearest feasible point along the same patient direction (reduce distance first, then height, then azimuth) and log it. Do not silently skip it.

### Cited Findings
- The closest published system presents targets "within and slightly beyond the user's reach" using a cobot arm with a gripper and continuous assessment of reach (abstract only). — [PubMed 40644179](https://pubmed.ncbi.nlm.nih.gov/40644179/)
- Maximal reach is modelled as a sphere of radius = arm length around the shoulder, with real envelopes smaller than this ideal. — [arXiv 1512.08557](https://arxiv.org/pdf/1512.08557); [Kurillo 2012](https://escholarship.org/uc/item/8bm5b387)

### Inferences (geometry worked through for this setup)
- With the shoulder at about 1.0 m from the robot base, a patient target at d·L_arm (L_arm ≈ 0.66-0.85 m from the table above) along the forward axis sits at 1.0 − d·L_arm from the base. For d = 0.5, L = 0.75 this is 0.62 m from the base (near the robot limit). For d = 0.9 it is 0.33 m (easy for the robot). **Near-patient targets are the hard ones for the robot, and far targets are the easy ones.** Moving the base closer to about 0.8-0.9 m from the shoulder helps near targets, but brings the robot body closer to the patient.
- Lateral targets: a target at az = +60°, d = 0.9, L = 0.75 is about 0.58 m lateral and 0.34 m forward of the shoulder. That puts it about 0.88 m from a base centred on the patient midline 1 m away, which is out of reach. Offsetting the base toward the trained (affected) side by about 0.2-0.3 m improves ipsilateral coverage. This is consistent with the norms showing the ipsilateral quadrants matter most.
- Feasibility check per candidate: (a) ‖T − base‖ ≤ 0.9 × max reach (keep a margin from the fully stretched singular configuration); (b) IK solution exists with every joint ≥ about 10° from its limits; (c) the swept path at the planned gripper orientation clears the keep-out volumes; (d) the target is visible to the camera (not occluded by the robot's own links).
- Unreachable fallback order: shrink d toward the robot until feasible, keeping az and el (which preserves the movement direction); else adjust el within ±10°; else replace with the nearest feasible target in the same quadrant; else drop it and record "robot-limited" separately from "patient-limited" so that progression metrics are not biased.
- Calibrate camera to robot base with a hand-eye/extrinsic calibration (e.g., touch the gripper to 4+ points seen by the camera), and re-verify each session. With 1-2 cm keypoint error plus calibration error, add about 3 cm margin to every keep-out.

### Gaps
- AIRBOT P7 datasheet values (exact reach, joint limits, payload, stopping distance/time, collision-detection behaviour) were not retrieved in this session. Confirm them from the vendor documentation before fixing the margins.
- No published optimisation of robot-base placement for rehab target coverage was found. The placement numbers above are geometric estimates.

---

## 5. Detecting hand-at-rest vs reaching; detecting leaving the chair

### Takeaway
Standard kinematic segmentation uses wrist tangential speed. Movement onset is when speed exceeds 5% of the trial's peak (offline) or a fixed absolute threshold such as 50 mm/s (online). End is when speed falls back below a threshold and the hand is within a radius of the target. For a live state machine with noisy keypoints, use the absolute threshold with smoothing and hysteresis/dwell times. Detect chair exit from the vertical rise of the hip and shoulder keypoints relative to their seated baseline.

### Cited Findings
- Onset is defined as 3D wrist velocity exceeding 5% of peak (stroke reach-to-grasp study). — [PMC9716480 (search snippet)](https://pmc.ncbi.nlm.nih.gov/articles/PMC9716480)
- An alternative fixed onset criterion is "time at which wrist speed exceeded 50 mm/s". — [PMC4039311 Table 2](https://pmc.ncbi.nlm.nih.gov/articles/PMC4039311/table/T2)
- In stroke wrist movements, percentage-of-max methods (5%/10%) can be inaccurate relative to visual onset, and a sigma (noise-based) method was suggested as a better standard. — [Emory ETD](https://etd.library.emory.edu/concern/etds/qz20st71r?locale=en)
- Peak hand velocity in stroke has poor individual test-retest reliability: it needs a change of more than 50% to indicate a real change. — [search summary, PMC search listing](https://pmc.ncbi.nlm.nih.gov/articles/PMC6013217)
- Kurillo's stereo tracking ran at about 15 fps, which is adequate for workspace envelopes. — [Kurillo 2012](https://escholarship.org/uc/item/8bm5b387)

### Inferences (proposed thresholds, to be tuned)
- **Noise floor.** With 1-2 cm position noise at 15-30 fps, raw frame-to-frame speed noise can reach tens of cm/s. Filter first (e.g., One-Euro or Savitzky-Golay over about 150-250 ms), then estimate the noise sigma during a known rest period and use onset = speed > max(5 cm/s, 3σ) for ≥ 3 consecutive frames. This combines the absolute-threshold and sigma methods.
- **States.** REST: wrist within about 8-10 cm of its rest anchor (lap/table, captured at start) and speed < threshold for ≥ 0.5 s. REACHING: onset met and the distance to the target decreasing. AT_TARGET: wrist plus hand offset within R_touch (about 5-8 cm, given ±2-4 cm sensing and gripper size) of the gripper, or the robot's force/torque or joint-current sensing detects contact (prefer this as ground truth). RETURNING: distance to the rest anchor decreasing. TIMEOUT: no onset within about 5-10 s (the robot-assist protocol used 2 s for assistance; a coach can be more lenient).
- **Leaving the chair.** Record the seated baseline of the hip midpoint and shoulder midpoint height. Flag "standing/leaving" if hip-midpoint z rises more than about 10 cm, or shoulder-midpoint z rises more than about 15 cm, for more than 0.3 s. Also flag if the hip keypoints leave a chair-region box or confidence drops below threshold (the patient has left the frame). On this flag, the robot stops and retracts to home at reduced speed.
- **Trunk compensation (secondary).** Track the forward displacement of the shoulder midpoint relative to the hips during REACHING. Section 2 suggests flagging more than about 5 cm for targets at d ≤ 0.9.

### Gaps
- No published state-machine thresholds specific to COCO-keypoint (YOLO-pose) streams for rehab were found. The numbers above are engineering defaults to validate on recorded sessions.
- No literature-validated chair-exit detection threshold was retrieved. Sit-to-stand detection work exists but was not covered in this session's searches.
