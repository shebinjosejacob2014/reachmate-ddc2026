# Build the reach robot as a dose amplifier

A robot that presents a target for a seated patient to reach and touch should be designed, described and tested as a **high-repetition, measured, task-oriented reaching practice tool**. It should not be presented as a therapy that the robot delivers. The evidence supports small-to-moderate gains in arm impairment from robot-assisted training: Fugl-Meyer upper extremity (FMA-UE) improves by about **+6 points** on average, with the largest gains in subacute and severe patients. Gains in daily-life function are small and inconsistent. The largest pragmatic trial, RATULS (n=770), found **no functional benefit over usual care** and did "not support the routine use" of robot training ([PMC6620612](https://pmc.ncbi.nlm.nih.gov/articles/PMC6620612); [Frontiers 2025](https://www.frontiersin.org/journals/neurology/articles/10.3389/fneur.2025.1640522/full)). An unassisted "robot holds the target, patient moves" design fits this evidence well. Unassisted reaching practice performed about as well as robot-assisted reaching in a chronic-stroke pilot, and assistance encourages patients to slack ([JNER 8:42](https://link.springer.com/content/pdf/10.1186/1743-0003-8-42.pdf)). The device's real value is cheap, logged volume and movement-quality measurement. Clinically, that means four things. Targets go at **70-100% of each patient's own reach envelope**, measured from keypoints. A hand-at-rest gate keeps robot motion and patient motion separate in time. Difficulty adapts to hold **about 70-80% success**. The camera cues and logs trunk compensation, which has the best-supported auxiliary evidence. Kinematics are limited to metrics that a 30 fps markerless camera measures reliably (movement time, mean velocity, path ratio, trunk displacement), and peak velocity, velocity-peak counts and joint angles are excluded. Safety is the hard limit. The AIRBOT P7 and a Python loop cannot provide certified safety functions. Tomorrow's demo is therefore a supervised research prototype on healthy volunteers. Any clinical version needs safety-rated hardware and an IEC 60601-1 / IEC 80601-2-78 / ISO 14971 / IEC 62304 design history, and probably EU class IIa-IIb or an FDA 890.5360-type route.

*How to read this report:* claims followed by a link come from the research notes and their cited sources. Sentences marked **(inference)** are design synthesis or expert opinion without a trial behind them. The last section lists everything that is still unverified.

## The evidence buys an impairment claim, not a functional one

**What is established.** The 2018 Cochrane review covered 45 trials and 1,619 participants. Robot and electromechanical arm training improved ADL (SMD **0.31**, 95% CI 0.09-0.52), arm function (SMD **0.35**) and arm strength (SMD **0.46**), with adverse events rare and dropout no higher. The certainty grading is inconsistent between the abstract and the summary-of-findings table ([PMC6513114](https://pmc.ncbi.nlm.nih.gov/articles/PMC6513114); [SoF table](https://pmc.ncbi.nlm.nih.gov/articles/PMC6465047/table/CD006876-tbl-0001)). Its lead author says "we still do not know when or how often they should be used" ([Cochrane news](https://www.cochrane.org/news/featured-review-electromechanical-and-robot-assisted-arm-training-improving-activities-daily)). A 2025 meta-analysis (30 studies, n=1,204) found FMA-UE **+6.17** (3.81-8.53), with high heterogeneity (I²=82%). By phase, subacute patients gained **+8.82**, chronic **+3.74**, and acute results were non-significant. By baseline severity, severe patients gained **+7.53**, moderate **+3.85**, and mild results were non-significant. End-effector (+6.04) and exoskeleton (+6.24) devices did not differ. All subgroups are exploratory ([Frontiers 2025](https://www.frontiersin.org/journals/neurology/articles/10.3389/fneur.2025.1640522/full)). A network meta-analysis found "no clear evidence" favouring any device type ([JNER 2020](https://jneuroengrehab.biomedcentral.com/articles/10.1186/s12984-020-00715-0)).

The counterweight is RATULS. Patients received 45 minutes three times a week for 12 weeks. ARAT success at 3 months was **44%** with the robot, **50%** with enhanced upper-limb therapy and **42%** with usual care. Impairment improved with the robot, but this did not carry over into ADL ([PMC6620612](https://pmc.ncbi.nlm.nih.gov/articles/PMC6620612)). NICE's 2023 evidence review found a small effect whose confidence interval crossed zero, and no probability of cost-effectiveness at £20k/QALY ([NICE NG236 evidence review](https://nice.org.uk/guidance/ng236/documents/evidence-review-17)). Its exact recommendation wording could not be retrieved. No RCT was found of a collaborative arm used purely as a target presenter. The closest analogue is a 2025 cobot system that presents objects "within and slightly beyond the user's reach", known only from its abstract ([PubMed 40644179](https://pubmed.ncbi.nlm.nih.gov/40644179/)).

**Claims to make (inference).** The device delivers and measures high-repetition, task-oriented reaching practice. It is intended as an adjunct to therapist-led care. It reports kinematic correlates of reaching quality and compensation. **Claims to avoid:** ADL or functional benefit, "estimated FMA" scores, superiority over matched-dose conventional practice (RATULS's enhanced-therapy arm did as well or better), and any benefit for orthopaedic shoulder patients, for which no systematic evidence was found. The credible comparator for a future trial is matched-dose conventional reaching practice, not usual care.

### Patient selection follows trial eligibility, and unsupervised use is expert opinion only

Because the device gives no assistance, it only suits patients with some active shoulder flexion and elbow extension **(inference)**. Very severe patients who cannot reach at all, plausibly FMA-UE below about 10-15, cannot use it, even though severe patients gain most from assisted robots. That cut-off is a judgement call, not a published threshold. The best-responding group is likely subacute (1-6 months) patients with moderate-to-severe impairment and residual active reach.

The exclusion criteria come from trial eligibility. The CHISEL clinic-to-home robot trial excluded shoulder or arm pain **VAS >5/10**, **MAS >2**, active upper-limb fractures, arthritis or fixed contractures, and inability to sit for **60 minutes**. It also required **MoCA >21** ([NCT05212181](https://clinicaltrials.gov/study/NCT05212181)). An ArmeoPower trial excluded shoulder instability and pain syndromes that the device worsened ([NCT04697368](https://clinicaltrials.gov/study/NCT04697368)). A shoulder-pain robotics trial excluded subluxation of 3 cm or more ([JNER 10:88](https://jneuroengrehab.biomedcentral.com/articles/10.1186/1743-0003-10-88/tables/2)). Exoskeleton trials vary between MAS <3 and MAS ≤3 ([NCT02720341](https://clinicaltrials.gov/study/NCT02720341)). No guideline sets criteria for unsupervised use, so the tiers below are **(inference)**.

| Tier | Criteria (expert synthesis from trial eligibility) |
|---|---|
| Exclude | Medically unstable or uncontrolled hypertension; shoulder pain >5/10 or pain worsened by reaching; instability or subluxation ≥3 cm; recent arm fracture or surgery without a surgeon's protocol; fixed contractures; neglect or visual-field loss severe enough that the target is not seen; MoCA ≤21 or unable to follow 2-step commands; poor sitting balance; uncontrolled seizures |
| Supervised only | MAS 2-3; mild subluxation or controlled pain; moderate attention deficits or neglect; needs a trunk strap; early subacute; **every patient's first sessions** (calibration and workspace sign-off) |
| Remote-monitored (future) | Stable; pain ≤3/10; MAS ≤1+; MoCA >21; good sitting balance; 2-3 incident-free supervised sessions; therapist-locked workspace |

Orthopaedic post-operative patients need per-patient angle and height caps that follow the surgeon's protocol, for example no active elevation beyond a prescribed angle after rotator-cuff repair. The system has to accept such caps as hard limits **(inference)**.

## Three hundred touches an hour is feasible, but more is not automatically better

**Evidence.** Usual care delivers about **32 repetitions per session** (95% CI 20-44), and a 2023 review found 36-57 in inpatient care ([PubMed 19801058](https://pubmed.ncbi.nlm.nih.gov/19801058/); [PubMed 37151039](https://pubmed.ncbi.nlm.nih.gov/37151039/)). Structured programmes do much better. Inpatients averaged **289 repetitions** in 60-minute sessions with 47 active minutes ([PMC4086414](https://pmc.ncbi.nlm.nih.gov/articles/PMC4086414)). Chronic patients averaged **322 per session** with low pain and fatigue ratings and **97% attendance**, without any gamification ([PMC3235711](https://pmc.ncbi.nlm.nih.gov/articles/3235711)). The dose-response RCT by Lang et al. randomised 85 chronic patients to 100, 200, 300 or an individualised maximum of repetitions per session, four times a week for 8 weeks. It found **"no evidence of a dose-response effect"**, and clinic gains did not translate into more real-world use ([PMC5016233](https://pmc.ncbi.nlm.nih.gov/articles/PMC5016233)). Robot trials show no clear dose signal either. Sessions of ≤30 minutes gave +5.80 and sessions over 30 minutes gave +6.34 (p=0.81) ([Frontiers 2025](https://www.frontiersin.org/journals/neurology/articles/10.3389/fneur.2025.1640522/full)). Kinematics in subacute robot therapy plateaued after about the **10th session** ([PMC6854217](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6854217/)). Cochrane's VR review attributes most VR benefit to **added therapy time** ([Cochrane CD008349](https://www.cochrane.org/evidence/CD008349_virtual-reality-stroke-rehabilitation)).

**Recommended prescription (inference).** Run 30-60 minute sessions, 3-5 per week, in blocks of 4-8 weeks. CHISEL's 60-minute supported-sitting requirement sets a practical upper bound. Aim for 200-300+ touches per session and report the count as a goal, not a requirement. Lang's rate of about 322 per hour implies 5-6 reaches per minute including rest. That sets the robot's cycle budget at roughly 10 seconds per rep, covering repositioning, settling, cue, reach, touch and return. Sessions 1-2 are for acclimatisation and use a lower target, as in the feasibility studies, which excluded the first two sessions from averages.

| Phase | Content | Duration |
|---|---|---|
| Setup and checks | Seat on floor marks, camera-to-robot verification, e-stop test, pain/fatigue rating | 3-5 min |
| Calibration (first session, then weekly) | Arm length, per-direction envelope, rest anchor, trunk baseline, baseline movement time | 3-5 min |
| Warm-up | 10-15 easy targets at 50-60% of envelope, forward and ipsilateral | 2-3 min |
| Training blocks | Blocks of 30-50 reaches, adaptation evaluated over rolling 10-20-rep windows, 1-2 min rests | 30-45 min |
| Re-test block (optional) | Fixed standard target set, same every session, for longitudinal metrics | 2-3 min |
| Close | Pain/fatigue rating, session summary | 2 min |

The **fixed re-test block** matters for reporting. Adaptive targets change every session, so trends in movement time or smoothness are confounded unless some reaches use identical targets each time **(inference)**. Stopping rules are expert opinion because no validated rule exists. Ask for 0-10 pain and fatigue ratings at the start, about every 50 reps or 10 minutes, and at the end. Pause if pain rises by 2 points or more or exceeds about 5/10. Flag fatigue when a rolling 10-rep window shows movement time 20-30% above the first block, smoothness falling, the success rate dropping sharply, or trunk compensation rising. When flagged, insert a rest and lower the difficulty. Stop if the flag persists after rest.

## Targets live inside the patient's envelope, outside the keep-outs, and within the robot's reach

### Measure the envelope the way the Kurillo protocol does

The validated method for camera-based reach space is the Kurillo/Han reachable-workspace protocol. Hand positions are expressed in a shoulder-centred frame, normalised by arm length and projected onto a sphere. They are then outlined with an alpha shape and reported as relative surface area per quadrant. Healthy total relative surface area is **0.586 ± 0.085** with test-retest **ICC 0.97** on a stereo system ([PLoS Currents MD](https://currents.plos.org/md/article/validity-reliability-and-sensitivity-of-a-3d-vision-sensor-based-upper-extremity-reachable-workspace-evaluation-in-neuromuscular-diseases/)). On Kinect v2 it is 0.77-0.83, with ICC around 0.76 ([Chan 2022](https://escholarship.org/uc/item/9ft1m935)). Tracking error was about **4 cm, roughly 5% of arm length** ([Kurillo 2012](https://escholarship.org/uc/item/8bm5b387)). The protocol takes under a minute: arm raises in the 0/45/90/135° planes plus horizontal sweeps at umbilicus and shoulder height, elbow straight, three repetitions, and a strap below the axilla to suppress trunk motion. In healthy norms the contralateral quadrants are small (about 0.07 and 0.035) and the ipsilateral ones nearly full (about 0.25 and 0.23). Cross-body targets are therefore inherently harder even for healthy people.

The implementation below is **(inference)**. Compute arm length as L = median|S−E| + median|E−W| + a hand offset. The offset is about 18-19 cm for a fingertip touch, from ANSUR II hand length, or about half that for a palm or grip contact. Summing segments means elbow flexion does not shrink the estimate, the same reason the PLoS Currents protocol measured acromion-to-olecranon plus olecranon-to-fingertip. Reject any L outside 60-90 cm. The ANSUR II 50th-percentile upper-limb length is **78.6 cm (men) and 72.0 cm (women)** ([NCSU/ANSUR II tables](https://ergocenter.ncsu.edu/wp-content/uploads/sites/358/2026/02/01-Anthropometry-Summary-Tables.pdf)). With 1-2 cm keypoint error, the uncertainty is about ±5% of L, so a "90%" target really sits at 85-95%. The COCO "shoulder" keypoint sits near the acromion surface, not the joint centre. Take its depth as a small-patch median and reject frames where it jumps more than about 5 cm. Store r_max(azimuth, elevation) per angular bin as the patient's envelope. Without a strap, drop calibration samples in which the shoulder midpoint moved forward by more than a few centimetres.

### Place targets by direction, distance and height

**Evidence on distance.** Clinical reaching studies scale targets to arm length. Common choices are 60% and 90% ([Mandon et al.](https://hal.sorbonne-universite.fr/hal-01289428v1/document)), 90% at shoulder, xiphoid and knee height plus 50% at xiphoid ([PMC4554010](https://pmc.ncbi.nlm.nih.gov/articles/PMC4554010)), and 60/100/140% in healthy seated reaching ([Dean, Shepherd & Adams](https://researchers.mq.edu.au/en/publications/sitting-balance-i-trunk-arm-coordination-and-the-contribution-of-/)). Healthy people barely use the trunk within arm's length. In hemiparesis the trunk joins **from movement onset**, and more trunk use goes with poorer elbow extension ([Levin 2002](https://link.springer.com/doi/10.1007/s00221-001-0976-6)). Targets at or beyond 100% therefore provoke compensation by design.

**Layout (inference).** Use a shoulder-centred frame with x forward, y ipsilateral and z up, and place targets at T = S + d·L·[cos(el)cos(az), sin(az)cos(el), sin(el)].

| Parameter | Start | Progression ceiling | Notes |
|---|---|---|---|
| Azimuth | 0°, +30° (ipsilateral) | −30° (contralateral), +60° | Add contralateral only once forward targets are achieved |
| Distance d (fraction of L) | 0.5-0.6 | 0.8-0.9; never above r_max(bin) + 0.05 | 1.0 only as a deliberate trunk/balance challenge with sitting balance confirmed |
| Height | Table/lap to chest (xiphoid) | Shoulder height (el ≈ 0°) | Above-shoulder targets only with clinician sign-off (impingement and hemiplegic shoulder pain risk) |
| Order | Blocked by direction | Random order | Random order adds contextual interference later |

### Enforce keep-outs from the face and torso by geometry first

ISO/TS 15066 states that contact with the skull, forehead and face "is not permissible" and must be prevented "whenever reasonably practicable" ([ISO/TS 15066:2016](https://www.diag.uniroma1.it/~deluca/pHRI_elective/ISO_TS_15066_2016_en.pdf)). No rehab standard gives centimetre clearances. The closest precedent is robot-assisted feeding, which used a pre-feeding pose **30 cm in front of the mouth** and retreated when the head turned ([Idiap/IRI IROS 2018](https://www.idiap.ch/workshop/iros2018/files/05f-mvila_iros_ws2018_final.pdf/@@download/file/05f-mvila_IROS_WS2018_final.pdf)).

The keep-out geometry below is **(inference)**. Model the head as a sphere centred 8-10 cm behind the nose keypoint, with a minimum nose-to-gripper distance of about **30 cm**. Model the torso as a capsule from mid-hip to mid-shoulder, kept at least 15-20 cm clear of the front plane. Combined with d ≥ 0.5, no target comes closer than about 35 cm to the shoulder. The final approach to any target comes from the robot side, at or below it, and never descends toward the head. Add about 3 cm to every keep-out for keypoint and calibration error. These geometric limits are checked against the session's calibrated nominal head and torso positions **before** any command is sent. Live camera monitoring is a second layer on top.

### Intersect with what the robot can reach

Treat each candidate target as the intersection of three sets: the patient envelope, the robot's IK-feasible set and keep-out-free space **(inference)**. The geometry works against near targets. With the shoulder 1.0 m from the base, a forward target at d = 0.5 and L = 0.75 sits 0.62 m from the base, near the arm's stated 0.6-0.7 m reach. A d = 0.9 target sits at 0.33 m. A target at az = +60° and d = 0.9 lands about 0.88 m from a midline base, which is out of reach. **Offset the base 0.2-0.3 m toward the affected side** and consider 0.8-0.9 m shoulder-to-base spacing. Check every candidate for:

- distance from the base no more than 0.9 × maximum reach;
- an IK solution with every joint at least 10° from its limits;
- a swept path that clears the keep-outs;
- camera visibility of both the target and the hand.

If a target fails, first shrink d along the same direction. If that fails, shift elevation by up to ±10°, then substitute the nearest feasible target in the same quadrant. Log failures as "robot-limited", separately from "patient-limited", so progression is not biased. Re-verify the camera-to-robot calibration every session by touching the gripper to 4 or more camera-visible points, and mark the chair position on the floor. The reference protocols used an armless, fixed chair of about **46 cm** seat height ([Chan 2022](https://escholarship.org/uc/item/9ft1m935)).

## One rep is a gated cycle: rest, present, settle, cue, reach, touch, return

The single most important structural decision is **(inference)**: **the robot moves only while the hand is verified at rest, and stays still while the hand is away from rest.** This separates robot motion from patient motion in time, so the patient never reaches toward a moving arm. It also matches the regime in which touch detection already works on this arm: a static hold with the effort baseline re-captured at that pose. The centre-out cycle of home, target and home also gives every rep a clean kinematic baseline ([protocols synthesis; Levin 2002](https://link.springer.com/doi/10.1007/s00221-001-0976-6)).

**Evidence for the segmentation thresholds.** Movement onset is defined as wrist speed above **5% of peak** offline ([PMC9716480](https://pmc.ncbi.nlm.nih.gov/articles/PMC9716480)) or above a fixed **50 mm/s** ([PMC4039311](https://pmc.ncbi.nlm.nih.gov/articles/PMC4039311/table/T2)). In stroke, percentage-of-peak methods can be inaccurate, and noise-based sigma methods are preferred ([Emory ETD](https://etd.library.emory.edu/concern/etds/qz20st71r?locale=en)). A planar robot protocol assisted when no movement had started 2 s after target appearance ([NCT02747433](https://clinicaltrials.gov/study/NCT02747433)). For touch detection with the arm holding still, the momentum-observer residual reduces to measured effort minus the holding effort at that pose. A max-contact-free-residual-plus-margin threshold limits false positives but misses light contacts ([Haddadin et al. 2017](https://iris.uniroma1.it/bitstream/11573/1071580/5/Haddadin_Postprint_Robot-Collisions_2017.pdf)). That matters here because a hemiparetic hand may only brush the target.

The state machine below is **(inference)**. All thresholds are starting values to tune on recorded sessions.

| State | Entry condition | Robot | Exit |
|---|---|---|---|
| WAIT_REST | Previous rep logged | Holding still | Wrist within 8-10 cm of rest anchor, filtered speed < max(5 cm/s, 3σ_rest) for ≥0.5 s, trunk at baseline, seated, fresh frames, nose outside head keep-out → MOVE |
| MOVE | Target passed all feasibility and keep-out checks | Servo stream at ≤10 cm/s, ≤5 cm/s within 20 cm of the body; joint-speed caps | Hand leaves rest during MOVE → decelerate to hold, back to WAIT_REST. Arrived → SETTLE |
| SETTLE | Arrived at target | Hold | Joint speed <0.01 rad/s for 0.3-0.5 s, then 0.5-1 s effort baseline (mean, σ) → CUE |
| CUE | Baseline captured | Hold, touch detector armed | Audio + visual "go"; log t_cue → REACHING |
| REACHING | Cue given | Hold | Onset = speed above threshold for ≥3 frames (log RT). No onset in ~5 s → re-cue once, then TIMEOUT. Touch → TOUCH. Total time > clamp(2-3 × baseline median MT, 3-10 s) → TIMEOUT |
| TOUCH | Combined effort score Σ(Δᵢ/σᵢ)² over J1-J4 above threshold, 3-sample debounce | Hold (or go compliant if force rises past a low cap) | Log t_touch, touch position, trunk displacement; give KR → RETURN |
| TIMEOUT | No touch in window | Hold | Log miss; next target easier or relocated → RETURN |
| RETURN | Touch or timeout | **Hold still** | Hand back in rest zone → LOG → WAIT_REST |
| PAUSE / STOP (any state) | Chair exit (hip z +10 cm or shoulder z +15 cm for >0.3 s), head in keep-out, stale/frozen frames, pose confidence low, pain button, operator command, link loss | Decelerate to hold; e-stop removes power | Operator re-enable only; no automatic resume after an e-stop |

Several implementation details carry over from the earlier motion and vision work on this rig. First, stream every robot move through servo control with a latest-wins setpoint and never use planned trajectories near a person, because SDK 1.2.8 has no cancel RPC. Stopping must be a deceleration-to-hold setpoint, and the stream must never pause, or a latched RateCheck error follows. Second, re-capture the effort baseline at every settle. Third, add hysteresis, re-arming below 0.5× threshold, plus a 0.5-1 s refractory period and a J2 sign gate. Fourth, run an FK-capsule filter to keep robot pixels out of the wrist depth. Fifth, check the Gemini 336L's minimum range: at 1280×800 with a 64-disparity search the Min-Z is 1 m, so use 848×480 or a 256 disparity range ([Orbbec datasheet V1.6](https://download.kamami.pl/p1203693-Gemini-330-series-Datasheet-V1.6.pdf)). The earlier tests recorded the softest touch at only 1.4× threshold. A capacitive pad ANDed with effort is the fallback if light brushes are missed.

## Adapt to about 75% success and cue the trunk, but treat gamification as dose protection

### Difficulty adaptation

**Evidence.** Rehab devices that adapt toward a success rate use different targets: about 70% for ReHapticKnob, which achieved only **62-64% ± 20%** ([PMC4273449](https://pmc.ncbi.nlm.nih.gov/articles/PMC4273449)), 75% for ROBiGAME ([UCLouvain](https://research.dial.uclouvain.be/bitstreams/eb0452e6-bbfc-431f-939c-8feb4c067c97/download)) and about 80% for the FINGER RCT ([PMC12047999](https://pmc.ncbi.nlm.nih.gov/articles/PMC12047999)). The rationale is the challenge-point framework, which does not define task difficulty operationally ([Leeds Beckett scoping review](https://eprints.leedsbeckett.ac.uk/id/eprint/12281/1/ChallengeAcceptedASystematicScopingReviewOfTheapplicationsOfTheChallengePointFrameworkPV-JONES.pdf)). No trial compares success targets. Stroke survivors perceive difficulty in individual ways ([arXiv 2505.04583](https://arxiv.org/html/2505.04583v1)). InMotion's performance-based progression intervenes only when the patient fails to start or finish within a time threshold ([Krebs 2003](https://unpaywall.org/10.1023%2FA%3A1024494031121)).

**Algorithm (inference).** Define a rep as **successful only if** it touched within the timeout **and** trunk displacement stayed under threshold. That builds movement quality into progression. Over rolling 10-20-rep windows, raise difficulty by 5-10% of L in distance, or add a harder direction or height, when success is at least 80%. Lower it when success falls below 50-60% or compensation is excessive. Otherwise hold. A 3-up/1-down staircase is a standard psychophysics rule that converges near 79%, though the research notes do not source this. Adapt one dimension at a time, keep separate state per direction, cap the step size and respect therapist-set minimum and maximum bounds. Re-run the envelope calibration weekly. Later progressions are a shorter timeout, a smaller touch region, a hold-at-target requirement and random target order.

### Trunk compensation feedback

**Evidence.** The trunk cue is the best-supported feature after dose. Trunk restraint, including **auditory feedback**, has a moderate effect on FMA-UE impairment in chronic stroke but insufficient evidence for function ([Wee et al.](https://eprints.soton.ac.uk/362291)). In a 16-patient pilot RCT, a pressure-triggered auditory trunk signal matched or beat a physical stabiliser on near reaching ([JNPT 2010](https://journals.lww.com/jnpt/fulltext/2010/09000/rehabilitation_of_reaching_poststroke__a.3.aspx); [NCT00844870](https://clinicaltrials.gov/study/NCT00844870)). Visual and force feedback both reduced trunk compensation in a single-session crossover ([PubMed 28526482](https://www.pubmed.gov/28526482/)). Kinect-based detection with audio-visual cues is feasible ([JNER 2023](https://jneuroengrehab.biomedcentral.com/counter/pdf/10.1186/s12984-023-01183-y.pdf)). A Kinect VR reaching pilot saw compensatory trunk flexion in **19%** of reps ([PMC6582305](https://pmc.ncbi.nlm.nih.gov/articles/PMC6582305)). A continuous avatar display had low acceptability ([PMC4769960](https://pmc.ncbi.nlm.nih.gov/articles/PMC4769960)). No trial has tested camera-only markerless trunk feedback, and **no validated cm threshold** was retrieved.

**Implementation (inference).** Track forward displacement of the shoulder midpoint against the rep-start baseline. Use the shoulder midpoint because hips are often occluded when seated. Flag compensation above about 5 cm for targets at d ≤ 0.9, which is roughly 2-3 × keypoint noise, and make the threshold therapist-adjustable. Give a short tone or spoken cue when it fires, and count the rep as a "soft fail". Fade the cue over sessions to avoid dependence. Offer a chest strap as the evidence-backed physical alternative under supervision. Interpret shoulder hiking (affected-shoulder rise relative to the contralateral shoulder) and trunk rotation only as trends.

### Feedback design and motivation

**Evidence.** Reviews find no firm superiority of any augmented-feedback type, with trends favouring knowledge of performance, auditory feedback and combined feedback ([PubMed 19861591](https://www.pubmed.gov/19861591/); [JNER 2022](https://link.springer.com/content/pdf/10.1186/s12984-022-01071-x.pdf)). A 2025 meta-analysis reports a large effect of extrinsic feedback on function in stroke, but its exact SMDs were not accessed ([Disabil Rehabil 2025](https://www.tandfonline.com/doi/full/10.1080/09638288.2025.2497461)). Serious games beat conventional therapy at SMD about **0.47** ([JNER 18:100](https://jneuroengrehab.biomedcentral.com/articles/10.1186/s12984-021-00889-1)). In robot devices, however, gamification made **no difference** (p=0.71) ([PMC12265130](https://pmc.ncbi.nlm.nih.gov/articles/PMC12265130/)). For people with aphasia, audio alongside visual feedback and direct action-effect mappings matter ([Galliers et al.](https://openaccess.city.ac.uk/id/eprint/1151/1/assets-afp047-galliers.pdf)).

**Design (inference).** Give knowledge of results on every touch, a chime plus a visual burst. Give movement-quality summaries (lean, straightness, speed) after each block or only when an error exceeds a bandwidth. Show a rep counter, progress toward the session goal, personal bests and reach-envelope growth. Do not show leaderboards, because adaptation pins success near 75%. Give one spoken instruction at a time with an icon, a "show me" first trial and no default time pressure. Never rely on text alone or on the screen side opposite a neglect.

## Report only the kinematics a 30 fps markerless camera can defend

**Evidence on what to measure.** The SRRR consensus recommends kinematics alongside clinical scales. It calls for **≥60 Hz** high-resolution capture and **≥15 repetitions** ([Saes 2022](https://ris.utwente.nl/ws/files/276202481/15459683211062890.pdf)). A 30 fps camera does not meet the sampling recommendation, so the device should be called "SRRR-informed", not "SRRR-compliant". Schwarz's core set, drawn from 225 studies and 151 metrics, is movement time, peak velocity, number of velocity peaks, path length ratio, trunk displacement and shoulder flexion/extension, with SPARC recommended for smoothness ([Schwarz 2019](https://research.utwente.nl/en/publications/systematic-review-on-kinematic-assessments-of-upper-limb-movement/); [JNER 2021](https://link.springer.com/content/pdf/10.1186/s12984-021-00979-0.pdf)). Path error is responsive and associated with FMA-UE (ρ=0.51). Movement time and velocity change mainly in early subacute patients and associate only weakly with FMA ([Saes 2022](https://ris.utwente.nl/ws/files/276202481/15459683211062890.pdf)).

**Evidence on what survives 30 fps markerless capture.** Faity et al. compared Kinect v2 at 30 Hz with Vicon in 26 **healthy** adults doing seated reaching, with a 2.5 Hz zero-phase Butterworth filter. This is the closest validation to this device. No validation of YOLO11-pose or the Gemini 336L exists ([PMC9003545](https://pmc.ncbi.nlm.nih.gov/articles/PMC9003545)).

| Metric (per rep) | Definition | Faity ICC vs Vicon | Use in this device |
|---|---|---|---|
| Reaction time | onset − t_cue | anchored by robot cue | **Report** (robust) |
| Movement time | t_touch − onset | 0.76 | **Report**; robot touch replaces noisy offset detection |
| Mean velocity | path length / MT | 0.70 | **Report** |
| Trunk forward displacement | mid-shoulder shift from rep start | 0.82 (flexion), 0.93 (Δtrunk, bias −15 mm) | **Report** as compensation outcome |
| PANU/PAU-like trunk-to-hand ratio | Δtrunk / Δhand | 0.94-0.95 (PANU/PAU proper) | Report as index; not equivalent to PANU, which needs a restrained condition |
| Path length ratio | Σ|Δp| / |p_end − p_start| | 0.51 (−0.12 unfiltered) | Report median, trend |
| Time to peak velocity | % of MT | 0.55 | Trend only |
| SPARC | spectral arc length of speed profile | not tested | Trend only; cap ωc at ≤10 Hz / Nyquist and state parameters |
| Elbow extension, shoulder flexion | segment angles | 0.55 (bias +14°), 0.50 | Trend only, never absolute |
| Peak velocity, number of velocity peaks | — | 0.21, 0.38 | **Do not report**; peak velocity also needs >50% change for real change in stroke ([PMC6013217](https://pmc.ncbi.nlm.nih.gov/articles/PMC6013217)) |
| Success rate, touch accuracy | robot touch detected in window | robot-sensed | **Report** |

Filtering raised PLR agreement from −0.12 to 0.51 and MT from 0.64 to 0.76. Trunk rotation below about 20° should not be interpreted ([PMC9003545](https://pmc.ncbi.nlm.nih.gov/articles/PMC9003545)). Kinect v2 measured PANU, reach length and trunk length validly in **stroke** patients ([Bakhti 2018](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6236999/)).

YOLO-plus-depth lifting is likely noisier than Kinect skeletal tracking at the elbow **(inference)**. It needs patch-median depth, outlier gating, bone-length constraints, robot-pixel masking and a 2.5-6 Hz zero-phase filter before differentiation. The device must run its own validation before claiming any accuracy: about 10 healthy people plus a few patients against an IMU or optical reference, and a test-retest pair within a week to compute SEM and **MDC95 = 1.96·√2·SEM** per metric. No between-session reliability for markerless reaching in stroke was found.

### The clinician report

**Evidence.** Clinicians are best served by "a small number of interpretable measures" with healthy reference data ([Saes 2022](https://ris.utwente.nl/ws/files/276202481/15459683211062890.pdf)). Therapists want to prescribe once, adjust or override live, and review history ([PMC8082072](https://pmc.ncbi.nlm.nih.gov/articles/PMC8082072/); [arXiv 2603.05252](https://arxiv.org/pdf/2603.05252)). The camera can estimate the Reaching Performance Scale for Stroke's trunk-displacement and elbow elements, since that observational scale separates restitution from compensation ([RPSS responsiveness](https://cris.unibo.it/bitstream/11585/937754/4/Responsiveness%20of%20the%20Reaching%20Performance%20Scale%20for%20Stroke.pdf)). Prehension cannot be scored because COCO-17 has no hand keypoints. Clinician-entered scales provide context. FMA-UE MCID is 4.25-7.25 in chronic stroke and 9-10 or more in subacute ([SRAlab FMA](https://www.sralab.org/rehabilitation-measures/fugl-meyer-assessment-motor-recovery-after-stroke)). ARAT MCID is **5.7** in chronic stroke and 12-17 in acute ([SRAlab ARAT](https://www.sralab.org/rehabilitation-measures/action-research-arm-test)).

**Report layout (inference).** The header gives the date, days since onset and affected side. The **volume** section gives reps, active minutes, success rate and a workspace map of targets reached by direction and distance, plus envelope area against the last calibration. The **quality** section gives medians and IQR of RT, MT, mean velocity and PLR from the fixed re-test block, with SPARC as a trend. The **compensation** section gives median trunk displacement in mm, the percentage of reps flagged and the trunk-to-hand ratio. **Tolerance** covers pain and fatigue ratings and within-session drift. **Trend** shows change against baseline, flagged only when it exceeds the device's own MDC. **Context** holds clinician-entered FMA-UE, ARAT, WMFT and BBT with MCID bands. Wording should say "kinematic correlate", never "estimated FMA". Export as PDF and CSV.

## Safety must not depend on the camera or on Python

### What the standards say

**Evidence.** IEC 80601-2-78 (Ed.1 2019 + Amd1:2024) covers "medical robots that physically interact with a patient with an impairment to support or perform rehabilitation, assessment, compensation or alleviation". It is used together with IEC 60601-1 and normatively references **ISO 14971:2019** and **IEC 62366-1** ([IEC 80601-2-78 preview](https://cdn.standards.iteh.ai/samples/22552/ea4fde41a7f74cafb0254632e7fa5cfe/IEC-80601-2-78-2019.pdf)). It excludes personal care robots, so **ISO 13482 does not apply** to a medical rehab robot. Its definitions matter for this design. An "actuated applied part" includes control **shared with the patient**. An emergency stop is a manual last resort that **does not allow automatic restart**, whereas a protective stop is initiated automatically by the robot. Clause 201.14 brings in software via IEC 60601-1 clause 14 and IEC 62304. An Ed.2 draft (prEN IEC 80601-2-78:2026) is in progress ([EVS](https://www.evs.ee/en/pren-iec-80601-2-78-2026)). The clause 201.9 mechanical-hazard text and the essential-performance table are paywalled and were not read.

ISO/TS 15066, now folded into ISO 10218-2:2025 Annex M, is industrial, not medical. It is still the best quantitative reference ([ISO/TS 15066:2016](https://www.diag.uniroma1.it/~deluca/pHRI_elective/ISO_TS_15066_2016_en.pdf)).

| Region | Quasi-static force | Quasi-static pressure | Transient energy limit |
|---|---|---|---|
| Hand/fingers | 140 N | 200-300 N/cm² (palm 260, finger pad 270-300) | 0.49 J |
| Lower arm/wrist | 160 N | 180-190 N/cm² | 1.3 J |
| Chest | 140 N | 120-170 N/cm² | 1.6 J |
| Face / skull | 65 / 130 N | 110-130 N/cm² | 0.11 / 0.23 J — **contact not permissible** |

These values come from pain onset in **100 healthy adults** and are explicitly provisional. Patients with sensory loss or impaired withdrawal reflexes may not feel or escape a pinch, so device limits should sit well below them **(inference)**. Speed and separation monitoring uses S_p = S_h + S_r + S_s + C + Z_d + Z_r, with an assumed human speed of **1.6 m/s** unless risk assessment justifies a lower figure. A safety-rated monitored stop is stop category 2. Any violation produces a category 0 protective stop.

### What the numbers mean for this rig (inference)

Assume an effective robot mass of 2 kg, which has not been measured. The hand transient limit then implies about **1.46 m/s**, so the planned 0.10 m/s is roughly 15× below it. Transient impact is therefore **not** the binding hazard. **Quasi-static clamping is.** That covers fingers in the gripper jaws, the hand pinned between gripper and table or body, and the forearm pinned. A position-controlled arm can produce those forces at any speed. Separation monitoring with the default 1.6 m/s gives a protective distance of about **0.5 m** (T_r ≈ 0.2 s, T_s ≈ 0.1 s), which is impractical for a seated reach task. The safety case should therefore rest on four things rather than on camera-based separation:

- **time-separation:** the hand-at-rest gate;
- **geometric limits** checked before any command;
- **low speed**, so any transient contact stays harmless;
- **elimination of clamping geometry**.

The camera is a secondary protective layer. A single consumer RGB-D camera running ML pose estimation is very unlikely to qualify as a safety function.

### Hazard table and independent channels

| Hazard | Controls in priority order: design → protective → information |
|---|---|
| Unexpected motion toward face or torso (bug, IK flip, stale command) | Targets only from a validated envelope below shoulder height and ≥30 cm from the nose; Cartesian and joint box checks before every command; IK continuity check; speed caps at the lowest command layer; motion only while hand at rest; hardware e-stop; supervision |
| Finger pinch in gripper | Gripper closed and power-disabled; soft, rounded, large-area cap over the jaws; never actuate the gripper during a session |
| Clamping hand or forearm | No surface behind any target; stop or go compliant on an effort residual of a few tens of N; validate with a force gauge |
| Head impact from lean or slump | Geometric keep-out; camera head/torso monitor → protective stop; 5 cm/s near the body; fixed seat position |
| Python crash, GC pause, OS hang | Arm-side command timeout or watchdog; hold or brake on loss; e-stop that cuts motor power in hardware |
| Camera dropout, freeze or false negative | Frame age > 2-3 periods, frozen frame, low confidence or lost depth → protective stop, not "continue" |
| Communication loss (dropouts already seen on this rig) | Bidirectional heartbeat; stop on loss; manual re-enable only |
| Power loss | Verify brakes hold in every pose; never park the target directly above a body part |
| Use error | Locked parameter files; pre-session checklist; IEC 62366-1 usability work |
| Electrical leakage through the touched part | Demo: SELV supply and insulated cap. Clinic: applied part with 60601-1 leakage testing |

Under IEC 60601-1 single-fault reasoning, one fault must not cause unacceptable risk. The software gentle-stop and software e-stop share a single point of failure with the motion code. **The base e-stop is an independent channel only if it removes motor power in hardware.** Test this with the Python process killed **(inference)**. Add a second stop within the patient's reach and a hold-to-run enabling switch for the operator.

## Plan the regulatory route as class IIa-IIb in the EU and an 890.5360-type device in the US

**Evidence.** Under EU MDR Annex VIII **Rule 9**, active therapeutic devices that exchange energy are class IIa, or **IIb** if the exchange is potentially hazardous. Rule 11 for software may also apply, and the strictest rule wins ([Ideagen](https://www.ideagen.com/thought-leadership/blog/eu-mdr-understanding-device-classification-rules)). In the US, 21 CFR 890.5360 covers interactive rehabilitation exercise devices. Code **QKC** (prescription) is class II and 510(k)-exempt. Code **LXJ** has cleared devices, for example MindMotionPRO K162748 ([FDA QKC](https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfpcd/classification.cfm?id=QKC); [K162748](https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfPMN/pmn.cfm?ID=K162748)). Section 890.5380 (powered exerciser, BXB) is class I and exempt ([eCFR](https://www.ecfr.gov/current/title-21/chapter-I/subchapter-H/part-890/subpart-F/section-890.5380)). IEC 62304:2006+A1:2015 uses classes A/B/C. Edition 2 replaces them with process-rigour levels I and II, and CD2 was still expected in August 2026 ([VDE](https://www.vde.com/topics-en/health/expertise/iec-62304-edition-2-changes)).

**Inference.** In the US, the exemption limitations in 890.9 probably do not cover an autonomous arm with AI vision moving near the head, so plan for a 510(k) or De Novo and open with a Q-Sub. In the EU, plan for a notified body under Annex IX with ISO 13485 and the harmonised EN 60601-1, EN IEC 80601-2-78, EN ISO 14971, EN 62304 and EN 62366-1. Motion software that could drive the arm into a head is IEC 62304 **class C** unless an independent hardware barrier justifies class B. The usual architecture keeps motion safety (limits, watchdog, stops) on a safety-rated controller or MCU and leaves vision, AI and UI in a lower class. Python and Linux are SOUP. Patient studies beyond supervised demos need a clinical investigation under ISO 14155 / MDR Art. 62, or an IDE or IRB non-significant-risk determination. China's NMPA route was not researched.

## Tomorrow's demo is a supervised rep loop; the clinic needs a different safety core

Prioritisation for the 12:00 deadline **(inference)** puts safety items first and retires the arm-behaviour unknowns before any feature work. Every arm test runs first with nobody in the workspace, a foam target and the e-stop in hand. Volunteers are healthy team members only.

| Priority | Item | Pass criterion | Cut if late? |
|---|---|---|---|
| P0 | Hardware e-stop test with Python killed; verify it cuts motor power; second stop within the volunteer's reach | Arm stops and holds; no automatic restart | Never |
| P0 | Servo-stream bench test: hold at 100 Hz, deliberate stream pauses, record when RateCheck latches | Known stream-loss behaviour | Never |
| P0 | Safety layer: Cartesian/joint box, 10/5 cm/s caps plus joint caps, stale-frame/frozen/low-confidence → hold, link loss → hold, clean exit | Out-of-box target rejected; camera unplug stops arm | Never |
| P0 | Fixed target set: 4-6 targets at 0.5-0.8 × L, forward and ipsilateral, chest to shoulder height, ≥30 cm from nose, pre-checked for IK and keep-out | All reachable, none near face | Never |
| P0 | Rep loop: WAIT_REST gate → MOVE → SETTLE (re-baseline) → CUE → touch/timeout → RETURN, robot still while hand is out | 20/20 consecutive cycles, no e-stop | Never |
| P1 | Arm-length estimate from keypoints and scaling of the target set to it | L within 60-90 cm, stable to ±3 cm | Use typed-in arm length |
| P1 | Per-rep log: RT, MT, mean velocity, PLR, trunk displacement, success | CSV written per rep | Log timestamps only |
| P1 | Trunk-lean cue (>5 cm shoulder-midpoint forward) with tone and soft-fail | Fires on deliberate lean, silent on normal reach | Log only, no cue |
| P1 | End-of-session summary screen (reps, success, median MT, % compensated, workspace dots) | Readable in 10 s | Print to terminal |
| P2 | 3-up/1-down staircase on distance per direction | Visible adaptation over 20 reps | Cut |
| P2 | Combined effort score + hysteresis + refractory; capacitive pad if light touches are missed | ≥20/20 light touches, <1 false positive per 10 min | Keep current detector |
| P3 | Full Kurillo envelope calibration, SPARC, PDF report, therapist GUI | — | Cut |

The pitch should use the honest framing: "a research prototype on a non-safety-rated arm; the software limits reduce risk but are not certified safety functions; it delivers and measures reaching practice, with an SRRR-informed metric set". The volunteer briefing covers what will happen and how to stop the system. Video is processed locally and not kept.

Clinical deployment needs a different core, not a polished version of the demo **(inference)**. That means a safety-rated arm, or a safety PLC with dual-channel stops, monitored speed, workspace and torque limiting at about ISO 13849 PL d, plus a breakaway or compliant target mount. It also means an ISO 13485 QMS, the ISO 14971, IEC 62366-1 and IEC 62304 files, and accredited IEC 60601-1, 60601-1-2 and 80601-2-78 testing. Metric validation (agreement against a reference, test-retest, healthy reference data) and a clinician-co-designed prescription interface come next. Then a feasibility study in subacute patients, and finally a trial against **matched-dose** conventional reaching practice, because RATULS showed that is the comparator that matters.

## What remains unverified

| Item | Status | Why it matters |
|---|---|---|
| AIRBOT P7 reach, joint limits, stopping distance, effective mass, brake behaviour, controller command timeout, whether the base e-stop is hard-wired | Not retrieved; must be measured | Every geometric margin and the independent-channel argument |
| Server-side RateCheck stream-loss timeout and recovery | Unknown, closed code | A Python hiccup can latch an error mid-rep |
| YOLO11n-pose + Gemini 336L accuracy for reaching kinematics | No published validation | All metric claims; extrapolated from Kinect v2 in healthy adults |
| Trunk compensation threshold (~5 cm, ~10°) | Commonly cited, not verified | Cue and success definition |
| Exact NICE NG236 1.13.18 wording; AHA 2016 class/LOE for robot therapy | Not retrieved | Guideline positioning |
| InMotion classic layout (8 targets, ~14 cm) and ~600-1,024 movements per session | From memory only | Dose benchmarking |
| SPARC parameters (ωc_max 20 Hz, threshold 0.05) | From memory; 20 Hz unreachable at 30 fps | Smoothness metric |
| Challenge-point framework details; 3-up/1-down ≈ 79% convergence (Levitt) | Not sourced in the notes | Adaptation rationale |
| IEC 80601-2-78 clause 201.9, Table 201.101/102; Ed.2 content | Paywalled | Stopping procedures, essential performance |
| ISO 10218:2025 clause locations and PL requirements | Paywalled; secondary sources conflict | Collaborative-function requirements |
| IEC 62304 per-class activities; FDA 524B and MDCG 2019-16 cybersecurity | Background knowledge only | Software file scope |
| FDA product codes for InMotion and Armeo; NMPA class | Not retrieved | Predicate selection |
| Rehab-specific force limits for sensory-impaired patients | None published | TS 15066 values are for healthy adults |
| All state-machine, timeout, chair-exit and fatigue thresholds in this report | Engineering defaults | Must be tuned on recorded sessions |
| Cobot reach-presentation system (PubMed 40644179) | Abstract only | Closest precedent |

## Conclusion

The research changes what "clinical level" means for this project. It does not mean a robot with stronger therapeutic effects, because no robot has shown functional superiority. It means a device whose every rep is **valid as a measurement**: placed relative to a calibrated envelope, separated in time from robot motion, and anchored by a cue timestamp and a robot-sensed touch, which cancels the main weakness of 30 fps markerless timing. Each rep is also scored for compensation, which no rep counter does. Seen this way, the hand-at-rest gate and the fixed re-test block are not conveniences. The gate is the core of both the safety argument and the measurement argument. The re-test block is what makes session-to-session trends interpretable while targets adapt.

The second implication is architectural. The evidence and the standards agree that the camera should **inform** and the hardware should **protect**. The camera is good at what the clinical literature values here, trunk displacement and timing, and weak at what a safety case needs, guaranteed detection. A clinical successor should therefore spend its effort on two separate things. One is a safety-rated motion core that keeps patients safe even when vision fails. The other is a validated, deliberately small metric set that clinicians can trust. More autonomy and more game elements matter less than either.
