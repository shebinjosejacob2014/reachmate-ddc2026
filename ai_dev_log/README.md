# AI-native development record

The hackathon asks every team to show **requirement → AI-assisted development → manual inspection and
modification → real-machine verification**. This folder is that record for ReachMate.

| Path | What |
|---|---|
| `EVENT_LOG.md` | Curated log of the non-trivial work done during the event (2026-12-05 → 12-07): problem → how AI helped → what we checked or corrected by hand → result on the real arm → evidence. Failures are recorded too. |
| `../README.md` §6 | One-table summary of the same loops. |
| git history | Every change is a commit; most commit messages carry the measured result that justified it. |

## How AI took part, stage by stage

| Stage | AI involvement | Human / real-machine check |
|---|---|---|
| Requirements and evidence | A coding agent (Claude Code, in the terminal) ran parallel research sub-agents on stroke reach training, single-camera hand localisation and the safety standards (ISO/TS 15066) → `reports/`, `research_notes/` | Team chose the design parameters from the cited sources |
| Code and strategy | Kinematics, motion planning, calibration fit, touch detection, adaptive core, live screen - written with the agent over SSH on the RDK S100P | Every motion step proposed first and run only after an explicit go; nothing moved unattended |
| Inspection and correction | Agent read logs, recordings and camera frames to find root causes (e.g. a bystander tracked as the patient, keypoint jitter faking speed, a knocked camera) | Team reviewed each diagnosis on the hardware; wrong claims were retracted in the log |
| Verification | 280 automated tests + a simulator; live sessions on the real arm | Sessions with a seated person: 3/3 and 90/96 touches, 0 e-stops |
| AI inside the product | **ReachMate MCP server** (`tools/mcp_server.py`): a therapist's AI assistant can ask for live status, session results and the weakest reach directions, and can stop a session - it can never start motion | Tested against real session logs on the board |

## Not published
Raw agent transcripts (`claude_sessions/`, `claude_memory/`) stay local: they contain camera snapshots of
people at the venue. The curated log above quotes the parts that matter; the full transcripts can be shown
to the judges on site.

Pre-event baseline: an earlier prototype on a different arm and board (not in this repository) and the
research notes. Everything else was built at the event.
