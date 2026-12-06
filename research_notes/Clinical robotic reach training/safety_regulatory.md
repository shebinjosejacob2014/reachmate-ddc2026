# Safety and regulatory requirements for a patient-contact rehabilitation robot (reach-target presentation, AIRBOT P7)

Device under discussion: a 7-DOF non-safety-rated arm (AIRBOT P7) running Python safety logic on an RDK S100P board. It presents a closed gripper as a reach target to a seated patient at 10 cm/s or less (5 cm/s or less near the body). The patient touches the gripper. One RGB-D camera keeps the arm out of the head/torso zone, and there is a software gentle-stop, a software e-stop and a physical e-stop on the arm base. Research date: 2026-12-06.

Source-access note: I read the IEC 80601-2-78 front matter (scope, references, definitions up to 201.3.207) directly from the publisher's free preview PDF (iTeh sample of the 2024 consolidated redline). I read the ISO/TS 15066:2016 tables and formulas from a full-text copy hosted for a university course (diag.uniroma1.it). The detailed IEC 80601-2-78 clause 201.9 text (mechanical hazards, Table 201.102 stopping procedures, Table 201.101 essential performance) is paywalled and I did not see it. Anything about it below comes from secondary sources or is marked as inference.

## 1. IEC 80601-2-78: scope, key requirements, relation to IEC 60601-1 and ISO 14971

### Takeaway
IEC 80601-2-78 (Ed.1 2019 + Amd1:2024, consolidated as Ed.1.1) is the particular standard for "RACA robots", meaning medical robots that physically interact with an impaired patient for rehabilitation, assessment, compensation or alleviation of movement functions. It is used together with IEC 60601-1 and its collaterals, and requires ISO 14971 risk management and IEC 62366-1 usability engineering. A reach-target robot that the patient touches during therapy is very likely in scope. An Ed.2 revision (prEN IEC 80601-2-78:2026) is in progress, so verify which edition applies at submission time.

### Cited Findings
- **Scope (201.1.1):** "applies to the general requirements for BASIC SAFETY and ESSENTIAL PERFORMANCE of MEDICAL ROBOTS that physically interact with a PATIENT with an IMPAIRMENT to support or perform REHABILITATION, ASSESSMENT, COMPENSATION or ALLEVIATION related to the PATIENT'S MOVEMENT FUNCTIONS, as intended by the MANUFACTURER." — [IEC 80601-2-78:2019+AMD1:2024 CSV preview](https://cdn.standards.iteh.ai/samples/22552/ea4fde41a7f74cafb0254632e7fa5cfe/IEC-80601-2-78-2019.pdf)
- **Exclusions (201.1.1):** external limb prostheses (ISO 22523), electric wheelchairs (ISO 7176), diagnostic imaging (IEC 60601-2-33), and **personal care robots (use ISO 13482)**. So ISO 13482 and IEC 80601-2-78 are mutually exclusive by scope: a medical rehab robot follows 80601-2-78, not 13482. — [same preview](https://cdn.standards.iteh.ai/samples/22552/ea4fde41a7f74cafb0254632e7fa5cfe/IEC-80601-2-78-2019.pdf)
- **Covered device types** include exoskeletons, arm/leg robot arms, cane-type devices and body-weight-support systems. For unintended movement requirements, ISO 13482 served as the basis. — [iTeh catalogue summary](https://standards.iteh.ai/catalog/standards/iec/ad2d76e1-de30-4802-b5cc-618bc444630e/iec-80601-2-78-2019) (secondary)
- **Definitions of rehabilitation and the four functions:** Rehabilitation is "treatment to improve movement functions". Assessment is a "procedure to quantify or to aid in the qualification of the level of impairment". Compensation means "support or replacement of body functions". Alleviation means "treatment to ease symptoms". — [PMDA summary of IEC 80601-2-78 Ed.1](https://www.std.pmda.go.jp/stdDB/Data_en/InfData/Infetc/kikaku_info_iec80601-2-78_ed1.pdf)
- **201.3.201 ACTUATED APPLIED PART:** "subcategory of APPLIED PART that is intended to provide actively controlled physical interactions with the PATIENT that are related to the PATIENT's MOVEMENT FUNCTIONS." Note 1: "actively controlled" includes **shared control with the patient or operator**. Note 2: this covers position, force, impedance or admittance control. Note 3: each actuated applied part is part of an actuation system per **IEC 60601-1 clause 9.8.1**. — [preview](https://cdn.standards.iteh.ai/samples/22552/ea4fde41a7f74cafb0254632e7fa5cfe/IEC-80601-2-78-2019.pdf)
- **201.3.206 EMERGENCY STOP:** "manually initiated interruption of operation intended to stop the RACA ROBOT to prevent HARM". Note 1: it is a last resort. Note 2: it **does not allow automatic restart**, unlike a protective stop. Note 3: it does not necessarily cut all power (see IEC 60601-1, 9.2.4). — [preview](https://cdn.standards.iteh.ai/samples/22552/ea4fde41a7f74cafb0254632e7fa5cfe/IEC-80601-2-78-2019.pdf)
- **PROTECTIVE STOP** (secondary): an "interruption of operation automatically initiated by the RACA ROBOT, that allows a cessation of motion for BASIC SAFETY and ESSENTIAL PERFORMANCE purposes", triggered when the robot detects a potentially hazardous situation. — [IEC webstore / iTeh listing via search](https://webstore.iec.ch/en/publication/93014) (secondary)
- **Structure of requirements (table of contents):** 201.9 covers mechanical hazards, including "Table 201.102 – Overview of different stopping procedures". 201.12 covers accuracy of controls and hazardous outputs. 201.14 covers PEMS, i.e. software via IEC 60601-1 cl.14 and IEC 62304. 201.17/202 cover EMC (IEC 60601-1-2). 206 covers usability (IEC 60601-1-6 / IEC 62366-1). 208 covers alarm systems (IEC 60601-1-8). 210 covers physiologic closed-loop controllers (IEC 60601-1-10). 211 covers the home-healthcare environment (IEC 60601-1-11). There is also "Table 201.101 – List of potential ESSENTIAL PERFORMANCEs", Annex AA (examples of RACA robots) and Annex BB (situation awareness, which links ISO 14971 risk management with IEC 62366-1 usability engineering). — [preview ToC](https://cdn.standards.iteh.ai/samples/22552/ea4fde41a7f74cafb0254632e7fa5cfe/IEC-80601-2-78-2019.pdf)
- **Normative references** include ISO 14971:2019, IEC 62366-1:2015+A1:2020, IEC 60601-1:2005+A1:2012+A2:2020, IEC 60601-1-2/-1-6/-1-8/-1-10/-1-11 and ISO 22523. IEC 60601-1-3 and 60601-1-12 do not apply. — [preview](https://cdn.standards.iteh.ai/samples/22552/ea4fde41a7f74cafb0254632e7fa5cfe/IEC-80601-2-78-2019.pdf)
- **Clause 201.9.2.3.1.102** addresses unintended movement under shared control between patient, operator and robot. Survey work on exoskeletons lists "device malfunctioning resulting in unanticipated operation (e.g., device stoppage, unintended movement)" as a key hazard. — [J NeuroEng Rehabil 2023, exoskeleton hazards survey](https://link.springer.com/article/10.1186/s12984-023-01191-y) (secondary)
- **Status:** Ed.1 was 2019-07, Amd1 was 2024-03 and the consolidated Ed.1.1 was 2024. The EU harmonised-candidate draft prEN IEC 80601-2-78:2026 is listed. ISO lists a new edition project (ISO 90453) at enquiry stage. — [EVS prEN IEC 80601-2-78:2026](https://www.evs.ee/en/pren-iec-80601-2-78-2026); [ISO 90453](https://www.iso.org/standard/90453.html)
- **Origin:** IEC/SC 62D and ISO/TC 299 JWG36 (Japan convenor), formed in 2015. The work grew out of ISO/TC 184/SC2/WG7 on personal care robots (the ISO 13482 work). — [preview Introduction](https://cdn.standards.iteh.ai/samples/22552/ea4fde41a7f74cafb0254632e7fa5cfe/IEC-80601-2-78-2019.pdf); [PMDA](https://www.std.pmda.go.jp/stdDB/Data_en/InfData/Infetc/kikaku_info_iec80601-2-78_ed1.pdf)

### Inferences
- The device is a "RACA robot" for rehabilitation, and possibly for assessment if it logs reach kinematics for clinical scoring. The gripper the patient touches is an applied part. Whether it is an *actuated* applied part depends on intended use: if the arm only holds a static target while the patient touches it, the actuation risk is mainly target repositioning near the patient. Once it assists, resists or follows the hand, it is clearly an actuated applied part under shared control (201.3.201 Note 1).
- Essential performance candidates for this device follow the general logic of 60601-1 (performance whose loss causes unacceptable risk). They are: (a) motion stays within the configured workspace and keep-out zones; (b) speed and force stay within configured limits; (c) protective stop on detected hazard and emergency stop on demand; (d) accurate target position, if used for assessment. Table 201.101 lists candidate EPs, but I could not read it. This list is my own derivation.
- Under 60601-1, compliance also brings electrical safety (leakage currents, applied part type B/BF), mechanical strength, stability, temperature, EMC (60601-1-2), alarms (60601-1-8, which covers e-stop and fault alerting) and usability files. None of this is addressed by a hackathon build.

### Gaps
- The verbatim content of 201.9 (Table 201.102 stopping procedures, any numeric force/speed limits, workspace limits, protective-stop requirements) was not accessible. I found no free source that reproduces it. I found no evidence that 80601-2-78 sets numeric body-region force limits like ISO/TS 15066; it appears to rely on risk management. This is unconfirmed.
- The content and timing of Ed.2 are unknown.

## 2. ISO 13482, ISO 10218-1/2:2025 and ISO/TS 15066: PFL limits, SSM formula, stop categories, applicability

### Takeaway
ISO 13482 is formally out of scope for a medical rehab robot (excluded by 80601-2-78). ISO 10218/TS 15066 are industrial standards, not medical ones. However, the TS 15066 biomechanical tables and separation-distance formula are the best available quantitative engineering references, and many rehab-robot developers use them as design inputs within ISO 14971 risk management. TS 15066 content has been folded into ISO 10218-2:2025 (Annex M, informative) and ISO 10218-1:2025. Contact with skull, forehead and face "is not permissible".

### Cited Findings
**ISO 10218:2025 status**
- The 2025 edition of ISO 10218 consolidates the previously separate ISO/TS 15066 collaborative requirements. It adds more explicit functional-safety requirements, a test methodology for the maximum force of Class I robots, cybersecurity measures, and end-effector guidance. Part 1 covers robot manufacturers and Part 2 covers integrators and applications. — [ANSI blog](https://blog.ansi.org/ansi/iso-10218-1-2025-robots-and-robotic-devices-safety/); [A3 news](https://www.automate.org/robotics/news/updated-iso-10218-major-advancements-in-industrial-robot-safety-standards-now-available/anc); [MMH](https://www.mmh.com/article/iso-updates-industrial-robot-safety-standards-2025/Association%20for%20Advancing%20Automation)
- The original TS 15066 Annex A was transformed into **Annex M (informative) of ISO 10218-2:2025**. Secondary sources disagree on whether the collaborative content sits in Part 1 or Part 2. — [arXiv 2602.17822 comparative analysis](https://arxiv.org/pdf/2602.17822); [ANSI blog](https://blog.ansi.org/ansi/iso-10218-1-2025-robots-and-robotic-devices-safety/) (secondary, conflict noted)

**Body-region limits (ISO/TS 15066:2016 Table A.2, read from full text; values unchanged in later sources per [inmotion.global table](https://www.inmotion.global/resources/cobot-safety/iso-ts-15066-body-region-force-limits/))** — [ISO/TS 15066:2016 text](https://www.diag.uniroma1.it/~deluca/pHRI_elective/ISO_TS_15066_2016_en.pdf)

| Region (area no.) | Quasi-static pressure p_s (N/cm²) | Quasi-static force (N) | Transient multipliers P_T / F_T |
|---|---|---|---|
| Skull/forehead: forehead (1), temple (2) | 130, 110 | 130 | not applicable |
| Face: masticatory muscle (3) | 110 | 65 | not applicable |
| Neck (4, 5) | 140, 210 | 150 | 2 / 2 |
| Chest: sternum (8), pectoral (9) | 120, 170 | 140 | 2 / 2 |
| Abdomen (10) | 140 | 110 | 2 / 2 |
| Upper arm: deltoid (12), humerus (13) | 190, 220 | 150 | 2 / 2 |
| Lower arm/wrist: radial bone (14), forearm muscle (15), arm nerve (16) | 190, 180, 180 | 160 | 2 / 2 |
| Hand/fingers: forefinger pad D/ND (17/18) | 300 / 270 | 140 | 2 / 2 |
| forefinger end joint D/ND (19/20) | 280 / 220 | 140 | 2 / 2 |
| thenar eminence (21) | 200 | 140 | 2 / 2 |
| palm D/ND (22/23) | 260 / 260 | 140 | 2 / 2 |
| back of hand D/ND (24/25) | 200 / 190 | 140 | 2 / 2 |

- The text states: "Although Table A.2 provides data for contact with face, skull and forehead, **contact with these areas is not permissible**. See 5.5.5.3." Clause 5.5.5.3 says: "Contact exposure to sensitive body regions, including the skull, forehead, larynx, eyes, ears or face shall be prevented whenever reasonably practicable." — [ISO/TS 15066:2016](https://www.diag.uniroma1.it/~deluca/pHRI_elective/ISO_TS_15066_2016_en.pdf)
- Provenance caveats in the standard itself: pressure values are pain-onset thresholds (75th percentile) from a single University of Mainz study of **100 healthy adults**, tested with a 1.4 × 1.4 cm flat metal probe with 2 mm edge radius. Force values come from a literature review (188 sources) targeting less than AIS 1 (minor bruise). "They will be replaced in future." — [ISO/TS 15066:2016 Table A.2 notes](https://www.diag.uniroma1.it/~deluca/pHRI_elective/ISO_TS_15066_2016_en.pdf)
- **Table A.3 (body model):** hands/fingers k = 75 N/mm, m_H = 0.6 kg. Lower arm/wrist 40 N/mm, 2 kg. Upper arm 30 N/mm, 3 kg. Face and skull 75 and 150 N/mm, 4.4 kg. Chest 25 N/mm, 40 kg. **Table A.4 energy limits:** hands/fingers 0.49 J, lower arm 1.3 J, upper arm 1.5 J, chest 1.6 J, face 0.11 J, skull/forehead 0.23 J. Transient speed limit follows from E = F²/2k = ½·μ·v_rel² with μ = (1/m_H + 1/m_R)⁻¹. — [ISO/TS 15066:2016 A.3.4–A.3.5](https://www.diag.uniroma1.it/~deluca/pHRI_elective/ISO_TS_15066_2016_en.pdf)
- Secondary tables reproduce these values with transcription errors (e.g. "Hand/Finger 135 N"). Verify against the primary text. — [arXiv 2304.14059](https://arxiv.org/pdf/2304.14059); [inmotion.global](https://www.inmotion.global/resources/cobot-safety/iso-ts-15066-body-region-force-limits/)
- German DGUV/BGIA guidance (separate framework) uses 135 N total force and 50 N/cm² partial pressure for hand-finger clamping. — [DGUV info sheet 080](https://www.sifa.dguv.de/medien/fb-holzundmetall/publikationen-dokumente/infoblaetter/infobl_englisch/080_collaborativerobotsystems.pdf) (via search snippet)

**Speed and separation monitoring (ISO/TS 15066:2016 5.5.4.2.3, Formula 1–6)** — [ISO/TS 15066:2016](https://www.diag.uniroma1.it/~deluca/pHRI_elective/ISO_TS_15066_2016_en.pdf)
- S_p(t0) = S_h + S_r + S_s + C + Z_d + Z_r
  - S_h = ∫ v_h dt over [t0, t0+T_r+T_s]. If human speed is not monitored, assume **v_h = 1.6 m/s** toward the robot. The constant form is S_h = 1.6 × (T_r + T_s). A different v_h may be used if justified by risk assessment (ISO 13855, IEC/TS 62046).
  - S_r = v_r(t0) × T_r. T_r is the reaction time: detection, processing and stop activation.
  - S_s is the robot stopping distance. If speed is not monitored, take the worst-case stopping distance (ISO 10218-1 Annex B).
  - C is the intrusion distance (ISO 13855). Z_d is the sensor position uncertainty. Z_r is the robot position uncertainty.
- A note warns that a safety-rated speed limit on the TCP alone does not cover other links. Joint-speed monitoring may be needed.

**Stop categories (IEC 60204-1 via TS 15066 5.5.2)**
- Safety-rated monitored stop = **stop category 2** (decelerate under control, power stays on, standstill monitored). Automatic resume is allowed when the person leaves. Any violation results in a **protective stop, stop category 0** (immediate removal of power). — [ISO/TS 15066:2016 5.5.2](https://www.diag.uniroma1.it/~deluca/pHRI_elective/ISO_TS_15066_2016_en.pdf)
- (IEC 60204-1 definitions, not separately sourced here: Cat 0 = immediate power removal; Cat 1 = controlled stop, then power removal; Cat 2 = controlled stop with power retained.) See Gaps.

**ISO 13482**
- Excluded from 80601-2-78 scope ("personal care ROBOTS (use ISO 13482)"), but its unintended-movement approach was the basis for 80601-2-78. — [80601-2-78 preview](https://cdn.standards.iteh.ai/samples/22552/ea4fde41a7f74cafb0254632e7fa5cfe/IEC-80601-2-78-2019.pdf); [iTeh summary](https://standards.iteh.ai/catalog/standards/iec/ad2d76e1-de30-4802-b5cc-618bc444630e/iec-80601-2-78-2019)

### Inferences
- **Worked numbers (my calculation using the TS 15066 model; the AIRBOT P7 effective mass is assumed, not measured):**
  - Hand transient contact: E_max = 0.49 J, m_H = 0.6 kg. With an assumed m_R = 2 kg, μ ≈ 0.46 kg and v_max ≈ √(2·0.49/0.46) ≈ **1.46 m/s**. The planned 0.10 m/s is about 15× below this.
  - Face (forbidden anyway): E = 0.11 J, m_H = 4.4 kg, μ ≈ 1.38 kg, v ≈ 0.40 m/s. Skull: 0.23 J gives ≈ 0.58 m/s. Even an accidental slow touch at 0.05–0.10 m/s is well under the transient thresholds, but face contact must still be prevented by design (5.5.5.3).
  - **Transient impact is therefore not the binding hazard at these speeds. Quasi-static clamping and pinching is:**
    - fingers trapped between gripper jaws (forefinger pad pain threshold 270–300 N/cm², about 2.7–3.0 N/mm²; with a 2 mm jaw edge, a few newtons can exceed it);
    - the hand pinned between gripper and table, armrest or patient's own body (140 N);
    - the forearm pinned (160 N).
  - A position-controlled arm that keeps pushing toward its target can reach these forces without any speed violation.
- **SSM for head/torso keep-out (illustrative):** Assume T_r ≈ 0.20 s (one 30 fps frame, inference and comms; to be measured) and T_s ≈ 0.10 s at 0.10 m/s. Then S_h = 1.6 × 0.30 = 0.48 m, S_r = 0.10 × 0.20 = 0.02 m, and S_s is about 0.005 m. Before C, Z_d and Z_r are added, S_p ≈ 0.5 m. With the default 1.6 m/s human speed, a 0.5 m keep-out around the head is impractical for a seated reach task. A risk-assessment-justified lower v_h for a seated, supervised patient is allowed by the formula notes, but it must be documented. Alternatively, rely on a geometric workspace limit (the target is never placed above shoulder height or within X cm of the face) as the primary control, with the camera as a secondary layer.
- Stroke and SCI patients may have sensory loss, spasticity and reduced withdrawal reflexes. Pain-onset thresholds from healthy adults may not protect them, because they may not feel or react to a pinch. Limits should be set well below Table A.2, plus a margin.
- A cobot-style PFL claim requires *safety-rated* force/torque limiting (ISO 13849 PL d / Cat 3 per ISO 10218-1). The AIRBOT P7 is not safety-rated, so no PFL or SSM claim can be made. Software checks are risk-reduction measures for a demo, not safety functions.

### Gaps
- I did not verify the exact clause numbers of ISO 10218-1:2025 and 10218-2:2025 (paywalled). The PL requirements for collaborative functions in the 2025 edition are unconfirmed.
- I did not retrieve the content of ISO 13482:2014 (personal care robots) or the status of its revision. That matters little, since it is out of scope.
- I did not retrieve the primary IEC 60204-1 stop-category definitions. The definitions above are standard and widely known, but unsourced in this note.

## 3. ISO 14971 risk management for this device

### Takeaway
ISO 14971:2019 (normatively referenced by 80601-2-78) requires a documented hazard → hazardous situation → harm chain, with risk controls applied in the priority order: inherently safe design, then protective measures, then information for safety. Single-fault safety under IEC 60601-1 means that a Python process on one Linux board cannot be the only barrier against unintended motion. An independent hardware channel (hard-wired e-stop cutting motor power, mechanical or torque limits, a watchdog) is the expected pattern.

### Cited Findings
- 80601-2-78 normatively references **ISO 14971:2019**. Annex BB ties loss of "situation awareness" to the ISO 14971 risk management process and the IEC 62366-1 usability process (Figures BB.1–BB.3, Tables BB.1–BB.4 with goal-directed task analysis examples). — [80601-2-78 preview ToC](https://cdn.standards.iteh.ai/samples/22552/ea4fde41a7f74cafb0254632e7fa5cfe/IEC-80601-2-78-2019.pdf)
- An exoskeleton hazard survey cites "device malfunctioning resulting in unanticipated operation (e.g., device stoppage, unintended movement)" as a top-rated hazard, linked to 80601-2-78 clause 201.9.2.3.1.102. — [J NeuroEng Rehabil 2023](https://link.springer.com/article/10.1186/s12984-023-01191-y)
- The TS 15066 risk-reduction hierarchy for contact (5.5.5.3) includes increasing the contact surface area (rounded edges, smooth or compliant surfaces), and avoiding contact with sensitive regions "whenever reasonably practicable". — [ISO/TS 15066:2016](https://www.diag.uniroma1.it/~deluca/pHRI_elective/ISO_TS_15066_2016_en.pdf)
- The robot stop "does not necessarily shut down all the power" (80601-2-78 201.3.206 Note 3, referring to IEC 60601-1 9.2.4). Stopping-procedure design must therefore be argued explicitly. — [preview](https://cdn.standards.iteh.ai/samples/22552/ea4fde41a7f74cafb0254632e7fa5cfe/IEC-80601-2-78-2019.pdf)

### Inferences (draft hazard table; the hazards and controls are my synthesis using the standards above)
| Hazard / cause | Hazardous situation → harm | Risk controls (design → protective → information) |
|---|---|---|
| Unexpected motion (bug, wrong target, stale command, joint jump on IK flip) | Arm moves toward face/torso → impact, fright, fall from chair | Workspace box limits in joint and Cartesian space checked before every command; target generator restricted to a validated reach envelope below shoulder height and away from the face; IK solution continuity check; speed cap at driver level; hard-wired e-stop; therapist supervision |
| Pinch between gripper fingers | Patient's fingers enter open jaws → crush or laceration | Gripper closed and motor-disabled or mechanically locked during presentation; pad or cover the jaws (soft rounded cap over the closed gripper increases contact area per TS 15066 5.5.5.3); never command open/close while the patient is in reach |
| Clamping hand/forearm between arm and table, armrest or body | Quasi-static force above 140 N (hand) / 160 N (forearm) | Keep the target in free space with no surface behind it; stop motion when the external-force estimate (joint current residual) exceeds a low threshold; make the arm yield on touch (compliant or gravity-comp hold) instead of holding position stiffly; much lower limits for sensory-impaired patients |
| Impact to head | Patient leans or slumps into the path; arm moves toward the face | Geometric keep-out (no target within a fixed distance of the head's nominal position); camera head/torso keep-out → protective stop; slow speed near the body (5 cm/s); seating and strap position fixed |
| Software failure (Python crash, GC pause, thread deadlock, OS hang) | Last velocity command keeps executing; safety checks stop running | Arm-side command timeout or watchdog (motor controller halts if no fresh command within N ms); position-hold or brake on loss; independent hardware e-stop that cuts motor power, not via software |
| Camera failure (dropout, frame freeze, occlusion, false negative on head, depth noise) | Keep-out monitoring silently stops working | Treat loss of fresh frames (timestamp age > threshold) or low tracking confidence as "unsafe" → protective stop; detect frozen frames; geometric limits that do not depend on the camera |
| Communication loss (USB/CAN/Ethernet link between board and arm; this project has seen link dropouts) | Arm executes stale command or keeps holding torque | Heartbeat in both directions; motor-side timeout → stop; on link restore, require manual re-enable (no automatic resume after an e-stop) |
| Power loss / brake behaviour | Arm sags onto the patient's hand or lap | Verify the brake holds the arm in all poses; target pose never directly above body parts |
| Use error (therapist misconfigures limits, patient not briefed) | Unsuitable session parameters | Locked parameter files; pre-session checklist; usability work (IEC 62366-1) |
| Electrical (leakage through the touched gripper) | Shock | For clinical use, the touched part is an applied part: medical-grade isolated supply, 60601-1 leakage tests. For a demo, a SELV supply and insulated target cap |

- **Independent channels:** Under 60601-1 single-fault reasoning, one fault (e.g. the Python process hanging) must not lead to unacceptable risk. The software gentle-stop and software e-stop share a single point of failure with the motion software. The physical e-stop on the arm base is only an independent channel if it removes motor power in hardware. If it is just a button read by software, it is not independent. This needs to be checked on the AIRBOT P7.

### Gaps
- I found no published AIRBOT P7 data on stopping distance, brake behaviour, controller-side command timeouts, or whether the base e-stop is hard-wired. These must be measured or obtained from the vendor.
- Jacobs et al. and similar rehab-robot safety literature was not retrieved in this session.

## 4. Medical device software: IEC 62304 classes and cybersecurity

### Takeaway
The current standard is IEC 62304:2006+A1:2015, with classes A (no injury possible), B (non-serious injury) and C (death or serious injury), assigned after considering hardware risk controls outside the software. Robot motion software that can drive an arm into a patient's head would be class C unless an independent hardware barrier reduces the software's contribution. That barrier is a strong argument for a hardware safety channel. Edition 2 (replacing A/B/C with two process-rigour levels) was still in draft as of mid/late 2026.

### Cited Findings
- **Edition 2 status:** A VDE article dated 22 July 2026 says CD2 was expected in **August 2026** and the text "may still change significantly". Ed.2 replaces A/B/C with **PRL I and PRL II**. — [VDE: IEC 62304 Edition 2 changes](https://www.vde.com/topics-en/health/expertise/iec-62304-edition-2-changes)
- Other sources: Level I ≈ class A, Level II ≈ B+C; the scope extends to health software; Ed.2 stands on its own without a mandatory ISO 13485/14971 tie; there is an informative AI annex. One source claims FDIS from 22 May 2026 with publication in 2027, which conflicts with the VDE timeline. — [NSF](https://www.nsf.org/au/en/life-science-regulatory-news/iec-62304-draft-of-the-2nd-edition-optimized-safety-classes-extended-scope-for-healthcare-software-and-ai); [Critical Software](https://criticalsoftware.com/en/newsroom/iec-62304-edition-2-changes) (conflict noted)
- 80601-2-78 clause 201.14 covers programmable electrical medical systems (PEMS) via IEC 60601-1 clause 14, which invokes IEC 62304. — [80601-2-78 preview ToC](https://cdn.standards.iteh.ai/samples/22552/ea4fde41a7f74cafb0254632e7fa5cfe/IEC-80601-2-78-2019.pdf)
- ISO 10218:2025 adds cybersecurity measures for robots. — [A3](https://www.automate.org/robotics/news/updated-iso-10218-major-advancements-in-industrial-robot-safety-standards-now-available/anc)

### Inferences (based on general knowledge of IEC 62304:2006+A1:2015; not re-verified from primary text in this session)
- Class B adds software requirements, an architecture document, a software unit/integration test plan, integration testing, SOUP identification with known-anomaly review, and risk-related verification over class A. Class C additionally requires detailed design of each unit, unit acceptance criteria (boundary conditions, fault handling, timing) and stricter segregation evidence.
- Python and Linux count as SOUP. A non-real-time OS with a garbage-collected interpreter makes timing claims for safety functions hard to defend. In practice, clinical-grade designs move the motion-safety functions (limits, watchdog, stop) onto a safety-rated controller or MCU and keep the AI, vision and UI in a lower class.
- Cybersecurity: FDA's FD&C Act section 524B "cyber device" requirements (SBOM, vulnerability management, patching plan) and EU MDR Annex I §17.2/17.4 with MDCG 2019-16 apply to networked devices. I did not verify these in this session; see Gaps. For a demo: no open network ports on the robot controller, no remote control path, and patient video processed locally.

### Gaps
- The primary IEC 62304 class definitions and per-class activity table were not fetched (paywalled). The details above come from background knowledge.
- I did not fetch FDA 524B / premarket cybersecurity guidance (2023, updated 2025) or MDCG 2019-16 in this session.

## 5. Regulatory pathways: EU MDR, FDA, NMPA

### Takeaway
- **EU:** a powered rehab robot is an active therapeutic device under MDR Annex VIII **Rule 9**. It is class IIa by default, or IIb if it can administer energy "in a potentially hazardous way". Rule 11 (software) can also apply, and the highest class wins. Class IIa or IIb is the realistic expectation, which needs a notified body.
- **US:** relevant regulations are 21 CFR 890.5380 (powered exerciser, product code BXB, Class I, 510(k)-exempt) and 21 CFR 890.5360 (measuring exerciser / interactive rehabilitation exercise devices, Class II; prescription-use code QKC 510(k)-exempt; code LXJ has 510(k) clearances such as MindMotionPRO K162748).
- I could not verify the exact product codes for InMotion or Armeo Power in this session.

### Cited Findings
- **MDR Rule 9:** "active therapeutic devices intended to administer or exchange energy are class IIa unless … potentially hazardous", which makes them IIb. Classification depends on "the nature, density and site of application of the energy". When several rules apply, the strictest applies. — [Ideagen MDR classification](https://www.ideagen.com/thought-leadership/blog/eu-mdr-understanding-device-classification-rules); [Advisera](https://advisera.com/13485academy/mdr/classification-rules/) (secondary summaries of MDR Annex VIII)
- One manufacturer's commentary argues that treadmill-type powered exercise equipment stays **class IIb** because the mechanical-energy branch of Rule 9 dominates. This is opinion, not a regulator's determination. — [h/p/cosmos](https://www.hpcosmos.com/en/news/medical-device-classification-rules)
- **FDA 890.5380 (BXB), "Exerciser, Powered":** Class I, 510(k)-exempt (limits per 890.9). Covers powered devices for medical purposes "such as to redevelop muscles or restore motion to joints" (examples: powered treadmill, bicycle, parallel bars). Clearance history is mostly CPM devices. — [FDA classification BXB](https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfpcd/classification.cfm?id=BXB); [eCFR 890.5380](https://www.ecfr.gov/current/title-21/chapter-I/subchapter-H/part-890/subpart-F/section-890.5380); [Innolitics BXB](https://fda.innolitics.com/productcode/BXB.md)
- **FDA 890.5360, QKC "Interactive Rehabilitation Exercise Device, Prescription Use":** Class II, 510(k)-exempt, reviewed by OHT5/DHT5B. It is a prescription device "intended to provide an interactive rehabilitation environment by providing exercises". **LXJ** "Interactive Rehabilitation Exercise Devices" is under the same regulation. MindMotionPRO (K162748, 2017) was cleared under LXJ. — [FDA classification QKC](https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfpcd/classification.cfm?id=QKC); [FDA 510(k) K162748](https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfPMN/pmn.cfm?ID=K162748)
- FDA has a legacy guidance on 510(k) preparation for exercise equipment. — [FDA guidance](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/guidance-document-preparation-premarket-notification-510k-applications-exercise-equipment)
- Armeo Spring (Hocoma) is reported to have FDA 510(k) clearance. Armeo Power is described as "CE-certified and FDA-approved" in an academic paper, but neither source gives a K-number or product code. — [ClinicalTrials NCT01485354](https://clinicaltrials.gov/study/NCT01485354); [ETH research collection](https://www.research-collection.ethz.ch/server/api/core/bitstreams/3bf23d1d-c887-438c-be85-b77590eab7e9/content) (secondary)

### Inferences
- For the US, a robot arm that moves targets to the patient and records reach performance most plausibly maps to 890.5360 (interactive rehab exercise / measuring exerciser) or 890.5380 (powered exerciser), depending on whether it applies force to the patient. "510(k)-exempt" exemptions have limitations (890.9): novel technology, such as an autonomous robot with AI vision moving near the head, may exceed them and require a 510(k) or De Novo. A pre-submission (Q-Sub) meeting with FDA is the honest next step.
- In the EU, a notified-body route under Annex IX (QMS per ISO 13485) with the harmonised standards (EN 60601-1, EN IEC 80601-2-78, EN ISO 14971, EN 62304, EN 62366-1) is the expected path for a IIa or IIb device.
- Clinical investigation (EU MDR Art. 62 / ISO 14155, US IDE or non-significant-risk determination by an IRB) would be needed before testing on patients beyond a supervised demo. A hackathon demo on healthy volunteers is not a clinical investigation, but it still needs informed consent and ethics-level precautions.

### Gaps
- I did not verify the FDA product codes or K-numbers for InMotion ARM/WRIST (Bionik), Armeo Power, or Kinova-based assistive or rehab systems. Check the FDA 510(k) database by device name.
- **China NMPA:** I found no source in this session for the classification of rehab robots. Background belief (unverified): active rehab training robots are typically Class II in the NMPA catalogue (category 19, physical therapy/rehabilitation equipment). Needs confirmation.
- I found no primary MDR determination for the Lokomat or Armeo class. Check manufacturers' declarations of conformity.

## 6. Practical safety design checklist: demo now vs clinical certification

### Takeaway
For the hackathon demo, implement layered, conservative controls. Prefer controls that do not depend on the camera or Python. Use a supervised adult volunteer with consent, and never claim the system is "safe" or "certified". For clinical use, essentially the whole safety architecture must be rebuilt around safety-rated hardware and a 60601/80601-2-78/14971/62304 design history file.

### Cited Findings (basis)
- Face, skull and forehead contact is not permissible (TS 15066 5.5.5.3, Annex A). Hand quasi-static limit is 140 N, forearm 160 N, finger-pad pressure 270–300 N/cm². — [ISO/TS 15066:2016](https://www.diag.uniroma1.it/~deluca/pHRI_elective/ISO_TS_15066_2016_en.pdf)
- An emergency stop must not auto-restart; a protective stop may. — [80601-2-78 201.3.206](https://cdn.standards.iteh.ai/samples/22552/ea4fde41a7f74cafb0254632e7fa5cfe/IEC-80601-2-78-2019.pdf)
- Any violation of SSM conditions results in a category 0 stop. A monitored stop is category 2. — [ISO/TS 15066:2016 5.5.2](https://www.diag.uniroma1.it/~deluca/pHRI_elective/ISO_TS_15066_2016_en.pdf)
- If human speed is not monitored, assume 1.6 m/s in the separation calculation. — [ISO/TS 15066:2016 5.5.4.2.3](https://www.diag.uniroma1.it/~deluca/pHRI_elective/ISO_TS_15066_2016_en.pdf)

### Inferences: demo checklist (implement now)
1. **Supervision:** one dedicated safety operator with a hand on the e-stop at all times, separate from the presenter. The patient-volunteer is a healthy adult (no sensory or cognitive impairment), seated with a clear exit.
2. **Consent and briefing:** written or verbal informed consent; explain that it is a prototype, how to stop it, and what will happen. The volunteer can withdraw at any time. Collect no identifiable video, or delete it.
3. **Emergency stops:** verify the base e-stop actually removes motor power independently of software (test with the Python process killed). Add a second e-stop or "stop" button **within the patient's reach**, wired the same way if possible. E-stop gives no automatic restart; re-enabling requires a deliberate operator action.
4. **Speed caps:** global 10 cm/s TCP and 5 cm/s within, for example, 20 cm of the body. Also cap **joint** speeds, since TCP-only limits do not protect against elbow or links (TS 15066 note). Clamp in the lowest software layer that sends commands, and also set the arm controller's own limits if available.
5. **Force/contact caps:** do not hold position stiffly against the patient. On a detected external force (current residual) above a low threshold (e.g. a few tens of N, far below 140 N), stop and back off or go compliant. Validate with a force gauge, including pushing the gripper by hand.
6. **Pinch:** gripper closed and power-disabled during the session; a soft, rounded, large-area cap over the jaws; no surfaces behind the target where a hand could be clamped.
7. **Geometric workspace:** hard Cartesian box and joint limits that keep the target below shoulder height and at least a fixed distance from the head's nominal position. Rejected targets are never commanded. This is the primary head-protection control, independent of the camera.
8. **Camera as a secondary layer:** head/torso keep-out triggers a protective stop. **Stop on camera loss:** stale frames (timestamp age above about 2–3 frame periods), frozen images, low pose confidence or a lost depth stream all trigger a protective stop, not "continue".
9. **Communication and watchdog:** heartbeat between the safety loop and the arm. If the arm controller supports a command timeout, enable it so the arm stops when commands stop. On link dropout: stop, no automatic resume.
10. **Enabling device / dead-man:** a hold-to-run enable switch held by the operator during any motion near the patient is a cheap, strong control.
11. **Startup and test:** a pre-session checklist covering the e-stop test, limit-violation test (command outside the box → rejected), camera-unplug test (→ stop), process-kill test (→ arm stops/holds) and brake check. Log every session.
12. **Honest framing:** describe the system as "a research prototype on a non-safety-rated arm; software limits are risk reduction, not certified safety functions".

### Inferences: what clinical certification would require (not achievable in a hackathon)
- ISO 13485 QMS. An ISO 14971 risk management file. IEC 62366-1 usability file. IEC 62304 lifecycle (likely class C for motion control unless hardware barriers justify B). Full IEC 60601-1 + 60601-1-2 + IEC 80601-2-78 test reports from an accredited lab.
- A safety-rated robot or a safety controller: dual-channel e-stop at stop category 0/1, safety-rated monitored speed, torque/force limiting and workspace limiting (e.g. ISO 13849 PL d, or IEC 61508 SIL 2 equivalents), applied through 60601-1 clause 14 / single-fault analysis. Consider a cobot whose PFL functions are safety-rated, or add an independent safety PLC with torque-sensing or a breakaway target mount.
- The camera keep-out would need a safety-rated sensing argument (e.g. IEC 61496 / IEC TS 62046-type performance). A single consumer RGB-D camera with ML pose estimation is unlikely to qualify as a safety function on its own.
- Clinical evaluation and investigation (ISO 14155), notified body (EU IIa/IIb), FDA 510(k)/De Novo or exempt-with-registration route confirmed via Q-Sub, cybersecurity file (SBOM, threat model) and post-market surveillance.

### Gaps
- I found no published rehab-specific numeric force limit for impaired populations. TS 15066 values are for healthy adults.
- The AIRBOT P7 safety features (controller timeout, e-stop wiring, brake, torque sensing accuracy) are unknown and must be measured.
