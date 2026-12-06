# AI-assisted development log

The hackathon asks teams to **show how AI was used during development**. This folder holds the raw
record of building Reach Coach with Claude Code (Anthropic), working as a pair-programmer over SSH
on the RDK X5 and the myCobot's Raspberry Pi.

| Path | What |
|---|---|
| `EVENT_LOG.md` | **Event work (from 2026-12-05):** curated log of complex developments done with AI during the hackathon. |
| `claude_sessions/<id>.jsonl` | Full Claude Code session transcript (JSON Lines: prompts, reasoning summaries, tool calls, outputs). |
| `claude_sessions/<id>/subagents/` | Transcripts of research sub-agents (stroke-recovery evidence, hardware research). |
| `claude_sessions/<id>/tool-results/` | Large tool outputs saved during the session. |
| `claude_memory/` | Claude's persistent project notes (setup, firmware quirks, user decisions). |

Privacy: the user's e-mail address was replaced with `<user-email>`. The transcript contains camera
snapshots of the developer; **keep this repository private** or strip images before publishing.

## Highlights worth showing judges
- Found that myCobot firmware 6.2 never acks move/stop/LED commands, so pymycobot re-sent each move 3x
  (stutter) and the stock socket server added 0.5 s delays (late e-stop). Fixed client + patched server.
- Found that pymycobot's bare `except:` swallows signal-handler exceptions, so Ctrl+C/hangup did not stop
  a session. Redesigned aborts as a flag checked in `Arm._call`.
- Disabled an armed factory burn-in program that started on every boot.
- Calibration-free camera-guided arm approach (LED blink marker + online image Jacobian).
- Evidence review of stroke upper-limb rehabilitation (`/reports`, research notes) used to set design parameters.

Snapshot taken 2026-12-02; refresh with the commands in `plan/PLAN.md` (Phase P5).
