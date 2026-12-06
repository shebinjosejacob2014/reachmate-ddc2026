# Validated outcome measures and kinematic metrics for upper-limb reaching (robot + single RGB-D camera, 2026)

System context: a robot presents a target, a seated patient reaches and touches it. One Orbbec Gemini 336L RGB-D camera (30 fps) runs YOLO11n-pose (COCO 17 keypoints). The robot reports the touch time.

Source access note: PMC (reCAPTCHA) and Springer (login redirect) blocked several full-text fetches during this session. Figures below come from pages that were actually retrieved: SRAlab Rehabilitation Measures pages, the Faity 2022 Sensors full text, the Schwarz 2022 JNER full text, the Saes 2022 NNR full-text PDF, plus search-result abstracts. Anything not verified this session is marked as such or listed under Gaps.

## Q1. Clinical scales: what they measure, MCID, and what a device can partly estimate

### Takeaway
FMA-UE (impairment) and ARAT, WMFT and BBT (activity) are the standard clinical anchors. Published MCIDs vary a lot with phase and severity: FMA-UE is about 4-7 points chronic and 9-10 subacute; ARAT is 5.7 chronic and 12-17 acute. A reach-to-touch robot cannot reproduce any of these scales. It can only estimate proxies for the shoulder and elbow reaching parts (for example FMA-UE shoulder/elbow items, RPSS-like elements, WMFT reach items) and should report its own kinematics alongside clinician-administered scales.

### Cited Findings
**Fugl-Meyer Assessment, Upper Extremity (FMA-UE)**
- FMA-UE MCID in chronic stroke with minimal-to-moderate paresis (baseline FMA-UE 28-50): 4.25 points (grasping anchor), 5.25 (releasing), 7.25 (arm movement). Source: Page, Fulk & Boyne 2012 — [SRAlab FMA page](https://www.sralab.org/rehabilitation-measures/fugl-meyer-assessment-motor-recovery-after-stroke); [search summary of Page 2012](https://journals.sagepub.com/doi/10.1177/1545968313491000)
- MCID estimates are lower for chronic severe hemiparesis (3.5 points). Subacute MCIDs are typically cited as 9-10 points, and one convalescent moderate-to-severe sample (about 49 days post-onset) gave 12.4 — [search summary; PMC6879402](https://pmc.ncbi.nlm.nih.gov/articles/PMC6879402); [PMC12411421](https://pmc.ncbi.nlm.nih.gov/articles/PMC12411421/)
- A Japanese systematic review found FMA MCIDs ranging from 4.0 to 12.4 across studies and advised taking population and intervention into account — [J-STAGE JOTR 2023](https://www.jstage.jst.go.jp/article/jotr/42/5/42_572/_article/-char/en)
- FMA-UE MDC was reported as 5.2 points in a small chronic sample (n=14), smaller than the MCID — [search summary, Fugl-Meyer sources](https://en.wikipedia.org/wiki/Fugl-Meyer_Assessment_of_sensorimotor_function) (secondary source, verify)
- FMA-UE was originally intended to quantify out-of-synergy movement. Saes et al. note it may be "contaminated" by strength and other impairment components — [Saes et al. 2022, NNR](https://ris.utwente.nl/ws/files/276202481/15459683211062890.pdf)

**Action Research Arm Test (ARAT)**
- Structure: 19 items in 4 subtests (grasp, grip, pinch, gross movement), each scored 0-3, total 0-57. Takes 5-15 min — [SRAlab ARAT](https://www.sralab.org/rehabilitation-measures/action-research-arm-test)
- MCID: 5.7 points in chronic stroke (van der Lee 2001). In acute stroke, 12 points with the dominant side affected and 17 with the non-dominant side (Lang 2008). Daghsen 2022 found 17 overall (14 dominant, 19 non-dominant) — [SRAlab ARAT](https://www.sralab.org/rehabilitation-measures/action-research-arm-test)
- MDC90 3.0 and MDC95 3.5 (Simpson 2013); MDC 7 at about 3 weeks post-stroke (Daghsen 2022). SEM 1.3-2.35. Test-retest ICC 0.965 (Platz 2005, mixed neuro sample) — [SRAlab ARAT](https://www.sralab.org/rehabilitation-measures/action-research-arm-test)

**Box and Block Test (BBT)**
- Score is the number of blocks moved over the partition in 60 s — [SRAlab BBT](https://www.sralab.org/rehabilitation-measures/box-and-block-test)
- Stroke MDC 5.5 blocks/min (18%). Test-retest r=0.98 for the more-affected hand and 0.93 for the less-affected hand (Chen 2009). SRAlab lists no stroke MCID — [SRAlab BBT](https://www.sralab.org/rehabilitation-measures/box-and-block-test)
- Healthy norms (Mathiowetz 1985), blocks/min: males 40-44 R 83.0 / L 80.0; females 40-44 R 81.1 / L 79.7; age 75+ R about 63-65 — [SRAlab BBT](https://www.sralab.org/rehabilitation-measures/box-and-block-test)

**Wolf Motor Function Test (WMFT)**
- Timed functional tasks (up to 120 s each) plus a Functional Ability Scale (FAS, 0-5). The 17-item version includes "forearm to table/box", "extend elbow", "hand to table/box (front)", "reach and retrieve" and more — [SRAlab WMFT](https://www.sralab.org/rehabilitation-measures/wolf-motor-function-test)
- Acute MCID (Lang 2008, n=52): FAS 1.0 (dominant) / 1.2 (non-dominant); time -19 s. Chronic MDC (Fritz 2009): 0.7 s for time, 0.1 for FAS. Test-retest r=0.95 FAS, 0.90 time, ICC 0.97 total (Morris 2001; Whitall 2006) — [SRAlab WMFT](https://www.sralab.org/rehabilitation-measures/wolf-motor-function-test)
- Another trial summary table lists chronic WMFT MCIDs of 1.5-2 s (time) and 0.2-0.4 (FAS) — [PMC3524381 Lang table](https://pmc.ncbi.nlm.nih.gov/articles/PMC3524381/table/T2); [PMC9298653](https://pmc.ncbi.nlm.nih.gov/articles/PMC9298653/table/T3) (table garbled in snippet, verify)

**Reaching Performance Scale for Stroke (RPSS)**
- An observational scale with 6 elements, each rated 0-3. It covers trunk displacement, movement smoothness, shoulder and elbow movement, prehension and overall performance, and is meant to distinguish true recovery from compensation during close and far reaching — [Responsiveness of RPSS, unibo](https://cris.unibo.it/bitstream/11585/937754/4/Responsiveness%20of%20the%20Reaching%20Performance%20Scale%20for%20Stroke.pdf)
- 2023 study (n=567, acute to chronic): high internal responsiveness and moderate external responsiveness against UE impairment scores. It "can distinguish between motor restitution and compensation" — [same](https://cris.unibo.it/bitstream/11585/937754/4/Responsiveness%20of%20the%20Reaching%20Performance%20Scale%20for%20Stroke.pdf)

### Inferences
- Of these scales, RPSS maps most directly onto the device's task: a seated reach to a target, with trunk and elbow and shoulder elements and smoothness. The camera can estimate the trunk-displacement and elbow-extension elements. Prehension cannot be scored because COCO-17 has no hand keypoints.
- The device can partly cover the WMFT reach items ("hand to table/box (front)", "reach and retrieve", "extend elbow") and the FMA-UE flexor/extensor-synergy and shoulder-flexion items. It cannot replace the scales, and the claims made should say "kinematic correlate", not "estimated FMA".
- For per-session reports, the MCIDs are best shown as context next to clinician-entered scale scores, not computed by the device.

### Gaps
- No verified stroke MCID for BBT was retrieved. Search snippets suggested Lang 2008 acute values (about 12/17), but the table was garbled, so treat them as unverified.
- The RPSS scoring cutoffs for "trunk displacement" were not retrieved (the RPSS manual uses observer judgement of small, moderate or excessive trunk movement).
- No validated algorithm was found that predicts FMA-UE scores from single-camera reaching kinematics with clinically acceptable error.

## Q2. Kinematic metric consensus (SRRR 2019, Schwarz 2019, follow-ups)

### Takeaway
The SRRR consensus (Kwakkel et al. 2019, NNR 33:951-958) recommends kinematics alongside clinical scales. Its assays are 2D planar reaching, finger individuation, grip and precision grip, plus a 3D drinking task, measured with high-resolution systems at ≥60 Hz and ≥15 repetitions. The Schwarz 2019 review (151 metrics, 225 studies) proposed a core set: movement time, peak velocity, number of velocity peaks, path length ratio, trunk displacement and shoulder flexion/extension, with SPARC later recommended for smoothness. All except a reliable number of velocity peaks and peak velocity are feasible at 30 fps after filtering.

### Cited Findings
- SRRR (Kwakkel et al. 2019, "Standardized measurement of quality of upper limb movement after stroke: consensus-based core recommendations from the Second SRRR", NNR 33(11):951-958; also Int J Stroke). It recommended adding kinematics and kinetics. Performance assays: 2D planar reaching, finger individuation, grip strength and precision grip at body-function level, plus a 3D drinking task at activity level — [VU research portal](https://research.vu.nl/en/publications/standardized-measurement-of-quality-of-upper-limb-movement-after-/); [IJS DOI](https://journals.sagepub.com/doi/10.1177/1747493019873519)
- SRRR measurement-method recommendations, as summarized by Saes et al. 2022:
  1. First measurement ≤3 months post-stroke
  2. Inclusion ≤1 week
  3. Fixed time points
  4. Repeat measurements at least in weeks 1, 12 and 26
  5. Age-matched non-disabled reference data
  6. High-resolution optoelectronic capture
  7. Sampling ≥60 Hz
  8. ≥15 movement repetitions
  9. Performance assays in addition to the reaching task

  [Saes et al. 2022 NNR 36(3):183-207](https://ris.utwente.nl/ws/files/276202481/15459683211062890.pdf)
- SRRR conceptual frame: performance assays measure behavioral restitution, functional tasks measure restitution plus compensation, and a healthy control group is needed to judge convergence to normal movement — [Saes 2022](https://ris.utwente.nl/ws/files/276202481/15459683211062890.pdf)
- Schwarz et al. 2019 (Stroke; PROSPERO CRD42017064279) reviewed 225 studies (N=6197) using 151 different kinematic metrics. Metrics with sufficient evidence on at least one clinimetric property were task/movement time, number of movement onsets/ends, path length ratio, peak velocity, number of velocity peaks, trunk displacement and shoulder flexion/extension. The authors judged the field poorly standardized — [Utwente record](https://research.utwente.nl/en/publications/systematic-review-on-kinematic-assessments-of-upper-limb-movement/); [Stroke DOI](https://www.doi.org/10.1161/STROKEAHA.118.023531)
- Schwarz et al. 2022 (JNER) applied the core set (trunk displacement, shoulder flexion/extension and abduction, elbow flexion/extension, movement time, peak velocity, NVP, SPARC) across 20 ADL tasks with 17 IMUs (Xsens):
  - Onset and end threshold: 2% of peak hand velocity.
  - Movement time: no impairment 4.2 s, mild 5.2 s, moderate 6.4 s.
  - NVP: 31.1 / 34.5 / 53.0.
  - Trunk displacement (p=0.010), shoulder flexion (p=0.001), MT and NVP discriminated impairment levels.
  - NVP "showed good discriminability".

  [Schwarz 2022 JNER, PMC8753836](https://pmc.ncbi.nlm.nih.gov/articles/PMC8753836/)
- Smoothness: a 2021 JNER systematic review and simulation (Mohamed Refai/Saes et al., part 1) recommends SPARC as a valid smoothness metric for reaching after stroke — [JNER s12984-021-00979-0](https://link.springer.com/content/pdf/10.1186/s12984-021-00979-0.pdf) (abstract-level). Cornec et al. 2024 prefer SPARC over the TDSM metric in subacute stroke, because TDSM responsiveness is hindered by movement duration and noise sensitivity — [JNER 2024](https://jneuroengrehab.biomedcentral.com/counter/pdf/10.1186/s12984-024-01382-1.pdf)
- Longitudinal responsiveness (Saes 2022, 32 studies, 46 metrics):
  - Movement time, mean hand velocity and peak hand velocity change over time, mainly early subacute. Their longitudinal association with FMA-UE is weak or non-significant.
  - Time to peak velocity did not change.
  - Jerk, speed metric and peaks metric are responsive early subacute. Their association with FMA-UE is mixed (jerk r=0.48 in Rohrer, speed metric r=0.40).
  - Endpoint accuracy and reach efficiency are responsive.
  - Path error is responsive and associated with FMA-UE (ρ=0.51).
  - Elbow extension combined with shoulder abduction is relevant as the synergy marker.

  [Saes 2022](https://ris.utwente.nl/ws/files/276202481/15459683211062890.pdf)
- Saes 2022 cautions that reach-to-point velocity profiles approximate minimum-jerk, whereas reach-to-grasp profiles are more skewed. Metrics must be compared within the same task, against healthy reference data — [Saes 2022](https://ris.utwente.nl/ws/files/276202481/15459683211062890.pdf)
- Elbow extension kinematics in forward reaching predicted WMFT and FMA performance, while shoulder flexion and trunk displacement did not significantly predict functional or reaching-time outcomes — [search summary, PMC3200261](https://pmc.ncbi.nlm.nih.gov/articles/PMC3200261)

**Operational definitions (standard formulas; per rep, hand = wrist keypoint)**
- Onset and offset: speed crosses 2-10% of peak speed. Schwarz 2022 used 2%. With a robot, offset can be anchored to the touch timestamp.
- Reaction time = onset - target-presentation time (robot cue).
- Movement time MT = offset (or touch) - onset.
- Peak velocity = max |v|. Time to peak velocity, often reported as % of MT.
- Path length ratio (PLR) = sum of |Δp| / |p_end - p_start|. A value of 1 is a straight line, and higher is more curved. It is the inverse of "straightness" or reach efficiency.
- Number of velocity peaks (NVP) = count of local maxima in the speed profile, usually with a minimum prominence.
- SPARC = -∫₀^ωc sqrt[(1/ωc)² + (dV̂/dω)²] dω, where V̂ is the normalized FFT magnitude of the speed profile and ωc is adaptive (the last frequency above amplitude threshold V̄, bounded by ωc_max). Balasubramanian et al. 2015 (JNER 12:112) is commonly cited with ωc_max = 20 Hz and V̄ = 0.05 (from prior knowledge; full text was not retrievable this session, so verify).
- Log dimensionless jerk LDLJ = -ln( (MT³ / v_peak²) ∫ |d²v/dt²|² dt ). It is noise-sensitive because it uses the 3rd derivative of position.
- Trunk displacement = sagittal or 3D displacement of a sternum proxy (mid-shoulder point at 30 fps), referenced to the mean of the first frames. Schwarz used the mean of the first 10 samples.
- Elbow extension = max elbow angle, from the angle between the shoulder→elbow and elbow→wrist vectors. Shoulder flexion = angle of the humerus vs the trunk vertical in the sagittal plane.

### Inferences
- Core per-rep set for this device: reaction time, MT, mean velocity, time to peak velocity, PLR, SPARC, trunk forward displacement, peak elbow extension, peak shoulder flexion, and success/accuracy (touch from the robot). Peak velocity and NVP should be reported only as trends, not absolute values (see Q3).
- A 30 fps camera does not meet the SRRR ≥60 Hz recommendation. The device should be described as "SRRR-informed" rather than "SRRR-compliant". The ≥15 repetitions per session recommendation is easy to meet.
- The robot touch time gives a precise movement end, which removes the main weakness of threshold-based offset detection on noisy markerless data.

### Gaps
- Full text of Kwakkel 2019 was not retrieved, so its exact per-metric recommendations for the 2D reaching assay were not verified.
- Normative healthy values for SPARC, PLR and MT for seated reach-to-touch at standard distances were not retrieved. Reference data depend on the task, so the device should collect its own age-matched healthy reference.
- Exact SPARC parameters from Balasubramanian 2015 were not verified this session.

## Q3. Measuring with markerless RGB-D / pose estimation at 30 fps

### Takeaway
The best validation for this exact use case is Faity et al. 2022 (Kinect v2 at 30 Hz vs Vicon, seated reaching, 2.5 Hz Butterworth). It found these reliable or valid: trunk forward flexion and displacement, movement time, mean velocity, time to peak velocity, path length ratio (after filtering) and the compensation scores. Peak velocity and number of velocity peaks were not reliable, and elbow, shoulder and trunk-rotation angles need caution. MediaPipe and other RGB-only pose studies in stroke (2024-2026) are still proof-of-principle.

### Cited Findings
- Faity, Mottet & Froger 2022, Sensors 22(7):2735. Kinect v2 (30 Hz) vs 6-camera Vicon (100 Hz); 26 healthy adults reaching seated with a dumbbell to induce stroke-like compensation. Filter: dual-pass 2nd-order Butterworth low-pass at 2.5 Hz — [PMC9003545](https://pmc.ncbi.nlm.nih.gov/articles/PMC9003545)
- Faity 2022 ICC / RMSE / bias, Kinect vs Vicon — [PMC9003545](https://pmc.ncbi.nlm.nih.gov/articles/PMC9003545):

| Variable | ICC | RMSE | Bias |
|---|---|---|---|
| Trunk anterior flexion | 0.82 | 3.28° | -1.22° |
| Trunk rotation | 0.38 | 9.17° | — |
| Elbow extension | 0.55 | 20.96° | +13.95° |
| Shoulder flexion | 0.50 | 13.13° | — |
| Shoulder abduction | 0.29 | 11.72° | — |
| Movement time | 0.76 | 0.41 s | +0.01 s |
| Mean velocity | 0.70 | 40 mm/s | — |
| Peak velocity | 0.21 | 204 mm/s | +63 mm/s |
| Time to peak velocity | 0.55 | 0.34 s | — |
| Path length ratio | 0.51 | 0.18 | +0.11 |
| Number of velocity peaks | 0.38 | 2.04 | +0.84 |
| PANU | 0.94 | — | — |
| PAU | 0.95 | — | — |
| Δtrunk | 0.93 | 19.7 mm | -15 mm |
| Δshoulder | 0.88 | — | — |
| Δelbow | 0.47 | — | — |
| Δhand | 0.71 | — | — |

- Faity 2022, effect of filtering (ICC before → after): MT 0.64 → 0.76, PLR -0.12 → 0.51, time to peak velocity 0.19 → 0.55, NVP -0.30 → 0.38, peak velocity -0.05 → 0.21. The authors attribute "artificial jerkiness" to frame-by-frame tracking. Elbow tracking suffers from occlusion and confusion with the armrest. Trunk rotation below about 20° should not be interpreted. Healthy-only sample, and the authors call for validation post-stroke — [PMC9003545](https://pmc.ncbi.nlm.nih.gov/articles/PMC9003545)
- Kinect v2 accurately and reliably assessed PANU, reach length, trunk length and PAU during seated reaching in people post-stroke (Bakhti et al. 2018) — [PMC6236999](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6236999/)
- Kinect v2 was more valid and reliable than Kinect v1 for trunk compensation during reaching, vs video motion capture (2020) — [PMC7763626](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7763626/)
- Literature on Kinect joint angles is mixed. Some studies report excellent reliability for elbow and shoulder flexion, others conclude Kinect kinematics are unreliable — [PMC9003545 intro](https://pmc.ncbi.nlm.nih.gov/articles/PMC9003545)
- MediaPipe Pose Landmarker (single camera) tracked reaching in 7 stroke participants during a gamified task. Proof-of-principle, 2025 — [PMC12752325](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12752325/); [Northumbria](https://researchportal.northumbria.ac.uk/en/publications/using-mediapipe-to-track-upper-limb-reaching-movements-after-stro/)
- A 2024 MediaPipe 2D proof-of-concept for upper-limb trajectories against a known standard — [PMC11683656](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11683656/). A 2026 JMIR Rehab "Track-UL" study tested MediaPipe arm ROM vs Kinovea in stroke for concurrent validity and test-retest reliability (results not retrieved) — [JMIR Rehab 2026 e87128](https://rehab.jmir.org/2026/1/e87128)
- In cervical SCI, MediaPipe 2D, AlphaPose and MediaPipe 3D were compared with 8-camera marker-based capture. 3D markerless approaches were favored — [search summary; Comput Biol Med 2025](https://unige.iris.cineca.it/retrieve/f3970d54-298d-4350-8250-445f107fd095/1-s2.0-S0010482525012600-main.pdf)
- A 2023 bioRxiv validation of 3D marker-less pose (two high-speed cameras) for reaching notes that accuracy in impaired UE had not been established — [bioRxiv 2023.03.16.532711](https://www.biorxiv.org/content/10.1101/2023.03.16.532711.full.pdf)
- No Azure Kinect- or Orbbec-specific stroke reaching validation against Vicon was found — (search, see Gaps)

### Inferences
- YOLO11n-pose with depth lifting is likely noisier than Kinect v2 skeletal tracking for the elbow. The pipeline gives 2D keypoints and back-projects them through depth, so a depth hole or depth from the target or robot at the wrist keypoint creates outliers. Use median depth in a small patch, reject outliers, and constrain bone lengths.
- Filter at about 2.5-6 Hz (Butterworth, zero-phase, offline per rep) before differentiating. Reaching energy sits below about 5 Hz. Faity's 2.5 Hz filter improved PLR, MT and tPV.
- SPARC is less noise-sensitive than jerk-based metrics, and its adaptive cutoff suits 30 fps (Nyquist 15 Hz). A ωc_max of 20 Hz is unreachable at 30 fps, so cap it at about 10 Hz or Nyquist and report the parameters used. LDLJ and NVP from 30 fps markerless data should be avoided or reported only as within-patient trends.
- The most robust metrics here are reaction time and movement time, because the robot cue and touch timestamps anchor them. Robot-measured endpoint accuracy (touch position error) should also be robust.
- Validate on-site with a small study (for example 10 healthy people plus a few patients vs a reference IMU or optical system) before claiming accuracy.

### Gaps
- No published validation of YOLO11-pose (COCO-17) or Orbbec Gemini 336L for clinical reaching kinematics was found.
- No Azure Kinect vs Vicon reaching study in stroke was retrieved.
- MediaPipe stroke studies did not report agreement statistics in the retrieved abstracts.

## Q4. Compensation metrics: trunk, shoulder elevation, detection

### Takeaway
Trunk forward displacement is the best-validated and most camera-friendly compensation metric (Kinect ICC 0.82-0.93). Composite scores (PANU/PAU) are excellent from Kinect (ICC 0.94-0.95). The literature gives no universal cm or degree threshold. Systems set thresholds empirically, per task or relative to healthy or patient baselines.

### Cited Findings
- Trunk displacement during reaching is more than 4.5 times greater in stroke survivors than in healthy unimanual reaching. In hemiparesis the trunk contributes more to endpoint displacement, and it is recruited earlier in the reach — [Levin group / Bim JMB, UBC](https://caris.mech.ubc.ca/files/2017/03/Use-of-Trunk-Compensation-Bim-JMB_AM2-1.pdf); [PMC3412086](https://pmc.ncbi.nlm.nih.gov/articles/PMC3412086)
- PANU (Proximal Arm Non-Use) compares trunk vs arm contribution to reach under spontaneous vs trunk-restrained conditions. It is valid and reliable from Kinect v2 post-stroke — [Bakhti 2018 PMC6236999](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6236999/); [Faity 2022 PANU ICC 0.94](https://pmc.ncbi.nlm.nih.gov/articles/PMC9003545)
- Compensatory vs non-compensatory shoulder movements in stroke reaching — [PubMed 26510934](https://pubmed.ncbi.nlm.nih.gov/26510934/)
- Luo et al. 2023, JNER 20:56: a Kinect compensation-aware VR system. Study 1 set thresholds for compensatory movements in two planar exercises. Real-time detection "could effectively detect all determined compensatory movements" and gave audio-visual feedback. The VR group improved FMA-UE (p=0.045) and WMFT (p=0.009), with no between-group difference. Threshold values are in the full text (PMC10149630), not retrieved — [Europe PMC record / JNER](https://jneuroengrehab.biomedcentral.com/counter/pdf/10.1186/s12984-023-01183-y.pdf)
- A 2025 Kinect compensatory-movement study (Scano et al., MBEC) exists — [CNR IRIS PDF](https://iris.cnr.it/retrieve/e73ae35c-6ad7-4b82-98ab-8728f812f2b2/2025_Scano_KinectCompensatory_MedicalBiologicalEngineeringComputing.pdf) (not opened)
- RPSS scores trunk displacement as an ordinal observational element — [RPSS responsiveness](https://cris.unibo.it/bitstream/11585/937754/4/Responsiveness%20of%20the%20Reaching%20Performance%20Scale%20for%20Stroke.pdf)

### Inferences
- Device compensation metrics (COCO-17 compatible):
  1. Trunk forward displacement = sagittal (camera-depth) shift of the mid-shoulder point, or of the mid-shoulder to mid-hip vector angle (trunk flexion), from rep start to touch.
  2. Trunk lateral lean and rotation, interpreted only above about 20° per Faity.
  3. Shoulder elevation (hiking) = vertical rise of the affected shoulder keypoint relative to the contralateral shoulder or to the hip line.
  4. Trunk-to-hand ratio = Δtrunk / Δhand, a PANU-like index that needs no restraint condition.
- Thresholds should be calibrated per target distance. The usual approach is a healthy-reference band, or a patient-specific baseline with a margin (for example flag when trunk displacement exceeds a healthy 95th percentile). Because the hip keypoints in a seated pose are often occluded, the shoulder midpoint is safer as the trunk proxy.

### Gaps
- No validated, universally accepted cm or degree threshold for "excessive trunk displacement" or "shoulder hiking" was retrieved. Numbers often cited from Cirstea & Levin 2000 or Michaelsen et al. (trunk restraint) were not verified this session.
- No validation of shoulder-elevation detection from 2D or RGB-D pose was found.

## Q5. Reporting: what clinicians want; test-retest reliability

### Takeaway
The literature calls for a "small number of interpretable measures" from portable systems, with healthy reference data and MDC/MCID-based interpretation. Clinical scale reliability is excellent (ICC ≥0.9). For markerless kinematics, reliability is metric-specific: timing and trunk metrics are good, peak velocity, NVP and joint angles are poor to moderate.

### Cited Findings
- Saes 2022 recommends "minimal and portable movement analysis systems" along "with analysis packages that provide a small number of interpretable measures", to make kinematics useful for clinicians. They also call for healthy reference data and fixed time points since stroke onset — [Saes 2022](https://ris.utwente.nl/ws/files/276202481/15459683211062890.pdf)
- Schwarz 2019: kinematic studies "rarely investigate clinimetrics in an unbiased manner". Reliability, measurement error, validity and responsiveness should all be reported — [Utwente](https://research.utwente.nl/en/publications/systematic-review-on-kinematic-assessments-of-upper-limb-movement/)
- Clinical scale reliability: ARAT ICC 0.965; WMFT ICC 0.97; BBT r=0.93-0.98 — [SRAlab ARAT](https://www.sralab.org/rehabilitation-measures/action-research-arm-test); [SRAlab WMFT](https://www.sralab.org/rehabilitation-measures/wolf-motor-function-test); [SRAlab BBT](https://www.sralab.org/rehabilitation-measures/box-and-block-test)
- Markerless kinematic reliability, Kinect v2 vs Vicon agreement as ICC: trunk 0.82-0.93, MT 0.76, PLR 0.51, peak velocity 0.21, NVP 0.38 — [Faity 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC9003545)

### Inferences
Suggested session report:
- **Header:** session date, days since stroke, affected side.
- **Volume:** rep count (aim ≥15 per target condition, per SRRR), success rate, mean RT and MT (median plus IQR), targets reached by distance or direction (workspace map).
- **Movement quality:** SPARC, PLR, peak elbow extension (trend only), shoulder flexion (trend only).
- **Compensation:** trunk displacement in mm, % of reps flagged, Δtrunk/Δhand ratio.
- **Trend:** trend vs baseline, with a "change exceeds MDC" flag. The device's own test-retest study (two sessions within a week) is needed to compute SEM and MDC95 = 1.96·√2·SEM per metric.
- **Context:** clinician-entered FMA-UE, ARAT, WMFT and BBT with MCID bands.

Report medians across reps rather than single reps, to absorb markerless noise. Show healthy reference bands, and fatigue (within-session drift in MT and SPARC).

### Gaps
- No retrieved survey of clinicians' preferences for robotic or kinematic session-report content.
- No test-retest (between-session) reliability of markerless reaching kinematics in stroke patients was retrieved. Faity 2022 reported concurrent agreement in healthy adults only.
