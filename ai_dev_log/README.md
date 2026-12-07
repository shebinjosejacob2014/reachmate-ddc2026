# AI-native development record

**English** · [中文](README.zh-CN.md)

The hackathon asks every team to show **requirement → AI-assisted development → manual inspection and
modification → real-machine verification**. This folder is that record for ReachMate.

| Path | What |
|---|---|
| `EVENT_LOG.md` (中文: `EVENT_LOG.zh-CN.md`) | Curated log of the event (2026-12-05 → 12-07): how the team guided the AI, the mistakes we made, and entries of problem → how AI helped → what we checked or corrected by hand → result on the real arm → evidence. Failures are recorded too. |
| `../README.md` §6 | One-table summary of the same loops. |
| git history | Every change is a commit; most commit messages carry the measured result that justified it. |

## How AI took part, stage by stage

| Stage | AI involvement | Human / real-machine check |
|---|---|---|
| Requirements and evidence | An AI coding agent (in the terminal) ran parallel research sub-agents on stroke reach training, single-camera hand localisation and the safety standards (ISO/TS 15066) → `reports/`, `research_notes/` | Team chose the design parameters from the cited sources |
| Code and strategy | Kinematics, motion planning, calibration fit, touch detection, adaptive core, live screen - written with the agent over SSH on the RDK S100P | Every motion step proposed first and run only after an explicit go; nothing moved unattended |
| Inspection and correction | Agent read logs, recordings and camera frames to find root causes (e.g. a bystander tracked as the patient, keypoint jitter faking speed, a knocked camera) | Team reviewed each diagnosis on the hardware; wrong claims were retracted in the log |
| Verification | 247 automated tests + a simulator; live sessions on the real arm | Sessions with a seated person: 3/3 and 90/96 touches, 0 e-stops |
| AI inside the product | **ReachMate MCP server** (`tools/mcp_server.py`): a therapist's AI assistant can ask for live status, session results and the weakest reach directions, and can stop a session - it can never start motion | Tested against real session logs on the board |

## Not published
Raw agent transcripts (`agent_sessions/`, `agent_memory/`) stay local: they contain camera snapshots of
people at the venue. The curated log above quotes the parts that matter; the full transcripts can be shown
to the judges on site.
