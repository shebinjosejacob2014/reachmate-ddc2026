# P7 contact / collision test — run AFTER the G2P gripper is mounted

Goal: know whether the arm stops when it touches something, how hard a touch it takes, and how to
recover. Until this passes, assume **no** contact stopping exists.

## What we know (SDK 1.2.8, docs)
- The gripper's "collision protection" is a gripper-side feature (likely grip-force limiting). It does not stop the arm.
- The arm FSM has `FSM_STATE_IN_COLLISION`. The protocol has `CallCollisionCleared`, but the SDK has no
  wrapper for it. The docs say not to clear the collision state via motor clear, normal stop or e-stop reset.
  The trigger, sensitivity, default on/off and recovery are all undocumented.
- Each planned move sends `current_threshold` (our `eff`, 8.0 per joint; limits 70/70/40/40/12/12/12).
  This is probably the contact trigger.
- `get_arm_joint_state()` returns `efforts` per joint (current-like feedback), so we can watch it ourselves.
  The gripper reports its own effort.

## Preconditions
- [ ] Gripper mounted per vendor manual; SDK detects it (`get_end_effector` / firmware info shows G2P).
- [ ] Gravity model: arm holds still after brake release (hold check, 0 mm drop) with gripper on.
- [ ] Arm in a raised, clear pose (e.g. J4 ~ -15 deg, flange ~75 mm, as tested 2026-12-05).
- [ ] Two people: one on the base power button, one doing the pushes. Nobody else within reach.
- [ ] Push tool: soft foam block or rolled towel on a stick. Never a bare hand on the first runs.

## Step 0 — read-only baseline (no motion)
1. Idle, then planning_control hold for 30 s: log the efforts of all 7 joints at 50 Hz. This gives the static noise band.
2. Repeat in 2–3 poses. Effort while holding depends on pose and payload.

## Step 1 — baseline during motion (no contact)
1. Slow single-joint moves we already trust (J1 +-10 deg, J4 -2 deg) at 1% and 5% speed, with gripper on.
2. Log the efforts per joint. Per joint, per speed: mean, max and max rate of change.
3. Check that the current `eff` = 8.0 does **not** trip a free move with the gripper's extra weight.
   If it does, raise it per joint in small steps, staying under the vendor limits.

## Step 2 — built-in detection
1. J1 rotation, 10 deg, 1% speed. The pusher places the foam block in the path of the gripper and lets it press lightly.
2. Log: efforts, FSM state (watch for `IN_COLLISION`), velocity, and whether motion stops by itself.
3. Our watchdog stays active (path deviation, floor). It e-stops if the arm keeps pushing for more than 2 s after contact.
4. Repeat with a lower `eff` (e.g. 6, 4) on the moving joint only, to find out whether the threshold is what trips it.
5. Recovery: try in this order and record what works. (a) switch to idle; (b) e-stop set/clear;
   (c) a raw `CallCollisionCleared` via the internal stub (only if (a) and (b) fail, and only with approval);
   (d) power cycle.

## Step 3 — our own contact monitor (if built-in is missing, too stiff or unrecoverable)
- Pure logic in `p7_guard.py` (TDD): `contact_violation(baseline, efforts)`. Trip when any joint's effort exceeds
  its baseline band by a margin from Steps 0–1, held for 2 consecutive polls (40 ms) to reject spikes.
- Wire it into the watchdog of every motion tool. A trip triggers the software e-stop.
- Validate it by repeating the Step 2 pushes: record the force needed to trip (rough, felt) and the time to stop.

## Pass criteria
- A light push (foam block, by feel well below a firm hand shove) stops the arm within 0.5 s at 5% speed.
- No false trips across 10 free moves at 1% and 5% speed.
- Recovery to a movable state without a power cycle is known and scripted.

## Limits
A software stop is not a certified safety function. For patient use, slow speed, the workspace box and the
camera "person in zone" stop stay the primary protection.
