# Winning 1-3 Minute Hackathon Demo Video for ReachMate (fast production, Mac + RDK S100P)

Research status (2026-12-06): the web search and fetch quota ran out partway through. Web sources were collected for structure, length, Devpost guidance, ffmpeg capture devices, loudnorm, edge-tts, Pixabay license, and YC video norms. Every ffmpeg recipe in the next sections was **run successfully on this Mac** (Homebrew ffmpeg 8.1.2) against synthetic clips in the scratchpad; those are labeled "verified locally". Practitioner advice with no fetched source is labeled as such and kept out of the Cited Findings.

**Critical local finding:** the Mac's ffmpeg (`/opt/homebrew/bin/ffmpeg` 8.1.2) is built **without libass and without freetype**. `ffmpeg -h filter=subtitles` returns "Unknown filter 'subtitles'", and `drawtext` is missing too. The usual one-liner `-vf subtitles=x.srt` **will fail**. Use one of the workarounds in Q3: CapCut/剪映 auto-captions, PNG overlay (verified), soft mov_text track (verified), or the board's apt ffmpeg if it has libass (unverified).

---

## Q1. What structure and length win? (hook, problem, live proof, how it works, impact, CTA)

### Takeaway
Aim for about 2:00, and never go over the event cap. Say what it does in the first ~5 s, show the problem in ≤20 s, then spend about half the video on real, working proof (robot plus live UI), followed by a short "how it works" (edge AI on the RDK S100P), impact/numbers, and a one-line ask. Judges reward a working demo and clear explanation, not production polish.

### Cited Findings
- Devpost: open by explaining what the app does "within the first few seconds", and if the video is for a specific hackathon, say how it fits the theme. Treat the opening "as you would a movie trailer or TV ad", then show how it works. — [Devpost Help: video best practices](https://help.devpost.com/article/84-video-making-best-practices)
- Devpost: use a screencast with narration. Flashy marketing videos "don't help others understand and evaluate your app". Script, rehearse, edit out the messy parts, do multiple takes, and **upload early**, because YouTube/Vimeo/Youku processing can take minutes to hours. — [Devpost Help](https://help.devpost.com/article/84-video-making-best-practices)
- AI Tinkerers hackathon guide: aim for 2-3 min (max 2-4). About 30 s overview, then 1-2 min showing 3-5 key features of the working demo, tech highlights/sponsor tools, who did what, and optional next steps. Production polish does not affect judging. Show the working project, not slides. — [AI Tinkerers Video Production Guide](https://aitinkerers.org/docs/public/video_production_guide.md?markdown=1)
- Typical split from one hackathon guide: problem 15-20 s, solution working 60-75 s, impact/future 15-20 s. — [DEV Community: tips to win FutureStack GenAI hackathon](https://dev.to/ajeetraina/top-5-tips-to-win-the-futurestack-genai-hackathon-2pgg) (via search snippet)
- Common flow: Problem → Solution → Live Demo → Impact → Ask. One guide claims the demo is about half of the result. — [Reskilll: Hackathon demo tips 2026](https://blogs.reskilll.com/hackathon-demo-presentation-tips-pitch-3-minutes-win-2026/) (via search snippet)
- YC: the application video is a 1-minute founders-only video and explicitly *not* a product demo. Demo Day talks are now so short they rarely include much demo. The "launch video ≤60 s" norm comes from a marketing blog, not YC policy. — [YC: The Application Video](https://www.ycombinator.com/video/); [Paul Graham: How to Present to Investors](https://paulgraham.com/investors.html); [Flowjam (commercial blog)](https://www.flowjam.com/blog/yc-style-launch-video-demo-day-ready-2026)
- You win or lose the audience in the first 60 s. — [Medium/Startup Grind: YC Demo Day takeaways](https://medium.com/startup-grind/takeaways-from-ycs-demo-day-pitches-from-an-alumni-turned-investor-292af1c03540) (via search snippet)

### Inferences — ReachMate storyboard (target 2:00; a 1:30 cut drops scenes marked *)
Layout rule: when real-world footage is full-screen, put the screen-capture PiP **top-right**. Keep the bottom 20% clear for bilingual subtitles. The local test showed a bottom-right PiP collides with subtitles.

| Time | Scene | Visual | Voice / on-screen text (ZH first, EN second) |
|---|---|---|---|
| 0:00-0:05 | **Hook** | Tight phone shot: hand reaches to a target, robot arm moves the target, UI shows green "✓ 达成 / Reached" | "ReachMate：会动的康复教练。/ A robot that coaches stroke survivors to reach further." Title card overlay with team name |
| 0:05-0:20 | **Problem** | 2-3 stills/B-roll: rehab clinic or hand on table, simple text cards with numbers (cite source on card) | "中风后上肢康复需要大量重复练习，但治疗师时间有限。/ Recovery needs thousands of reps; therapists can't be there for all of them." |
| 0:20-0:30 | **Solution in one sentence** | Wide shot of full setup: RDK S100P, RGB-D camera, arm, screen | "边缘AI + 深度相机 + 机械臂，实时测量、实时引导。/ Edge AI, depth camera, and a robot arm: measure and guide every reach in real time." |
| 0:30-1:15 | **Live proof (core, ≥45 s, real-time)** | Split or PiP: phone shot of person + arm, plus screen capture of 3D skeleton/reach envelope. Badge "实时 1× / Real-time". Show: (a) skeleton tracking, (b) arm places target at edge of reach envelope, (c) voice coach prompt audible, (d) rep counter increments, (e) adaptive step: target moves further after success | Let the **real voice-coach audio** play here and subtitle it. Minimal narration. |
| 1:15-1:35 | **How it works** | Simple 3-box diagram (camera → pose/depth on BPU → planner → arm + voice), then cut back to UI with latency overlay | "全部在RDK S100P本地运行，无需联网，保护隐私。/ Everything runs on-device on the RDK S100P: no cloud, private by default." Show measured numbers (Q5) |
| 1:35-1:50 | *Session summary / impact | Screen: session stats (reps, success rate, max reach distance, trend) | "每次训练自动记录，可量化进步。/ Every session is measured, so progress is visible." |
| 1:50-2:00 | **Close / CTA** | Team shot by robot, logo, repo/QR | "ReachMate — 每一次伸手都算数。/ Every reach counts." Team name, members, GitHub |

Second-by-second rules: a new visual every 3-6 s in the problem/how-it-works sections. Hold the live-proof shots longer (8-15 s) so judges trust they are unedited.

### Gaps
- Could not fetch Devpost winner-gallery analyses or Product Hunt video-length guidance (quota). The 2:00 target comes from the AI Tinkerers and DEV sources above.
- No sourced stroke-rehab statistics were gathered here. Any problem-slide numbers need their own citation (e.g., from the clinical research notes in this folder).
- The specific event's video length cap and format rules are unknown. **Check the submission page first.**

---

## Q2. Fast production workflow: shot list, recording setup, screen capture on the board, sync with the phone

### Takeaway
Record 3 synchronized sources (phone wide, phone/second phone close-up, board screen capture), start each take with a visible and audible clap, and do 3 takes of the full live-proof sequence. Then edit in CapCut/剪映 (fastest, with auto bilingual captions) or with ffmpeg recipes. Budget: 45 min shoot, 90 min edit, 30 min captions/music/export, 30 min buffer for upload.

### Cited Findings
- x11grab syntax: `-f x11grab -framerate 25 -video_size cif -i :0.0+10,20`. `draw_mouse 0` hides the pointer. `video_size` defaults to the full desktop. — [FFmpeg Devices doc](https://ffmpeg.org/ffmpeg-devices.html)
- kmsgrab (for a Wayland/console or HDMI-only UI) needs DRM master or CAP_SYS_ADMIN: `ffmpeg -f kmsgrab -i - -vf 'hwdownload,format=bgr0' output.mp4`. — [FFmpeg Devices doc](https://ffmpeg.org/ffmpeg-devices.html)
- macOS avfoundation: list devices with `ffmpeg -f avfoundation -list_devices true -i ""`, then capture with `-framerate 30 -capture_cursor 1 -i "<screen_idx>:none"`. Use the index from the list. — [FFmpeg Devices doc](https://ffmpeg.org/ffmpeg-devices.html)
- Mac QuickTime screen recording works (choose mic, "Show Mouse Clicks"). For phone footage, shoot landscape on a stand, avoid glare and shadows, and close distracting apps. Phone mics far from the speaker sound bad. — [AI Tinkerers guide](https://aitinkerers.org/docs/public/video_production_guide.md?markdown=1)

### Inferences (practitioner workflow; commands adapted from the doc syntax above)
**Shot list (tick off on set):**
1. A-cam wide (phone on tripod, landscape, 1080p30 or 4K30, locked exposure/focus by long-press AE/AF lock): whole rig, person seated, screen visible.
2. B-cam close (second phone or a re-take): hand + target + arm end-effector. This is the hook shot.
3. Screen capture of the board UI (3D skeleton, envelope, counters), clean, no terminal.
4. Inserts/B-roll: RDK S100P board close-up (LEDs), RGB-D camera, the arm homing, the speaker during a voice prompt, the team.
5. Clean audio: voice-coach prompts recorded via line/capture where possible.
6. Title/diagram cards made in Keynote, exported as 1920×1080 PNG.
7. Safety shot: arm moving slowly near the user with a hand on the e-stop (judges in health care watch for safety).

**Board screen capture (Ubuntu aarch64, X11 session), run over ssh:**
```bash
# on the board; DISPLAY must point at the UI's X server
DISPLAY=:0 ffmpeg -f x11grab -framerate 30 -video_size 1920x1080 -draw_mouse 0 -i :0.0 \
  -c:v libx264 -preset ultrafast -crf 18 -pix_fmt yuv420p ui_take1.mkv
# ultrafast keeps CPU free for the perception pipeline; write .mkv so a killed recording stays readable
```
- If the board's UI runs under Wayland or directly on DRM, x11grab won't see it. Try kmsgrab (root) or capture HDMI out with a USB capture dongle on the Mac (QuickTime → New Movie Recording → choose the dongle).
- Fallback: run the UI in a browser/VNC on the Mac and record the Mac screen (QuickTime ⌘⇧5, or avfoundation). Display latency through VNC may lag, so label it, or prefer native capture.
- **Check that recording does not slow the pipeline.** Watch the FPS/latency counter with and without recording. If it drops, record from the Mac via HDMI capture instead.

**Sync (clap method):** start all recorders, then one person claps once in view of the camera **and** with the board UI visible (or presses a key that flashes the UI, e.g., a "SYNC" banner). In the editor, align the audio spike or flash frame. For ffmpeg, find offsets by eye (frame-step in QuickTime) and trim with `-ss`. Keep takes under 3 min to avoid drift from phone variable frame rate. Convert phone VFR to CFR on import: `-r 30` (recipe below).

**Takes:** 3 full takes of the live-proof sequence. Keep the best real-time take uncut for 30-45 s. Use one sped-up take only for the "session progress" montage.

### Gaps
- Whether the RDK S100P image runs X11 vs Wayland and whether its apt ffmpeg has libx264/libass was not checked (board not queried, per ask-before-acting). Run `echo $XDG_SESSION_TYPE; ffmpeg -hide_banner -buildconf | grep -E 'x264|libass'` on the board.
- OBS on aarch64 Ubuntu was not researched (quota). It is likely heavier than ffmpeg on the board.

---

## Q3. ffmpeg recipes (PiP, speed-up, cuts, subtitles, loudness, export) — all verified locally

### Takeaway
On this Mac, every recipe below ran without error on ffmpeg 8.1.2. Burned-in subtitles must use the PNG-overlay method or CapCut, because the `subtitles` and `drawtext` filters are not compiled in.

### Cited Findings
- Two-pass loudnorm: pass 1 measures with `print_format=json` to `-f null -`. Pass 2 passes `measured_I/TP/LRA/thresh/offset` with `linear=true`. Linear mode only applies if gain fits under the TP ceiling. `-c:v copy` avoids a video re-encode. `ffmpeg-normalize` automates this. — [DEV: two-pass loudnorm](https://dev.to/masonwritescode/two-pass-loudness-normalization-with-ffmpeg-loudnorm-the-right-way-1nm3); [FFmpeg-devel: double-pass example](https://lists.ffmpeg.org/pipermail/ffmpeg-devel/2018-August/233372.html)
- Local verification: the single-pass loudnorm below measured Output Integrated **-16.0 LUFS** on the test file (this machine, 2026-12-06).

### Inferences — copy-paste recipes (verified locally, Homebrew ffmpeg 8.1.2)
```bash
# 0) Normalize phone clip to constant 30 fps, 1080p (phones record VFR)
ffmpeg -i phone.mov -vf "scale=1920:-2,fps=30" -c:v libx264 -crf 18 -preset medium -pix_fmt yuv420p -c:a aac -ar 48000 cam.mp4

# 1) Trim (accurate, re-encode)
ffmpeg -ss 12.5 -to 47.0 -i cam.mp4 -c:v libx264 -crf 20 -c:a aac cut.mp4

# 2) Picture-in-picture: camera full, UI small top-right (keeps subtitle band free)
ffmpeg -i cam.mp4 -i ui.mp4 -filter_complex \
 "[1:v]scale=640:-2[pip];[0:v][pip]overlay=W-w-24:24:shortest=1" \
 -map 0:a -c:v libx264 -crf 20 -preset medium -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart pip.mp4
#   (tested bottom-right variant: overlay=W-w-24:H-h-24 — collides with subtitles)

# 3) Side-by-side 50/50 on 1080p canvas (good for "robot + skeleton" proof)
ffmpeg -i cam.mp4 -i ui.mp4 -filter_complex \
 "[0:v]scale=960:540[a];[1:v]scale=960:540[b];[a][b]hstack,pad=1920:1080:0:270" -map 0:a? sbs.mp4

# 4) Speed-up 4x, silent (then label "4× 加速 / 4× speed")
ffmpeg -i take.mp4 -vf "setpts=PTS/4" -r 30 -an fast4x.mp4
# 1.5x keeping audio (atempo accepts 0.5–2.0 per instance; chain for more)
ffmpeg -i take.mp4 -filter_complex "[0:v]setpts=PTS/1.5[v];[0:a]atempo=1.5[a]" -map "[v]" -map "[a]" f15.mp4

# 5) Soft bilingual subtitle track (player-toggleable; NOT visible if judges' player ignores it)
ffmpeg -i final.mp4 -i zh_en.srt -map 0 -map 1 -c copy -c:s mov_text -metadata:s:s:0 language=chi soft.mp4

# 6) Loudness: single pass (good enough), or two-pass per Cited Findings
ffmpeg -i final.mp4 -c:v copy -af loudnorm=I=-16:TP=-1.5:LRA=11 -ar 48000 -c:a aac -b:a 192k final_ln.mp4

# 7) Final export (universal H.264 1080p30)
ffmpeg -i edit.mp4 -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -r 30 \
  -c:a aac -b:a 192k -ar 48000 -movflags +faststart ReachMate_demo_1080p.mp4
# fast alternative on Apple Silicon: -c:v h264_videotoolbox -b:v 12M
```

**Burn-in bilingual subtitles without libass (verified, output frame visually checked):** render each subtitle line as a transparent PNG with Pillow (CJK font `/System/Library/Fonts/Hiragino Sans GB.ttc` or `STHeiti Medium.ttc`), then overlay with a time window.
```python
# mksub.py  — run: uv run --with pillow python -I mksub.py "中文" "English" s1.png
import sys
from PIL import Image, ImageDraw, ImageFont
zh, en, out = sys.argv[1], sys.argv[2], sys.argv[3]
W, H = 1920, 200
img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
fz = ImageFont.truetype("/System/Library/Fonts/Hiragino Sans GB.ttc", 56)
fe = ImageFont.truetype("/System/Library/Fonts/Hiragino Sans GB.ttc", 38)
for text, font, y in ((zh, fz, 30), (en, fe, 110)):
    w = d.textlength(text, font=font)
    d.text(((W - w) / 2, y), text, font=font, fill="white", stroke_width=4, stroke_fill="black")
img.save(out)
```
```bash
ffmpeg -i pip.mp4 -i s1.png -i s2.png -filter_complex \
 "[0:v][1:v]overlay=0:H-h-40:enable='between(t,0.5,3)'[v1];[v1][2:v]overlay=0:H-h-40:enable='between(t,3,6.5)'" \
 -c:v libx264 -crf 20 -pix_fmt yuv420p -c:a copy burned.mp4
```
For more than about 15 lines, CapCut/剪映 is faster. Alternatively, `brew install` an ffmpeg build with libass (e.g., the homebrew-ffmpeg tap with `--with-libass`, unverified) and use `-vf "subtitles=zh_en.srt:force_style='FontName=PingFang SC,FontSize=22,Outline=2'"`.

### Gaps
- The `subtitles`/`force_style` syntax above is from working knowledge. The ffmpeg docs page could not be fetched and the filter is absent locally, so it is untested.
- The ffmpeg trac wiki (H.264 encode guide, desktop capture) blocked automated fetches (Anubis). CRF 18-23 / `+faststart` / `yuv420p` advice is standard but not cited here.

---

## Q4. Bilingual subtitles and voiceover (own voice vs TTS)

### Takeaway
Use your own voice in English or Chinese (whoever is clearer), keep sentences short, and burn in two-line subtitles: **Chinese on top (larger), English below (smaller)**, since the judges are Chinese. If no one can record clean narration, use edge-tts (natural, but needs internet) or macOS `say -v Tingting` (offline, robotic). Do not mix TTS narration with the product's own TTS voice coach, because judges will not be able to tell the product's voice from the narrator. Pick a clearly different voice/gender for narration.

### Cited Findings
- edge-tts: install `uv tool install edge-tts` or run `uvx edge-tts`. `edge-tts --text "..." --write-media out.mp3 --write-subtitles out.srt`, with `--voice`, `--list-voices`, and `--rate=-10%` (negative values need `=`). No custom SSML. Uses Microsoft Edge's "online text-to-speech service", so it is not offline. Repo ships GPL-3.0 files. — [edge-tts GitHub](https://github.com/rany2/edge-tts)
- edge-tts writes an SRT alongside the audio (`--write-subtitles`), which gives timings for free. — [edge-tts GitHub](https://github.com/rany2/edge-tts)
- Local check (this Mac, `say -v '?'`): installed zh_CN voices are **Tingting**, plus Eddy, Flo, Grandma, Grandpa, Reed, Rocko, Sandy, Shelley (Chinese (China mainland)). zh_TW: Meijia. zh_HK: Sinji. `say -v Tingting -o vo_zh.aiff "..."` worked and was converted to WAV with ffmpeg. (verified locally)

### Inferences
- edge-tts Chinese voice names (e.g., `zh-CN-XiaoxiaoNeural`, `zh-CN-YunxiNeural`) were not confirmed from the page. Run `uvx edge-tts --list-voices | grep zh-CN`. Check the board/Mac's network access (the Shanghai venue may block Microsoft endpoints; unknown).
- Subtitle style: Chinese about 52-56 px, English about 36-40 px on 1080p, white with 3-4 px black stroke, bottom margin about 40 px, max about 16 Chinese characters / 42 English characters per line, and on screen ≥1.5 s. Translate meaning, not word-for-word. Keep technical terms consistent (可达范围 = reach envelope, 机械臂 = robot arm, 边缘AI = edge AI, 地平线 RDK S100P).
- CapCut/剪映 flow (practitioner knowledge, not fetched): Text → 智能字幕/识别字幕 auto-transcribes, then a bilingual/translate option produces a second-language line. **Proofread every line.** Medical terms and "RDK" are commonly misrecognized. Some auto-caption/translation features may require login or a paid tier in 2026 (unverified).
- iMovie cannot import SRT. It is fine for cuts and PiP ("Picture in Picture" overlay mode) but slow for bilingual captions.
- Own-voice tips: record narration separately on the phone 15-20 cm from the mouth in a quiet, soft-furnished room (closet or car). Record each paragraph 2× and pick the best.

### Gaps
- Could not fetch 剪映/CapCut 2026 docs (quota) to confirm bilingual-caption menu names and paywall status.
- edge-tts terms of use for Microsoft's service in a public submission are unclear (the page does not describe them).

---

## Q5. Music: royalty-free sources and what to avoid

### Takeaway
Use quiet, instrumental, no-attribution music (e.g., Pixabay Music) mixed about 18-24 dB under the voice, and **mute music during voice-coach prompts** so judges hear the product. Avoid any commercial/pop song, anything "found on YouTube", and tracks with vocals.

### Cited Findings
- Pixabay Content License: free use including modification, no attribution required. Prohibited: standalone redistribution, use as a trademark, misleading/illegal uses, and commercial use of content with recognisable brands. It notes music may carry additional IP rights that you are responsible for checking. The page says nothing about Content ID claims. — [Pixabay License Summary](https://pixabay.com/service/license-summary/)

### Inferences
- Other common sources (not fetched this session, verify the license on the track page): YouTube Audio Library (check per-track attribution flags), Kevin MacLeod/incompetech (CC BY, requires a credit line), Free Music Archive (per-track CC; avoid NC if commercial), and macOS GarageBand loops (Apple's license generally permits use of loops in your own compositions).
- Put a credit line in the end card or video description if the license asks for one.
- Chinese platform uploads (Bilibili/优酷) can auto-flag music. If uploading there, prefer self-made GarageBand music or no music.
- Mix: duck music to about -30 LUFS under voice, fade in/out 1 s, then run final loudnorm to about -16 LUFS integrated / -1.5 dBTP (recipe 6).

### Gaps
- YouTube Audio Library and incompetech license pages could not be fetched (quota). Treat the above as unverified.

---

## Q6. Showing real numbers on screen and honest labeling

### Takeaway
Show numbers the system actually measured, live in the UI or captured from logs: end-to-end latency (camera frame → skeleton on screen), FPS, reps, success rate, and max reach distance. Label every non-real-time segment (e.g., "4× 加速 / 4× speed") and every staged or simulated element ("演示: 健康志愿者 / Demo: healthy volunteer"). Judges in health tech penalize overclaiming more than modest numbers.

### Cited Findings
- Judges look for working demos and clear explanations. Production polish is not scored. — [AI Tinkerers guide](https://aitinkerers.org/docs/public/video_production_guide.md?markdown=1)
- Devpost warns that flashy marketing videos don't help judges evaluate the app. — [Devpost Help](https://help.devpost.com/article/84-video-making-best-practices)

### Inferences
- On-screen badges: top-left persistent tag "实时 Real-time 1×" or "加速 4× sped up". Also a small "Runs fully on RDK S100P (offline)" tag during the how-it-works scene, **only if true for that take** (e.g., if TTS/LLM uses the cloud, say so).
- Latency proof that judges trust: put a phone stopwatch, or a hand clap, in the camera frame next to the board screen, then show the skeleton responding. Alternatively, overlay the UI's own measured `latency_ms` and FPS counters (already rendered by the app, so no drawtext is needed).
- Numbers card (end of how-it-works): `Pose FPS: __ | End-to-end latency: __ ms | Reps this session: __ | Success: __/__ | Max reach: __ cm`. Fill from the actual session log of the recorded take, and keep the log file as evidence.
- Do not show clinical efficacy claims ("improves recovery by X%") unless cited. Phrase it as "designed to support..." and use "pilot with healthy volunteers" wording.
- If the arm has known faults (see memory: link dropouts, untested fixes), record extra takes and cut around failures. Do not hide an e-stop or present a manual teleop move as autonomous. Label any assisted move.

### Gaps
- No sourced study on how judges react to labeled vs unlabeled speed-ups was found. This is practice-based advice.

---

## Q7. Export settings, upload, and common mistakes (checklist)

### Takeaway
Export 1920×1080, 30 fps, H.264 High, yuv420p, CRF 18 (or about 10-12 Mb/s), AAC 192 kb/s 48 kHz, `+faststart`, at about -16 LUFS. Upload at least 2-3 hours before the 12-07 12:00 deadline, because processing can take hours.

### Cited Findings
- Upload early: processing takes minutes to hours depending on size, format, traffic, and connection. — [Devpost Help](https://help.devpost.com/article/84-video-making-best-practices)
- Common mistakes: too long or too much detail, slides instead of a working product, distracting apps open, untested audio or a distant phone mic, glare or shaky phone, assuming polish matters, and using a YouTube link where the event requires another method. — [AI Tinkerers guide](https://aitinkerers.org/docs/public/video_production_guide.md?markdown=1)
- Have a backup ready if the live demo fails (pre-recorded video, screenshots). — [Reskilll](https://blogs.reskilll.com/hackathon-demo-presentation-tips-pitch-3-minutes-win-2026/) (via search snippet)

### Inferences
- Timeline (now → 12-07 12:00 Shanghai): T-14h script and storyboard (30 min). T-13h shoot (60 min including 3 takes). T-12h edit (90 min). T-10h captions, music, numbers (45 min). T-9h export, team review on a phone **with sound off** (are subtitles enough?) and a laptop with sound on. Upload by T-6h, then verify the link works in a private/incognito window and from a mainland-China network. YouTube is blocked in mainland China, so provide a Bilibili/优酷/网盘 or direct MP4 if the judges are local.
- Extra mistakes: starting with a logo animation or team intro (put the team at the end); terminal windows or desktop notifications in screen capture; mouse jitter (use `-draw_mouse 0`); vertical phone video; music drowning the voice coach; untranslated English UI with no Chinese caption; file names with spaces/Chinese characters failing upload (use `ReachMate_demo_v1.mp4`); exceeding the length cap by seconds (some platforms hard-cut); 4K/HEVC phone files that a judge's Windows player can't play (always re-encode to H.264).
- Keep a 30 s cut (hook + live proof) for social/backup, and the 2:00 main cut.

### Gaps
- The event's exact submission specs (cap, file size, hosting platform) are unknown. Confirm on the hackathon page.
