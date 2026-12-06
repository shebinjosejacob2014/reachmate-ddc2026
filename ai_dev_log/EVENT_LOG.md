# AI-assisted development log — event work (from 2026-12-05)

Everything in this file was done **during the hackathon**. Earlier material in this folder
(`claude_sessions/`, `claude_memory/`) is the pre-event baseline.

Only non-trivial engineering is logged: problems that needed diagnosis, design decisions,
and integrations. Each entry: problem → how AI helped → result → evidence.

---

## 2026-12-05 · RDK S100P bring-up: reaching the board from the dev laptop

**Problem.** The S100P was on the venue network, but the laptop could not reach it: no ping, no SSH,
not even the venue router answered. The Type-C debug port (CH340 serial) also never enumerated,
even with a cable verified on another device.

**How AI helped.** Systematic elimination instead of guessing:
1. Mapped the venue LAN: each device gets its own /28 subnet behind a router that answers nothing.
2. Scanned neighbouring subnets and IPv6 link-local multicast to locate SSH hosts.
3. Compared one TCP connect from two different parent processes at the same moment: it failed from the
   IDE-hosted agent, succeeded when launched via `launchd`. Root cause: **macOS Local Network privacy**
   blocks LAN access per app and surfaces as `No route to host` even with a valid route and resolved ARP.
4. Workaround without changing system settings: an SSH ControlMaster opened from a permitted app;
   all later commands and `rsync` share that socket.

**Result.** Board reachable over SSH. Inventory: Ubuntu 22.04.5, RT kernel 6.1.158, Python 3.10,
21 GiB RAM, D-Robotics `hobot-*` 4.0.5 stack and `hbm_runtime` present. Repo deployed, venv created
on top of the system BPU packages, test suite run: 36 passed; 5 failed only on the absent myCobot
library (myCobot is not used at the event).

**Evidence.** `plan/notes/S100P_setup.md` (setup checklist).

---

## 2026-12-05 · First P7 motion: upward-only lift with a software watchdog

**Problem.** The arm ships with no hardware e-stop. The SDK has no forward or inverse kinematics, so
the joint targets of a Cartesian move can't be checked in advance. The arm started folded with J4 1°
from its hard limit.

**How AI helped.** Read the SDK source to choose the only move type that guarantees upward-only travel
(straight-line Cartesian, orientation fixed, slowest settings). Found that the linear-move call skips
the client-side controller check, and that planning retries could outlast the request timeout. Wrote a
tested watchdog (`p7_guard.py`, 11 tests) that polls every 20 ms and triggers the software e-stop on
any drop, overshoot, sideways drift or joint-limit approach. Staged the bring-up: read-only, then
hold-only, then motion.

**Result.** A 20 mm lift was rejected by the planner (no joint solution) with zero motion. A 5 mm lift
completed exactly on target with 0.0 mm drop, but J4 ended 0.01° from the watchdog limit. That proves
this fold can't be lifted with fixed orientation, which shaped the next step.

**Evidence.** `tools/p7_first_motion.py`, `p7_guard.py`, `tests/test_p7_guard.py`.
