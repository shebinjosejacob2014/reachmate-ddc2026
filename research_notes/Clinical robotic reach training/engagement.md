# Patient engagement, feedback and adaptive difficulty for robot/game-based upper-limb reach training (as of Dec 2026)

Ranking by expected impact on adherence and outcomes, highest first:
1. Practice dose (number of repetitions) delivered and tolerated.
2. Adaptive difficulty that keeps success around 70-80%.
3. Trunk compensation feedback, because the camera makes it cheap.
4. A simple augmented feedback design: knowledge of results on every trial plus sparse knowledge of performance.
5. Gamification and visible progress. These help motivation, but the outcome evidence is weak.
6. A therapist interface and accessibility features. These are needed for adoption and safety, but there is little outcome evidence for them.

Caveat on method: PMC, PubMed and Springer pages blocked automated fetching during this research. Many findings below therefore come from search-result abstracts and snippets, not full texts. Where a number could not be checked against the primary paper, the note says so.

## Practice dose and session structure (context for "a few hundred repetitions")

### Takeaway
About 300 repetitions in a 1-hour session is feasible and well tolerated in chronic stroke. Usual care delivers only about 32 repetitions. However, a dose-response trial comparing 100, 200 and 300 repetitions found no clear functional benefit from more repetitions in chronic stroke. Dose is necessary, but it is not sufficient on its own.

### Cited Findings
- Outpatient feasibility study (Lang group): the 13 completers averaged **322 repetitions per 1-hour session**, attended **97%** of sessions, and rated pain and fatigue low. — [PMC4086414 / Lang group (search snippet)](https://pmc.ncbi.nlm.nih.gov/articles/PMC4086414)
- Inpatient feasibility study: participants were challenged to do **at least 300 repetitions per session**. The first 2 sessions were excluded from the averages because participants were still getting used to high-volume practice. — [PMC3235711 (search snippet)](https://pmc.ncbi.nlm.nih.gov/articles/3235711)
- Observation of usual care: task-specific upper-extremity practice happened in only 51% of upper-limb sessions, with a mean of **32 repetitions per session (95% CI 20-44)**. — [Lang group, search snippet](https://pmc.ncbi.nlm.nih.gov/articles/3235711)
- Dose-response RCT (100 vs 200 vs 300 repetitions per session vs an individualized maximum, chronic stroke): **no evidence of a dose-response effect** on functional capacity in long-standing paresis. — [NCT01146379](https://clinicaltrials.gov/study/NCT01146379); [search summary](https://pmc.ncbi.nlm.nih.gov/articles/PMC5016233)
- Cochrane 2025 on virtual reality: VR "may be most beneficial when people spend many hours using the programme". The benefit appears mainly when VR adds therapy time on top of usual care. — [Cochrane CD008349](https://www.cochrane.org/evidence/CD008349_virtual-reality-stroke-rehabilitation)
- Kinematics in subacute robot therapy improved significantly in the first sessions and **plateaued after about the 10th session**. — [PMC6854217 (snippet)](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6854217/)

### Inferences
- Plan for an acclimatization ramp in sessions 1-2, for example a lower repetition target. Then aim for 300 or more repetitions.
- Because more repetitions alone did not improve function in chronic stroke, difficulty progression and task variability probably matter as much as raw count. The design should not optimize repetition count by itself.
- Proposed session structure (inference, no direct trial evidence found): a short familiarization or warm-up block of easy targets, then blocks of about 30-50 reaches with short rests, so that 300 repetitions fit in about 45-60 minutes. The 322 repetitions per hour in Lang's work implies roughly 5-6 repetitions per minute including rest.

### Gaps
- I found no RCT on the best block and rest structure, or on warm-up, for robot reach training.
- I could not get arm-level results from the dose-response trial (for example whether there was an individualized-maximum advantage).

## Adaptive difficulty algorithms

### Takeaway
The dominant practical approach is performance-based adaptation toward a target success rate of about 70-80%. Systems differ in what they adjust (target distance and size, time limit, robot assistance) and in how fast they adjust. The theoretical basis is Guadagnoli and Lee's challenge point framework. No study has shown that one success target is best for upper-limb stroke, and published algorithms often settle below their target.

### Cited Findings
- Challenge point framework (Guadagnoli and Lee 2004, J Motor Behav 36(2):212-224): learning is best at the "functional task difficulty" that matches the learner's skill, and this point moves as skill improves. Task difficulty is not operationally defined in the framework. — [Wikipedia summary of Guadagnoli & Lee](https://en.wikipedia.org/wiki/Challenge_point_framework); [Leeds Beckett 2025 scoping review of CPF applications](https://eprints.leedsbeckett.ac.uk/id/eprint/12281/1/ChallengeAcceptedASystematicScopingReviewOfTheapplicationsOfTheChallengePointFrameworkPV-JONES.pdf)
- ADAPT, an upper-extremity stroke system (Choi et al. line of work), raised difficulty step by step toward a performance-based "optimal challenge point" and kept adjusting to hold performance near it. A 2016 proof-of-concept study argued that "just right" challenge gives the most useful sensorimotor feedback. — [PMC5278766 (snippet)](https://pmc.ncbi.nlm.nih.gov/articles/PMC5278766)
- ReHapticKnob hand robot (Metzger et al., JNER 2014; 6 subacute patients): a simple algorithm adjusted difficulty per exercise to hold a **70% success rate**, described as an optimal balance of motivation and challenge. Achieved performance was **62% ± 20% initially and 64% ± 21% across therapy**, so the target was met only loosely. — [JNER 11:154](https://jneuroengrehab.biomedcentral.com/track/pdf/10.1186/1743-0003-11-154); [PMC4273449](https://pmc.ncbi.nlm.nih.gov/articles/PMC4273449)
- ROBiGAME end-effector serious game: holds success at **75%** "to maintain motivation and enhance re-learning". The evidence is preliminary. — [UCLouvain (snippet)](https://research.dial.uclouvain.be/bitstreams/eb0452e6-bbfc-431f-939c-8feb4c067c97/download)
- FINGER robot RCT in chronic stroke (n=46): the algorithm titrated success to **about 80%** for each training mode. — [PMC12047999 (snippet)](https://pmc.ncbi.nlm.nih.gov/articles/PMC12047999)
- InMotion / MIT-Manus "performance-based progressive" therapy (Krebs et al. 2003): robot assistance is triggered by **speed, time or EMG thresholds**, so the robot helps only when the patient fails to start or finish within the threshold. Metrics are based on the speed-accuracy trade-off. — [Krebs et al. 2003, Autonomous Robots](https://unpaywall.org/10.1023%2FA%3A1024494031121); [Frontiers Neurosci 2016 (Krebs group)](https://www.frontiersin.org/journals/neuroscience/articles/10.3389/fnins.2016.00518/pdf)
- Adaptive training algorithm for robot-assisted upper-arm rehab: adapts parameters to the individual for therapeutic human-robot interaction. — [PMC3849953](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC3849953/)
- Adaptive task level combined with dynamic score feedback (Pan et al.) was reported as effective for incentive and efficacy, but the sample was tiny: 1 healthy adult and 2 patients. — [PMC6402196](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6402196/)
- Personalized difficulty: stroke survivors perceive exercise difficulty in varied, individual ways, so generic difficulty values may not fit. The paper proposes learning a difficulty model for each user. — [arXiv 2505.04583](https://arxiv.org/html/2505.04583v1)
- 2025 meta-analysis of robotic upper-limb rehab, including device features: the subgroup with gamification showed **no significant difference** from devices without it (p = 0.71). — [PMC12265130](https://pmc.ncbi.nlm.nih.gov/articles/PMC12265130/)

### Inferences
- Recommended default: aim for **about 70-80% success** over a rolling window. A weighted up-down staircase can do this: for example, after 3 consecutive successes increase difficulty, and after 1 failure decrease it. A 3-up/1-down rule converges near 79% success. This convergence figure is standard psychophysics (Levitt 1971), not taken from the sources above.
- Our parameters for difficulty: target distance as a fraction of maximum reach, height and lateral angle (toward the affected-side workspace), target size or touch tolerance, time allowed, and required hold time. Adapt one dimension at a time and keep per-direction difficulty, as in ReHapticKnob's per-exercise adaptation.
- Use the Krebs approach for timeouts: if the patient has not moved within a time threshold, give a cue or make the target easier instead of failing them repeatedly.
- Bound adaptation with therapist-set limits on minimum and maximum reach and a cap on step size, since achieved success varied by ±20% between patients.

### Gaps
- I found no head-to-head trial of different success targets (for example 60% vs 80%) for upper-limb outcomes.
- I could not get the current published Armeo or Gloreha adaptation algorithms. Their commercial "auto-adaptive" modes appear to be proprietary, and I found no source.

## Feedback for motor learning (KR vs KP, frequency, modality)

### Takeaway
Reviews from 2005-2010 found no firm evidence that any single type of augmented feedback is superior for upper-limb function. There were trends favoring knowledge of performance (KP), auditory feedback, and combined visual plus sensory feedback. A 2025 meta-analysis of brain injury reports a large effect of extrinsic feedback on function and a moderate effect on motor learning in stroke. Evidence on faded or summary feedback schedules in stroke remains thin.

### Cited Findings
- Subramanian, Massie, Malcolm and Levin (2010), Neurorehabil Neural Repair, "Does provision of extrinsic feedback result in improved motor learning in the upper limb poststroke?" It defines knowledge of results (KR) as success or failure and KP as movement quality. — [PEDro record](https://search.pedro.org.au/search-results/record-detail/24960); [ResearchGate](https://www.researchgate.net/publication/38040798_Does_Provision_of_Extrinsic_Feedback_Result_in_Improved_Motor_Learning_in_the_Upper_Limb_Poststroke_A_Systematic_Review_of_the_Evidence); [PubMed 19861591](https://www.pubmed.gov/19861591/)
- Citing papers summarize that review as finding that auditory feedback improved movement quality immediately after training, while longer-term effects were little studied. — [search summary of citing literature](https://pmc.ncbi.nlm.nih.gov/articles/PMC11849245/)
- A related stroke review reported "trends in favour of providing augmented knowledge of performance feedback, augmented auditory and combined sensory and visual feedback". It found no consistent effect on motor relearning across feedback types. — [JNER review, s12984-022-01071-x (snippet)](https://link.springer.com/content/pdf/10.1186/s12984-022-01071-x.pdf)
- Earlier review (van Dijk et al. 2005, PubMed 20345249 lineage): there was no firm evidence that augmented feedback improves upper-extremity motor function. Electromyographic (EMG) biofeedback, kinetic feedback, kinematic feedback and KR showed no differences. — [University of Twente record](https://research.utwente.nl/en/publications/effect-of-augmented-feedback-on-motor-function-of-the-affected-up/); [PubMed 20345249](https://www.pubmed.gov/20345249/)
- 2025 systematic review and meta-analysis (Disabil Rehabil) on extrinsic feedback in congenital and acquired brain injury: **large effect on functional recovery and moderate effect on motor learning in adults with stroke**. I could not access exact SMDs. — [Taylor & Francis 10.1080/09638288.2025.2497461](https://www.tandfonline.com/doi/full/10.1080/09638288.2025.2497461)
- 2025 scoping review on extrinsic performance feedback **and reward** to improve upper-limb motor behaviour after stroke. This is the most current synthesis, but I could not read the full text. — [PMC11849245](https://pmc.ncbi.nlm.nih.gov/articles/PMC11849245/)
- A narrative review notes that more research is needed on verbal vs visual vs video vs kinematic feedback and on **reduced-frequency and summary schedules** in stroke. — [PubMed 16777770 (snippet)](https://pubmed.ncbi.nlm.nih.gov/16777770/)
- Cluster-randomized pilot of reaching rehabilitation (J Neurol Phys Ther 2010) used fading as a design element. — [JNPT 2010](https://journals.lww.com/jnpt/fulltext/2010/09000/rehabilitation_of_reaching_poststroke__a.3.aspx)
- 2025 scoping review of motor-learning principles reported in upper-limb task-oriented stroke trials: feedback and other principles are often poorly reported. — [PubMed 41238370](https://pubmed.ncbi.nlm.nih.gov/41238370/)
- Aphasia gaming study: **audio alongside visual feedback** matters for players with aphasia, as do direct, natural mappings between actions and effects. — [Galliers et al., City Univ London](https://openaccess.city.ac.uk/id/eprint/1151/1/assets-afp047-galliers.pdf)

### Inferences
- Give immediate KR on every touch, with a success sound and a visual burst. It is cheap and supports engagement and the reward signal.
- Give KP (trunk lean, path straightness, speed) as summary or faded feedback: for example after each block of 10, or only when an error exceeds a threshold (bandwidth feedback). This avoids dependence. The guidance-hypothesis rationale comes from motor-learning theory (Winstein & Schmidt), which I did not verify in this session.
- Use both audio and visual channels, because some patients have aphasia, low vision or neglect.

### Gaps
- I could not retrieve full abstract numbers for Subramanian 2010, so check before quoting effect sizes.
- I found no stroke-specific RCT that directly compares 100% vs faded KP frequency for reaching retention.

## Trunk compensation feedback

### Takeaway
Of all the questions, this one has the most directly relevant evidence. Trunk restraint, whether physical or by auditory feedback, gives a **moderate reduction in upper-extremity impairment** in chronic stroke. Auditory trunk-sensor feedback is **at least as effective as physical restraint**, and in some measures better. Evidence that it improves *function* is insufficient. A camera that detects forward trunk lean and plays a cue is a well-supported design choice.

### Cited Findings
- Wee et al., systematic review and meta-analysis (Neurorehabil Neural Repair): trunk restraint in any form, including auditory feedback, had a **moderate effect on reducing UE impairment in chronic stroke**. Evidence that it improves UE function was insufficient. — [Wee et al. (Southampton eprint)](https://eprints.soton.ac.uk/362291/1/__soton.ac.uk_ude_personalfiles_users_sw3u10_mydesktop_Publcns%2520for%2520ePrings_SKW_Trunk%2520Restraint%2520to%2520Promote%2520Upper%2520Extremity%2520Recovery%2520in%2520Stroke%2520Patients-%2520A%2520Systematic%2520Review%2520and%2520Meta-Analysis.pdf)
- Thielman 2010 pilot RCT (n=16, chronic stroke): a **pressure-triggered auditory signal** was compared with a **physical trunk stabilizer**. Both improved most outcomes. Auditory feedback gave greater improvement in reaching performance (RPS-near). — [J Neurol Phys Ther 2010](https://journals.lww.com/jnpt/fulltext/2010/09000/rehabilitation_of_reaching_poststroke__a.3.aspx); [NCT00844870](https://clinicaltrials.gov/study/NCT00844870)
- NCT00844870: training under less restrictive conditions with auditory trunk-sensor feedback improved functional and impairment measures more than stabilized training. — [ClinicalTrials.gov NCT00844870](https://clinicaltrials.gov/study/NCT00844870)
- Randomized crossover study, single session: both **visual and force feedback reduced trunk compensation** during reaching, and neither was superior. — [PubMed 28526482](https://www.pubmed.gov/28526482/)
- RCT comparing a trunk harness with verbal trunk-position cues during unrestrained reaching (Medicine 2015). Its framing raises the possibility that continuous restraint fosters feedback dependence. — [PMC4554010](https://pmc.ncbi.nlm.nih.gov/articles/PMC4554010)
- Ongoing trial "Sonic Sleeve": compares feedback vs no feedback for compensation while patients reach with self-selected music. — [ISRCTN12969079](https://isrctn.com/ISRCTN12969079)

### Inferences
- Implement camera-based trunk displacement, for example shoulder-midpoint or sternum forward displacement against a calibrated seated baseline. When displacement exceeds a threshold, play an auditory cue and show a visual cue.
- Make the threshold configurable by the therapist. Trials commonly used around 5 cm of trunk displacement as the restraint point, but I did not verify that figure in this session.
- Consider fading the cue over sessions to avoid dependence. An option is to count a lean-assisted touch as a "soft fail", which links compensation feedback to KR.
- Place targets within the reach the patient can achieve *without* trunk lean. Calibrate arm-only reach at session start, because distant targets invite compensation.

### Gaps
- I found no large, long-follow-up RCT of auditory vs physical restraint.
- I found no validated camera-only (markerless) trunk-feedback trial. Existing trials used pressure sensors, harnesses or motion capture.

## Motivation, gamification, progress and adherence

### Takeaway
Serious games and VR give small-to-moderate upper-limb benefits over conventional therapy. Most of that benefit may come from added dose, not from the game itself. Gamification as a device feature showed no added effect in a 2025 robotic meta-analysis. Motivation features (variety, scores, adaptive challenge, goals) are widely recommended for keeping patients practicing, but direct adherence data are sparse.

### Cited Findings
- Cochrane VR review (Laver et al., Issue 6, 2025, evidence searched to Sep 2023): **190 studies, 7,188 participants**. VR "may slightly improve" arm function compared with alternative therapy, and VR added to usual care "probably" increases arm function, mainly through extra therapy time. Adverse events were few and mild (pain, headache, dizziness), and none were serious. — [Cochrane summary](https://www.cochrane.org/evidence/CD008349_virtual-reality-stroke-rehabilitation); [Cochrane news](https://www.cochrane.org/about-us/news/virtual-reality-gives-stroke-rehab-new-dimension)
  - Numbers from the 2017/18 version (pub4), which the fetched page also showed. VR vs conventional therapy: SMD 0.07 (95% CI -0.05 to 0.20), 22 studies, n=1,038, low quality. VR added to usual care: SMD 0.49 (0.21 to 0.77), 10 studies, n=210, low quality. I could not confirm the 2025 pooled estimates. The 2025 summary says 67 trials compared arm function with alternative therapy. — [Cochrane pub4 abstract](https://cochranelibrary.com/cdsr/doi/10.1002/14651858.CD008349.pub4/pdf/CDSR/CD008349/CD008349_abstract.pdf)
  - Derick Wade's editorial calls the 2025 conclusion "surprisingly weak" given the size of the review, and notes that the trials are small. — [PMC12247029](https://pmc.ncbi.nlm.nih.gov/articles/PMC12247029)
- Serious-games meta-analysis (Doumas et al., JNER 2021): **42 trials, 1,760 participants**. Serious games beat conventional therapy for upper-limb function, **SMD about 0.47**. — [JNER 18:100](https://jneuroengrehab.biomedcentral.com/articles/10.1186/s12984-021-00889-1); [PubMed 34130713](https://pubmed.ncbi.nlm.nih.gov/34130713/?dopt=Abstract)
- 2025 robotic upper-limb meta-analysis: says gamification and objective feedback "may support motivation and meaningful engagement", but the subgroup with gamification did not differ (p = 0.71). — [PMC12265130](https://pmc.ncbi.nlm.nih.gov/articles/PMC12265130/)
- Scoping review of design requirements for a home upper-limb rehab robot: **42 requirements** across function, usability, software and safety. Offering **multiple games** was important for motivation. A user-friendly interface and recording of performance were required. — [Top Stroke Rehabil 2021](https://www.tandfonline.com/doi/full/10.1080/10749357.2021.1943797)
- Pan et al.: dynamic score feedback plus adaptive task level was reported to work as an incentive (pilot only). — [PMC6402196](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC6402196/)
- Lang feasibility study: 97% attendance with about 300 repetitions per session and no gamification. Supervised structure and progression alone gave high adherence. — [PMC4086414](https://pmc.ncbi.nlm.nih.gov/articles/PMC4086414)

### Inferences
- Treat game elements as a way to protect dose (repetition count and attention), not as a therapy in themselves.
- Highest-value elements: a visible repetition counter and progress toward the session goal, per-session progress charts (reach area, speed, success rate, compensation-free percentage), several game themes for variety, and patient-set goals agreed with the therapist.
- Avoid leaderboards that show decline, because difficulty adaptation keeps success near 75%. Show personal bests and workspace growth instead.

### Gaps
- I found no recent (2024-2026) meta-analysis with adherence or dropout as the primary outcome for gamified upper-limb stroke rehab.
- I found no RCT isolating goal-setting or progress visualization within robot therapy.

## Fatigue detection and when to stop

### Takeaway
Smoothness and movement-time metrics are validated as *progress* markers. Fatigue appears mainly as a confound. I found no validated within-session kinematic fatigue-stop rule for stroke reaching, so any rule would be heuristic.

### Cited Findings
- 41 stroke patients across 3 robot exercises: **smoothness-based features were the best of 17 kinematic features** for evaluating progress. Smoothness measures are used partly to account for fatigue and concentration lapses. — [bioRxiv 2020.04.15.043919](https://www.biorxiv.org/content/10.1101/2020.04.15.043919v1.full.pdf)
- Robot study with 31 patients: 4 of 5 smoothness metrics increased with therapy. — [PubMed 24052027 / related](https://pubmed.ncbi.nlm.nih.gov/24052027/)
- Review of kinematic measures for upper-limb robot therapy and their correlation with clinical scales. — [ResearchGate review](https://www.researchgate.net/publication/322684131_Kinematic_measures_for_upper_limb_robot-assisted_therapy_following_stroke_and_correlations_with_clinical_outcome_measures_A_review)
- The Lang high-repetition sessions used patient-rated pain and fatigue, which stayed low. — [PMC4086414](https://pmc.ncbi.nlm.nih.gov/articles/PMC4086414)

### Inferences
- Heuristic fatigue monitor, to be confirmed in pilot data:
  - Compare a rolling 10-repetition window against the first block of the session.
  - Flag fatigue when movement time rises by more than about 20-30%, or smoothness falls (for example spectral arc length or number of velocity peaks), or the success rate drops sharply, or trunk compensation rises.
  - When flagged, insert a rest, lower the difficulty, and ask the patient to rate fatigue (for example Borg or a 0-10 visual scale).
  - Stop when the flag persists after rest, or when the patient reports pain.
- Rising trunk compensation is likely an early fatigue sign, since patients recruit the trunk when shoulder and elbow capacity drops. This is a hypothesis I did not verify here.

### Gaps
- I found no published validated threshold for stopping a session on kinematic fatigue in stroke reaching.

## Therapist interface

### Takeaway
Clinicians want three things: (1) prescribe and customize a plan once, then let the patient run it semi-independently, (2) adjust assistance and difficulty and override them live, and (3) review history and progress data to adjust the plan. Evidence comes from requirement and usability studies, not outcome trials.

### Cited Findings
- Hand-function platform for minimally supervised therapy: a separate therapist GUI to customize the plan up front, and a patient section to do the predefined exercises alone. — [PMC8082072](https://pmc.ncbi.nlm.nih.gov/articles/PMC8082072/)
- VR telerehab console: therapists build personalized exercises, review rehab history, and adjust plans from collected data. — [Appl Sci 2024, 14:12022](https://doi.org/10.3390/app142412022)
- 2026 position paper on collaborative robots in rehab: therapists need intuitive interfaces to set up exercises, change assistance levels and correct robot movements, and requirements should be co-designed with clinicians. — [arXiv 2603.05252](https://arxiv.org/pdf/2603.05252)
- Home robot requirements review: performance recording is a core software requirement, and physiotherapists ranked the requirements. — [Top Stroke Rehabil 2021](https://www.tandfonline.com/doi/full/10.1080/10749357.2021.1943797)
- Remote haptic therapist guidance (2026): therapists prefer intuitive, physical-style guidance over parameter menus. — [arXiv 2602.21783](https://arxiv.org/pdf/2602.21783)

### Inferences
- Prescription parameters to expose:
  - repetition goal and session length, with block size and rest length
  - workspace bounds (minimum and maximum reach, height, lateral range, side)
  - success-rate target and adaptation on or off
  - trunk-lean threshold and whether the trunk cue is on
  - feedback modes (sound, voice, KP frequency)
  - language and voice
  - fatigue rules
- Live controls: pause or stop, make easier or harder, skip a target, and emergency stop.
- Reports: repetitions, success rate, active reach workspace (area or volume), movement time, smoothness, and percentage of compensation-free reaches, shown per session and as a trend. Export as PDF or CSV.

### Gaps
- I found no clinician survey specific to robot-presented reach targets or camera-based trunk monitoring.

## Accessibility for older adults and post-stroke cognition or aphasia

### Takeaway
Design guidance is fragmented. Consistent themes are combined audio and visual feedback, direct and natural action-to-effect mappings, adjustable difficulty, simplified interfaces, and co-design with patients and speech therapists.

### Cited Findings
- People with aphasia playing games: audio alongside visual feedback, multiple input modes and direct, natural mappings were important. — [Galliers et al. ASSETS](https://openaccess.city.ac.uk/id/eprint/1151/1/assets-afp047-galliers.pdf)
- Aphasia Games for Health: co-designed by people with aphasia, speech pathologists and game designers. — [Stanford News](https://news.stanford.edu/?p=39601)
- Serious game for older adults with mild cognitive impairment (n=19 pilot): everyday tasks, adjustable difficulty and motivational mechanisms. — [PMC11007382](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11007382/)
- Dementia serious-game app pilot: System Usability Scale (SUS) mean 79 ("good"). Low data quality and the need for a simplified design are inherent in this population. — [JMIR Serious Games 2025](https://games.jmir.org/2025/1/e69812)
- Conceptual framework (2024) for user-centred serious games for older adults' cognitive rehab. — [JMIR Aging 2024](https://aging.jmir.org/2024/1/e41437/XML)

### Inferences
- One instruction at a time, with short spoken prompts in the patient's language plus an icon or animation demonstration.
- High-contrast, large targets on screen that mirror the physical robot target.
- No time pressure by default.
- Consistent success and failure sounds.
- A "show me" demo on the first trial.
- Avoid relying only on text, because of aphasia and low literacy.
- Avoid relying only on the screen side opposite the lesion, because of neglect.

### Gaps
- I found no evidence-based guidance on the timing or wording of audio prompts for post-stroke aphasia or cognitive impairment in motor-rehab games.
- I found no trial comparing voice vs text instructions for adherence.
