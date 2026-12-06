# Hackathon Grand-Prize Strategy: Pitch, Live Demo, Judging Psychology, Q&A (ReachMate, D-Robotics Hackathon 2026)

Research status note: web search and fetch hit a usage limit partway through (around 14:00 Shanghai time on 12-06; it resets at 14:20). Sources that were fully fetched: dev.to judging notes, YC Demo Day guide, ifeng (凤凰科技) China hackathon feature. Several others are cited from search-result snippets only and are marked "(snippet)". Anything without a source is under Inferences or Gaps.

## 1. What judges score, the first 30 seconds, and the story arc

### Takeaway
Judges rank you against the other teams they just saw, under time pressure, and look for reasons to trust you. A demo that visibly runs live is the strongest differentiator. The first 30 seconds should say plainly what ReachMate is and who it is for. Open with the product, not with market size or a long story about the problem.

### Cited Findings
- Judges compare projects against each other, not against an ideal. Rubric categories (technical difficulty, originality, design, impact, sponsor tech) push most scores into the middle, so winners pull ahead on things the rubric doesn't name. — [dev.to: What judges actually score](https://dev.to/kurbaitaev/what-judges-actually-score-notes-from-a-year-of-hackathon-judging-3p4l)
- "The biggest differentiator was whether the demo ran live." A working demo removes the doubt judges are trying to manage. — [dev.to](https://dev.to/kurbaitaev/what-judges-actually-score-notes-from-a-year-of-hackathon-judging-3p4l)
- "Ambition is not the signal. Judgment under a constraint is the signal." Judges reward good scope decisions. — [dev.to](https://dev.to/kurbaitaev/what-judges-actually-score-notes-from-a-year-of-hackathon-judging-3p4l)
- Judges score partly on whether they could explain the project to someone else: "Pick the sentence you want a judge to repeat to another judge an hour later." — [dev.to](https://dev.to/kurbaitaev/what-judges-actually-score-notes-from-a-year-of-hackathon-judging-3p4l)
- Open with a plain statement of what it is and who it serves. Teams that opened with market size, personal stories, or long problem setups lost ground. "Give the anchor first, then the story fits somewhere." — [dev.to](https://dev.to/kurbaitaev/what-judges-actually-score-notes-from-a-year-of-hackathon-judging-3p4l)
- Naming the first weakness you'd hit at scale raised scores. Being vague about what you built at the event versus what you reused "reads as hiding." — [dev.to](https://dev.to/kurbaitaev/what-judges-actually-score-notes-from-a-year-of-hackathon-judging-3p4l)
- Rehearse the opening 30 seconds out loud, "since that's where the score is largely set." — [dev.to](https://dev.to/kurbaitaev/what-judges-actually-score-notes-from-a-year-of-hackathon-judging-3p4l)
- YC: open with a plain, jargon-free description of what you do. Leaving the product description until late is "always a mistake." Keep the problem section short. Build the talk on 3-4 "vertebrae" (what we build and for whom, why it hasn't been done, why it's hard, why now), then restate them at the close. — [YC: A Guide to Demo Day Presentations](https://www.ycombinator.com/blog/guide-to-demo-day-pitches/)
- YC: use a bottom-up market estimate (price × number of customers), not a top-down TAM. Make sure listeners understand the business model by the end. — [YC Demo Day guide](https://www.ycombinator.com/blog/guide-to-demo-day-pitches/)
- Michael Seibel: if investors don't know what your company does, they can't fund you. A clear "what do you do" is the linchpin of the pitch. — [YC: How to Pitch Your Company (snippet)](https://www.ycombinator.com/blog/how-to-pitch-your-company/); [SaaStr (snippet)](https://www.saastr.com/how-to-pitch-your-seed-stage-startup-with-y-combinators-michael-seibel)
- Judges' backgrounds change what they weigh: CTO judges want the build to be real, investor judges look at market and business fundamentals. — [search snippet, "What Hackathon Judges Look For" / Reskilll](https://blogs.reskilll.com/what-hackathon-judges-look-for-complete-judging-criteria-breakdown-2026/) (secondary/vendor source)
- Don't dwell on the problems you hit during the event. It draws attention to weak points. — [Salesforce dev blog (snippet)](https://developer.salesforce.com/blogs/2014/07/deliver-winning-pitch-hackathons)
- China context: in Chinese AI hackathons, results "可能取决于产品好不好看，以及路演的人有没有感染力" (may depend on how good the product looks and how persuasive the presenter is). Scoring varies widely between judges. Investors weigh the person more than the project. Hardware and industrial tracks are seen as "harder to fake." The article's closing theme is "脱虚向实" (from virtual to real). — [凤凰网科技: PPT拿奖、大厂蹭量…](https://tech.ifeng.com/c/8yEAXVzsF6Z)
- ETHGlobal Taipei judge's advice (Chinese-language coverage): original ideas, think from the judge's side and interact with them, and ship a polished, clickable demo. — [數位時代 bnext (snippet)](https://www.bnext.com.tw/article/89002/ethglobal-taipei-2025-hackerthon)

### Inferences (applied to ReachMate, 5-minute pitch)
- Suggested opening line (under 15 seconds, CN first, EN subtitle): "ReachMate 是一个放在家里的机器人康复教练：机械臂把目标送到患者够得着的边缘，AI 实时看动作、调难度、语音鼓励。/ ReachMate is a robot-arm reach coach for stroke rehab at home: the arm places the target at the edge of the patient's reach, and on-board AI watches, adapts, and coaches." Then one human sentence about the problem: patients need many repetitions, and therapists can't be there for every one.
- The one sentence for judges to repeat: "The robot arm moves the target to wherever the patient is just able to reach."
- Proposed 5:00 timing:
  - 0:00-0:20 Anchor: what it is and who it's for, plus one problem fact
  - 0:20-0:50 Problem: repetition dose and therapist shortage, 1-2 numbers at most (sources still needed, see Gaps)
  - 0:50-2:50 Live demo with a judge in the chair. This is the core, about 2 minutes.
  - 2:50-3:30 How it works: one architecture slide (camera, NPU pose, adaptive difficulty, arm, voice, report). Say "everything runs on the RDK S100P, no cloud" as one sentence.
  - 3:30-4:10 Evidence and honesty: measured numbers from your own testing (latency, FPS, reach accuracy, number of trials), what you built at the event versus before it, and one limitation
  - 4:10-4:45 Path: who pays (rehab clinics / community health centers / home rental), the regulatory step, next pilot
  - 4:45-5:00 Close: restate the 3 vertebrae and the repeatable sentence, then "谢谢 / Thank you"
- This event is run by D-Robotics, so sponsor-tech use is almost certainly scored. Name the S100P NPU explicitly, with a measured number (pose FPS or latency on the NPU).
- Have one presenter (YC). A second teammate operates the demo and never speaks unless there's a failure.

### Gaps
- No official judging rubric for the D-Robotics Hackathon 2026 Shanghai turned up (the search found only the online RDK Challenge). Ask the organizers or check the event WeChat group for the scoring weights.
- Could not fetch the JetBrains 2026 "notes from the judging table" post (403) or any Zhihu/掘金 posts (rate limit).

## 2. Live hardware demo practices

### Takeaway
Run one complete path end to end, live, and rehearse it many times while deliberately hunting for the points where it breaks. Keep a short recorded video and screenshots ready, and decide in advance exactly how you'll hand off to them if something fails.

### Cited Findings
- "One complete path through the product beats four half-built paths." Demo what works and describe the rest in one sentence. — [dev.to](https://dev.to/kurbaitaev/what-judges-actually-score-notes-from-a-year-of-hackathon-judging-3p4l)
- Record a 60-second capture of the working flow as backup. Wi-Fi failed at most events the author judged. — [dev.to](https://dev.to/kurbaitaev/what-judges-actually-score-notes-from-a-year-of-hackathon-judging-3p4l)
- Record the backup video twice. Prepare seeded data, screenshots, and a short video. On failure, tell the judges you'll show a recording while you fix it, walk through the expected screens, and go back to live if it recovers. This "shows resilience," and judges understand that tech breaks. — [search summary of AngelHack / Reskilll / hackathon guides (snippet)](https://angelhack.com/blog/10-tips-to-help-you-rock-your-next-hackathon-demo/); [Reskilll demo tips (snippet)](https://blogs.reskilll.com/?p=433)
- Practice at least 3 times, and walk the live demo 5 times looking for the points where it breaks. Hardware fails in ways software doesn't, so keep your gear with you rather than leaving it unattended. Confirm the judging format (live/recorded/async) and the exact minutes. — [search summary incl. Dice hardware demo tips (snippet)](https://insights.dice.com/career-advice/five-crucial-hardware-demo-tips); [The New Stack: how to do a great hardware demo (not fetched)](https://thenewstack.io/how-to-do-a-great-hardware-demo/)
- Keep one screenshot of the running app as a fallback slide in case of a Wi-Fi failure. — [dev.to](https://dev.to/kurbaitaev/what-judges-actually-score-notes-from-a-year-of-hackathon-judging-3p4l)
- YC advises against videos inside the pitch deck. Treat video strictly as a fallback, not part of the plan. — [YC Demo Day guide](https://www.ycombinator.com/blog/guide-to-demo-day-pitches/)

### Inferences (demo choreography for a judge in the chair)
- **Demo mode switch:** a single launch flag or script (for example `--demo`) that fixes the session to about 6 reaches, caps arm speed and workspace to a pre-verified safe envelope, skips calibration prompts (or uses a 5-second calibration), plays voice lines at a known volume, and generates the session report at the end. Same build, same entry point, rehearsed at least 10 times on the actual table, chair, and lighting.
- **Choreography (about 2:00):**
  1. Operator has the system already running and the arm at its home pose before the presenter starts. Never boot on stage.
  2. Presenter invites a judge: "请您坐下，把手放在这里 / Please sit, rest your hand here." Point at a tape mark on the table and the chair position (tape the chair's feet in advance).
  3. Show the safety first, in one sentence while the judge sits: "机械臂速度限制在 X，随时按这个停止 / Arm speed capped at X; this button stops it." Hand the judge the stop button or show the e-stop. That turns the safety question into a demonstrated feature.
  4. Reach 1-2 easy, reach 3-4 the target moves farther (narrate "it saw you succeed, so it's raising the difficulty"), reach 5 deliberately short or compensating (ask the judge to lean the trunk), and the voice coach corrects it. That shows the AI doing something visible.
  5. End: the session report appears on screen (reaches, success rate, range, compensation flags). Say: "This is what the therapist sees tomorrow."
- **Pre-scripted recovery lines (memorize, CN and EN):**
  - Pose loss / camera: "光线变化让它丢了一帧，系统会暂停而不是乱动，这正是我们的安全设计 / It lost tracking, so it pauses rather than moving: that's the safety design." Then the operator re-centers.
  - Arm fault / link dropout (a known risk from the 12-06 status): "我们切到今天早上录的同一流程 / Switching to this morning's recording of the same flow." Play the 60-90 s video immediately, with no debugging on stage. Offer a hands-on session after the pitch.
  - Voice fails: the presenter reads the coach line aloud and keeps going.
- **Timebox:** if live isn't working within 20 seconds, switch to the video. Don't spend more than 20 seconds troubleshooting in front of judges.
- **Physical setup checklist:** fixed lighting (avoid a window behind the user), a power strip plus an independent power path for the arm, wired Ethernet or local hotspot rather than venue Wi-Fi (the SSH mux to 10.10.12.6 depends on the network), a spare USB cable, labeled cables, the system warm-started 10 minutes before, the arm at rest pose with brake behavior verified, and the backup video on a laptop and a phone.
- **Judge diversity:** rehearse with someone of a different height or arm length, and someone wearing long sleeves or dark clothing, since the volunteer judge is unknown.

### Gaps
- Couldn't retrieve The New Stack hardware demo article, the MLH hardware guide pitfalls page (redirected to guide.mlh.com; not refetched), or the PostHog "24 tips" page because of the rate limit.
- No primary source found for "how long a robot motion should take on stage." The timing above is inferred.

## 3. Slide design for technical + clinical credibility

### Takeaway
One idea per slide, very large text with few words, pictures over text, high contrast, important content at the top, and no complex graphs. Back credibility with measured numbers and an honest limitation, not jargon.

### Cited Findings
- YC: one main point per slide, about 7 words or fewer, very large fonts, important text at the top (people in the back can't see the bottom), high contrast, no complex or cumulative graphs, no videos. Read quotes aloud. Face the audience, trust the clicker, speak slower than feels natural, pause deliberately. — [YC Demo Day guide](https://www.ycombinator.com/blog/guide-to-demo-day-pitches/)
- Kawasaki 10/20/30: 10 slides, 20 minutes, no font smaller than 30 pt. Alternative rule: font size = half the age of the oldest audience member. — [guykawasaki.com: The 10/20/30 Rule](https://guykawasaki.com/the_102030_rule/); [Entrepreneur (snippet)](https://www.entrepreneur.com/article/192718)
- "Slide decks. They fill time. They do not persuade." Don't spend demo time on stack choices. — [dev.to](https://dev.to/kurbaitaev/what-judges-actually-score-notes-from-a-year-of-hackathon-judging-3p4l)
- Naming a limitation raised scores. Be explicit about what was built at the event versus reused. — [dev.to](https://dev.to/kurbaitaev/what-judges-actually-score-notes-from-a-year-of-hackathon-judging-3p4l)

### Inferences (proposed 7-slide deck for 5 minutes)
1. Title: ReachMate logo, one-line CN headline with EN subtitle, and a photo of the rig with a person.
2. Problem: one big number about repetition dose or therapist shortage (source it before using it, see Gaps) and one photo.
3. Live demo slide: just "LIVE DEMO / 现场演示" plus a screenshot fallback.
4. How it works: one left-to-right architecture diagram, 6 boxes max: RGB-D camera → pose on S100P NPU → reach analysis → adaptive difficulty → arm + voice → report. Mark "100% on-device" on it.
5. Evidence: 3 measured numbers in huge type (e.g., NPU pose FPS/latency, target placement accuracy in mm, number of reaches tested), each with "measured on 12-0X, n=…". Only use numbers you actually measured.
6. Safety and limitations: speed cap, workspace limit, e-stop, pause-on-tracking-loss; "not yet clinically validated; next step: pilot with a rehab department."
7. Close: the repeatable sentence, three vertebrae, team names, QR to repo/video.
- Bilingual slides: Chinese headline in large type at the top, English subtitle smaller (about 60% size) directly below, both within the 7-word spirit. Don't put two paragraphs in two languages. Numbers are language-neutral, so make them the visual hero.
- Keep a hidden appendix (after the close slide) for Q&A: detailed architecture, latency breakdown, safety design, business model math, regulatory path, competitor table.

### Gaps
- Nancy Duarte (Resonate / "what is" vs "what could be") material was not retrieved because of the rate limit.
- No source found on Chinese-audience slide preferences specifically.

## 4. Tough Q&A for health/robotics projects and strong answers

### Takeaway
Expect who-is-it-for, what-did-you-build-here, and what-breaks-first questions from any judge, plus safety, clinical evidence, regulation, business model, competition, and why-edge from a medtech panel. Prepare short, honest, specific answers, and keep appendix slides for the deeper ones.

### Cited Findings
- The three recurring judge questions are: Who is this for, specifically? What part did you build this weekend? What breaks first at scale? Have honest, specific answers ready. — [dev.to](https://dev.to/kurbaitaev/what-judges-actually-score-notes-from-a-year-of-hackathon-judging-3p4l)
- China regulatory context: domestic Class II devices are reviewed by provincial drug regulators, and Class III by NMPA. NMPA's 2025 high-end device measures call for classification guidelines for medical robots, including rehabilitation robots. A 2024 roadmap lists a "rehabilitation assessment and training system" as a Class II example. — [NMPA English site (snippet)](https://english.nmpa.gov.cn/2025-10/14/c_1132260.htm); [China Briefing: high-end devices 2025 (snippet)](https://www.china-strategy-for-advancing-high-end-medical-devices-in-2025.invalid) — see note; [RVO Dutch regulatory roadmap (snippet)](https://www.rvo.nl/sites/default/files/2022-06/Regulatory%20Roadmap%20-%20Dutch%20Medical%20Devices%20Products%20to%20the%20Chinese%20Market.pdf)
  - Note: the correct China Briefing URL is https://www.china-briefing.com/news/china-strategy-for-advancing-high-end-medical-devices-in-2025/ (snippet only).
- NMPA Announcement No. 24 (30 June 2026) on brain-computer interface classification: non-invasive BCI devices default to Class III, but those for stroke motor rehab without AI intent decoding can qualify for Class II. This is BCI-specific, and only an analogy for ReachMate. — [China Briefing: BCI classification (snippet)](https://www.china-briefing.com/news/china-medical-device-classification-brain-computer-interfaces/)
- Defensibility in China hackathons: "能用 AI、用软件做出来的东西，都没有壁垒" (anything built with AI and software alone has no moat). Domain expertise, user feedback, and real deployment are the moat. — [凤凰网科技](https://tech.ifeng.com/c/8yEAXVzsF6Z)

### Inferences (draft answers; verify facts before stating them)
- **Safety ("what if the arm hits the patient?"):** "Three layers: speed and force caps in the controller, a software workspace fence that keeps the arm away from the face and torso, and pause-on-tracking-loss. Plus a physical e-stop within the patient's reach. The arm places a target and then holds still. It never moves the patient's limb." Only claim what is actually implemented. The 12-06 status says no SDK preempt, so don't claim an instant software stop if it isn't there. Say "e-stop cuts motion" only if verified.
- **Clinical validation:** "Not yet. This is an engineering prototype. What we can show today is measurement accuracy and adaptive behavior. The next step is a feasibility study with a rehab department, measuring repetitions per session and adherence, then outcome measures such as Fugl-Meyer upper extremity (FMA-UE)." Don't overclaim efficacy.
- **Regulation:** "In China this would most likely be Class II as a rehabilitation training system, reviewed provincially. We'd first deploy as a clinic-supervised training aid and pursue registration with a manufacturing partner." Hedge with "likely" (no definitive classification found).
- **Why edge AI / why not a phone or cloud:** privacy (video of patients never leaves the device), latency (closed loop between pose and arm motion needs low, predictable latency), and reliability (works in homes and clinics without network). Back each with a number measured on the S100P.
- **Data privacy:** raw video stays on the device and only the session summary (joint angles, counts) is stored or exported. Mention China's Personal Information Protection Law (个人信息保护法) treats health data as sensitive personal information. This is from background knowledge and wasn't verified in this session, so keep it to one line.
- **Business model:** a bottom-up estimate (YC), e.g. price per clinic unit or monthly rental × number of target clinics or community health centers. Build the actual numbers from verified figures only.
- **Competition:** existing upper-limb rehab robots (exoskeleton or end-effector systems in hospitals) are expensive and need the patient attached to the device. ReachMate is a low-cost, non-contact coach that presents targets. Keep a 3-column comparison (cost, contact or not, home use) on an appendix slide. Specific competitor names and prices weren't researched (gap).
- **"What did you build here?":** have a precise split ready (e.g. "pose-to-arm loop, adaptive difficulty, voice, report built this week; base arm SDK and pose model are vendor/open-source"). The dev.to source says blurring this costs points.
- **"What breaks first?":** honest examples are occlusion and lighting for pose, arm link dropout, and calibration drift. Name the fix for each.
- **Q&A mechanics:** repeat or paraphrase the question (this also gives the bilingual audience time), answer in under 20 seconds, point to an appendix slide if it helps, and don't argue. "We don't know yet; here's how we'd find out" is a strong answer.

### Gaps
- The search for medtech pitch competition Q&A lists was blocked by the rate limit. The answers above are inferences, not sourced.
- Stroke epidemiology for China (prevalence, therapist ratio) and the evidence on repetition dose (e.g. Lang et al. on repetitions per session) were not retrieved. Get citable numbers before putting any on a slide.
- No retrieved source names specific Chinese upper-limb rehab robot competitors or prices.

## 5. Bilingual (Chinese/English) pitching in China events

### Takeaway
No direct sources were retrieved. The guidance below is inferred from the general rules (plain words, big text, slow delivery) and the event context.

### Cited Findings
- Speak slower than feels natural, pause deliberately, and avoid jargon and buzzwords. — [YC Demo Day guide](https://www.ycombinator.com/blog/guide-to-demo-day-pitches/)
- Chinese hackathon outcomes depend heavily on the presenter's 感染力 (persuasiveness) and how polished the product looks. — [凤凰网科技](https://tech.ifeng.com/c/8yEAXVzsF6Z)

### Inferences
- Pitch in the judges' majority language (likely Mandarin at a Shanghai D-Robotics event), with English subtitles on slides, and switch to English only for answers to English questions. If the strongest speaker isn't fluent in Mandarin, YC's "most persuasive speaker presents" rule suggests a Mandarin-fluent presenter with the English speaker handling technical Q&A in English, and a teammate briefly interpreting.
- Don't translate sentence by sentence live. It halves your content. Use slides for the second language instead.
- Fix the Chinese technical terms in advance and keep them consistent: 脑卒中/中风 (stroke), 上肢康复 (upper-limb rehab), 够物训练 (reach training), 姿态估计 (pose estimation), 端侧/边缘 AI (edge AI), 自适应难度 (adaptive difficulty), 康复治疗师 (rehab therapist), 急停 (e-stop), 二类医疗器械 (Class II device).
- The voice coach's language should match the judge in the chair. Have a Mandarin voice profile ready, with English as the alternative.

### Gaps
- No Zhihu or 掘金 posts on bilingual pitching were retrieved (rate limit). Worth a follow-up search after 14:20 if time allows.
