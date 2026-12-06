# Submission materials and on-site showcase for a grand-prize run (ReachMate, D-Robotics Hackathon 2026)

Research note: the web tools hit a usage limit after about 13 calls. Several planned fetches failed: the JetBrains 2026 judging article (HTTP 403), the Anthropic winner pages, the Devpost submission guide, and the booth-tips and AI-workflow searches. Points I could not source are listed under Gaps. The Inferences sections are recommendations built from the cited material plus the project context the coordinator gave. They are not sourced facts.

## What judges look for in hackathon repos, READMEs and technical write-ups

### Takeaway
Judges score against the published rubric, which is usually some mix of innovation, functionality, usability, impact and presentation. Write-ups should line up with those criteria so judges can find each one. The things that move scores most are a working end-to-end demo, a plain one-line statement of what the project is, a clear answer to "what did you build during the event", and naming a known weakness yourself. Polish, framework choice and team credentials matter little.

### Cited Findings
- Common criteria are innovation, functionality, usability, scalability, impact potential and overall presentation. Each event sets its own, and a write-up should map to the published criteria so judges can find what they are scoring. — [Devpost/DEV judging overview via search; Unstop](https://unstop.com/blog/how-to-judge-a-hackathon); [Okta devforum](https://devforum.okta.com/t/what-are-the-judging-criteria-for-the-hackathon/15842)
- Weights vary. One rubric gives technical 40%, idea 30%, design 20% and wow factor 10%. Others weight criteria equally, often on a 1–5 scale. — [Global Travel Hackathon criteria](https://github.com/Global-Travel-Hackathon/Evaluation-Criteria); [DiamondHacks criteria](https://github.com/annaowens/DiamondHacks21/blob/master/Judging%20Criteria.md)
- A Shanghai hardware hackathon series that D-Robotics backs as partner and jury (DIIS BUILD) scored projects on innovation, viability and commercial potential. This comes from a secondary LinkedIn source, and I could not confirm it is the same event or rubric. — [search result: LinkedIn profiles referencing DIIS BUILD](https://cn.linkedin.com/in/zheyiyang)
- From a judge's notes after a year of judging:
  - "A working demo, live, on the judge's screen or the team's laptop, beats a more ambitious project." Teams should cut scope until one path runs end to end, and cover unbuilt parts in one sentence.
  - The only slide the judge wanted was "one screenshot of the thing running." A 60-second screen recording is good insurance against bad wifi.
  - Open with a plain statement of what the product is. Rehearse the first 30 seconds: "that is where the score is set."
  - Narrow, well-built projects beat broad, unfinished ones, and judgment under constraints counts for more than ambition.
  - Judges asked: who is this for, specifically? What part did you build during the event? What breaks first? Naming a known weakness helped.
  - Polish beyond readability, framework choice, team size and credentials did not affect scores.
  - Pick a one-line identity that judges can repeat later.
  — [DEV: What judges actually score](https://dev.to/kurbaitaev/what-judges-actually-score-notes-from-a-year-of-hackathon-judging-3p4l)
- Judges care more about what you built and why you built it that way than about the project's future potential. Avoid a sales pitch. — [itechguides demo essentials (via search summary)](https://www.itechguides.com/hackathon-demo-essentials-show-the-project-explain-the-choices)
- Most demos run 2–5 minutes, with 3 minutes the most common, followed by Q&A. Rehearse, and keep a pre-recorded screencast as a backup in case the live demo fails. — [search summary of AngelHack/HackUpstate/2026 guides](https://angelhack.com/blog/10-tips-to-help-you-rock-your-next-hackathon-demo/); [HackUpstate](https://medium.com/@hackupstate/8-tips-to-a-successful-hackathon-demo-and-presentation-4d1ae83415ad)
- Declaring pre-event work is becoming standard. The Builder.io 2026 hackathon rules:
  - Require "original work or meaningful new development completed during the Hackathon."
  - Require disclosure of prior templates, libraries and third-party assets, plus what changed during the event.
  - Disqualify fabricated demonstrations.
  - Keep rankings provisional until originality is verified.
  - Encourage a public repo or a live deployment.
  — [Builder.io hackathon rules](https://www.builder.io/hackathon/rules)

### Inferences
- **README skeleton (top to bottom):**
  1. One-line identity, e.g. "ReachMate: an edge-AI robot arm that coaches stroke survivors through reach exercises, with all perception on the RDK S100 BPU."
  2. Hero GIF or 1 photo of the arm plus the patient view, then a link to a 60–90 s video.
  3. Problem and user: stroke rehab and who uses it.
  4. How it works: architecture diagram.
  5. Results table with numbers.
  6. "Built at the event" and pre-event declaration.
  7. AI-assisted development section.
  8. Reproduce: hardware list, setup, the one command that runs the demo, the one command that runs the ~150 tests.
  9. Limitations and safety.
  10. Repo map: src/, tests/, research/, ai_dev_log/.
  11. Team and credits.
- **Map each section to the organizer's three stated priorities:**
  - Event-time work: a dated changelog or git log summary.
  - RDK as core compute: show what runs on the BPU and CPU versus the host.
  - AI-assisted evidence: link ai_dev_log/.
  Put a small "Organizer criteria → where to find evidence" table near the top of the README.
- **Architecture diagram:** a single left-to-right flow.
  - Gemini 336L (RGB-D) → RDK S100. On the S100: YOLO11n-pose on BPU (2.6 ms), keypoint→3D lift, camera-to-arm transform (mesh ICP, 4 mm residual), reach-target logic and touch detection from joint efforts.
  - S100 → gRPC streamed servo commands → AIRBOT P7 → feedback UI.
  - Label each box with where it runs (BPU / S100 CPU / arm controller) and its latency budget. Color the BPU-resident parts to make "RDK as core compute" obvious.
- **Metrics table columns:** Metric | Value | How measured | Conditions. Candidate rows:
  - BPU inference latency (2.6 ms, from hrt_model_exec perf, thread_num=1)
  - End-to-end camera→arm-command latency
  - Pipeline FPS
  - Calibration residual (4 mm RMS from ICP; give point count)
  - Touch-detection precision/recall or a false-trigger rate over N trials
  - Unit test count and pass rate (~150)
  - BPU load % and SoC temperature during the demo (from hrut_somstatus)
  - Model size
  Only list numbers that were actually measured. Mark anything estimated as such.
- **Limitations:** put them in the README. Since judges reward naming a weakness, list real ones: the link dropouts noted in team memory, no SDK preemption, single-user calibration, and the fact that this is not a medical device. Show the mitigations next to each.

### Gaps
- I could not retrieve the D-Robotics Hackathon 2026 (Shanghai) official rubric or rules. The organizer's stated wants (event-time work, RDK as core compute, AI-assisted evidence) remain unverified by any source I found.
- The JetBrains judging article (blog.jetbrains.com, June 2026) and the Devpost submission guide (dev.to/jacklyn) could not be fetched.
- I found no sourced data on whether demo GIFs measurably improve scores. That advice is convention, not evidence.

## How to present AI-assisted development credibly

### Takeaway
No standard format exists. The closest precedents ask teams to say clearly which AI tools and models were used and where, to keep process evidence that judges can request, and to be ready to explain and defend the work themselves. Rubrics reward a purposeful human–agent workflow and penalize AI used without a clear purpose.

### Cited Findings
- The Builder.io 2026 rules reward a considered people-and-agent workflow and penalize AI added without a clear purpose. That is a judging criterion, not a disclosure rule. — [Builder.io hackathon rules](https://www.builder.io/hackathon/rules)
- COMAP's contest AI policy requires teams to state clearly that they used LLMs or other AI tools, including which model. — [COMAP Contest AI Policy](https://www.contest.comap.com/undergraduate/contests/mcm/flyer/Contest_AI_Policy.pdf)
- The WSU competition policy says failure to disclose AI use can be penalized, up to disqualification. It also expects teams to explain and defend their work during judging. — [WSU AI use policy](https://s3.wp.wsu.edu/uploads/sites/2334/2026/02/AI-use-for-students-at-WSU-BPC.pdf)
- The Rookies' disclosure model lets judges ask for process work or breakdowns when AI use is unclear. This is a precedent for keeping logs on hand. — [The Rookies: disclosing AI use](https://help.therookies.co/rookie-awards/how-to-disclose-ai-use-in-your-entries/)
- The TMLS Agentic Hackathon (2025) explicitly allowed AI coding tools such as Cursor and Claude Code. — [search summary; TMLS rules doc](https://docs.google.com/document/d/1wJUhSxWIO3TMMlGtRG5HZXBYXRhQD0Am/export?format=pdf)
- Anthropic and Cerebral Valley run "Built with Opus" Claude Code hackathons: 500 selected builders, one week, judged by Claude team members. Reported winners include non-developers such as a doctor, a carpenter and a teacher, which suggests domain problem fit carried weight. — [Claude blog: Opus 4.6 winners](https://claude.com/blog/meet-the-winners-of-our-built-with-opus-4-6-claude-code-hackathon); [EdTech Innovation Hub on Opus 4.7 winners](https://www.edtechinnovationhub.com/news/a-doctor-a-carpenter-and-a-teacher-win-anthropics-global-opus-47-hackathon)

### Inferences
- **What tends to impress:**
  - A short README section titled "How we built this with an AI coding assistant" that names the tool and model, says what the AI did and what humans decided, and links ai_dev_log/.
  - Two or three concrete case studies, each a short narrative of problem → prompt/approach → AI output → human verification on hardware → result. Good candidates: mesh-ICP calibration, effort-based touch detection, gRPC streaming control.
  - Evidence that AI output was checked: the ~150 tests, hardware-in-the-loop runs, and a bug the AI introduced that tests or a human caught.
  - Timestamps showing the work happened during the event.
- **What looks bad:**
  - Unverifiable productivity claims, such as "10x faster" with no baseline.
  - Raw prompt dumps with no curation.
  - Implying the AI "built it" with no human engineering judgment.
  - Logs that contain personal data or secrets.
  - Team members who can't explain AI-written code during Q&A, which is the WSU "explain and defend" risk.
- **Metrics that are defensible if counted honestly:**
  - Number of logged sessions
  - Commits or lines in event-window files
  - Tests written
  - Number of hardware bugs diagnosed with AI help
  - Time from SDK unknown to first streamed motion
  Present them as counts, not multipliers.
- **Rehearse for Q&A:** each presenter should be able to explain the calibration math and the safety logic without notes.
- **Privacy:** the team memory rule for ai_dev_log/ ("complex event work only, nothing personal") fits the disclosure precedents. Keep it curated.

### Gaps
- I found no published D-Robotics guidance on what form the "evidence of AI-assisted development" should take.
- The searches on how winning teams presented AI pair-programming logs were blocked by the tool limit, so I have no sourced examples of the presentation format.
- I found no rubric that requires submitting prompt logs.

## Edge-AI benchmark presentation and RDK measurement tools

### Takeaway
Use `hrt_model_exec perf` for model latency and FPS: thread_num=1 for latency, more than 2 threads for throughput. Run `hrut_somstatus` alongside it to show BPU load, BPU and CPU frequency, and temperature. Report each number with how it was measured and under what conditions.

### Cited Findings
- `sudo hrut_somstatus` reports:
  - temperature, e.g. `CPU : 61.3 (C)`
  - per-core CPU frequency (min/cur/max)
  - per-BPU status (bpu0/bpu1: min/cur/max and `ratio`, the BPU load ratio during operation)
  The page gives no units or scale for `ratio`. The example output is from an unnamed board, and the page is moving to the new Resource Center (archive date June 10, 2026). — [D-Robotics RDK cmd: hrut_somstatus](https://d-robotics.github.io/rdk_doc/en/Appendix/rdk-command-manual/cmd_hrut_somstatus); [Resource Center](https://d-robotics.github.io/rdk_doc_center/en/)
- `hrt_model_exec perf --model_file=xxx.bin`:
  - Default 200 frames, or set `--frame_count` / `--perf_time`. `--thread_num` takes 1–8 on X5 docs; the S100/OE docs give 1–32.
  - Prints max/min/average latency every 200 frames, then a summary of thread count, frames, total time, average latency and FPS.
  - `--profile_path` writes profiler.log and profiler.csv, which include `BPU_inference_time_cost` per frame, model_latency and task_latency.
  - Use thread_num=1 for accurate latency. For throughput, use more threads than BPU cores (more than 2): per-frame latency rises but FPS increases.
  - Watch BPU occupancy with `hrut_somstatus -n 10000 -d 1` during multi-thread perf.
  — [D-Robotics OE X5 docs: hrt_model_exec](https://developer.d-robotics.cc/oe_x5_doc/en/runtime/source/tool_introduction/hrt_model_exec.html); [Horizon OE: hrt_model_exec](https://doc.oe.horizon.auto/3.0.31/en/guide/ucp/runtime/tool_introduction/hrt_model_exec.html)
- `hrt_ucp_monitor -e bpu` shows live BPU utilization on the UCP (J6-class) toolchain. I could not confirm it applies to the S100. — [Horizon OE: hrt_ucp_monitor](https://doc.oe.horizon.auto/3.5.0/en/guide/ucp/ucp_tools/ucp_monitor.html)
- The RDK S100 is marketed with 80 TOPS of compute. — [KrASIA on D-Robotics S100 kit](https://kr-asia.com/as-robots-get-smarter-d-robotics-ships-an-soc-kit-to-close-the-loop); [TechEdt](https://www.techedt.com/d-robotics-launches-world-first-soc-kit-to-bring-robots-closer-to-human-like-intelligence)
- S100 frequency and governor management is documented separately. Record the governor and frequency setting when benchmarking. — [RDK S frequency management](https://d-robotics.github.io/rdk_doc/en/rdk_s/System_configuration/frequency_management)

### Inferences
- **Benchmark commands to run on the board before the deadline** (save the raw output under research/ or benchmarks/):
  1. `hrt_model_exec perf --model_file=<yolo11n_pose>.bin --thread_num=1 --frame_count=1000` → latency
  2. The same with `--thread_num=4` → max FPS
  3. `sudo hrut_somstatus -n 60 -d 1` during the live demo → BPU ratio and temperature
  4. App-level timestamps for camera frame → keypoints → arm command → end-to-end latency
  5. `top` or `htop` CPU %
- **Comparison to consider:** the same model on the S100 CPU (e.g. ONNX Runtime) versus the BPU, if time permits. A "BPU vs CPU: N× faster" bar chart is the strongest single argument for "RDK as core compute". Only include it if it is actually measured.
- **Slide or README chart:** one bar or table showing the end-to-end latency budget split by stage (capture, BPU inference 2.6 ms, post-process, 3D lift, control loop). That shows the BPU stage is a small slice and that compute headroom remains.
- The 2.6 ms figure should state the input resolution, the quantization (int8), whether it is BPU-only time or includes pre/post-processing, and thread_num.

### Gaps
- I found no official D-Robotics benchmark slide template, and no published S100 YOLO11n-pose reference number to compare against.
- I could not verify power-measurement tooling for the S100 (no on-board power command found). An external USB-C or DC power meter is the fallback, and that is unsourced.
- I did not verify whether the S100's hrt_model_exec thread_num limit is 8 or 32.

## Booth and showcase setup

### Takeaway
Expo-style judging gives a team only about 3–4 minutes per judge. Teams should lead with the live working demo and a one-sentence identity, keep a recorded backup ready, and invite judges to try the robot hands-on.

### Cited Findings
- The MLH science-fair format seats each team at a table, and judges visit in turn. The guide recommends about 3 judges and 3 minutes per project. Newer MLH guidance favors 2-minute demo videos, about 4 minutes of judge time per project, and stack ranking to normalize scores across judges. — [MLH Judging Plan](https://guide.mlh.io/general-information/judging-and-submissions/judging-plan); [MLH draft judging plan](https://guide.mlh.io/general-information/judging-and-submissions/draft-up-a-judging-plan)
- Show one flow, and cut features if the demo runs long. Rehearse it, and keep a pre-recorded screencast as a fallback. — [AngelHack demo tips](https://angelhack.com/blog/10-tips-to-help-you-rock-your-next-hackathon-demo/); [HackUpstate](https://medium.com/@hackupstate/8-tips-to-a-successful-hackathon-demo-and-presentation-4d1ae83415ad)
- A 60-second recording is insurance, and one screenshot of the running product beats a slide deck. — [DEV: What judges actually score](https://dev.to/kurbaitaev/what-judges-actually-score-notes-from-a-year-of-hackathon-judging-3p4l)

### Inferences
- **Layout:**
  - Arm at the front of the table with a marked patient chair or stand zone.
  - Monitor 1 (patient view): reach targets and the score.
  - Monitor 2 (engineer view): live skeleton overlay, BPU latency and FPS, a live hrut_somstatus readout (BPU %, temperature), arm state and calibration residual.
  - A laptop looping the backup video.
- **Signage:**
  - A large header with the one-line identity plus "Runs on RDK S100 BPU · 2.6 ms pose inference".
  - A "Built during the event with an AI coding assistant — see ai_dev_log" sign with a QR code to the repo.
  - Safety signage: a marked keep-out zone, a visible e-stop or "arm braked" state, and "one person in the reach zone".
- **One-page handout or QR:**
  - Problem → solution → architecture thumbnail → metrics table → what was built during the event → AI-assisted development summary → limitations → team.
  - Bilingual (Chinese/English), given the Shanghai venue.
- **Getting judges to try it:** offer a 30-second "try one reach" with a pre-calibrated setup. A judge touching the target and seeing the effort-based touch registered is the "wow" moment. Have a teammate operate the e-stop at all times.
- **Rehearse:**
  - A 30-second opener, a 3-minute full demo, and answers to "what did you build here", "why the BPU", "what breaks first" and "how did you verify the AI's code".
  - Have a recovery script ready for link dropout: switch to the video and keep narrating.

### Gaps
- The searches for robotics-specific booth tips (safety signage norms, judge-interaction tactics at hardware expos) were blocked by the tool limit. No sourced robotics-booth guidance was collected.
- I could not determine the D-Robotics event's actual showcase format (expo table, stage pitch or both) or its time per team.
