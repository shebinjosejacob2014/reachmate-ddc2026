# Interruptible, smooth motion on the AIRBOT P7 (arm_p7_sdk 1.2.8) and streaming-control best practice

Source legend: "SDK source" = installed package on the RDK board, read-only, path
`~/reach_coach/.venv/lib/python3.10/site-packages/arm_p7_sdk/` (files cited by relative path and line). The package is not public, so these citations are local file references, not URLs. Nothing was executed against the arm.

## Q1. Exact servo_control API in arm_p7_sdk 1.2.8: methods, options, rate, interpolation, stream-timeout behaviour

### Takeaway
Servo mode is driven through the same `move_joint(pos, JointMoveOptions(eff=..., blocking=False))` call. With `blocking=False` the SDK opens one persistent gRPC bidirectional stream (`StreamServoCommands`) with a 1-slot "latest-wins" queue: each new call replaces the pending target, so a new setpoint always takes over from the previous one. This is the interruptible path. The vendor examples stream at 50 Hz (teleop follower) and 250 Hz (keyboard teleop). The server rate-limits motion toward the target by a "servo scale" set through `set_arm_speed`. If the stream stops, the server's RateCheck latches a "stream-loss" error that must be cleared with `clear_error()`.

### Cited Findings
- **Entry point.** `AirbotClient.move_joint(pos, options: JointMoveOptions, timeout_ms=1000)`. The docstring says it "supports servo control, planning, and MIT-style control through a unified interface". Behaviour depends on the current controller. — SDK source `client.py` L447-475
- **Servo branch, non-blocking.** If `controller == servo_control` and `options.blocking` is False, the backend calls `_ensure_servo_stream(SERVO_CONTROL_MODE_JOINT)` and then `stream.send_joint(bounded_pos, current_threshold)`. — SDK source `_backends/grpc_route.py` L1054-1068
- **Servo branch, blocking.** With `blocking=True` it instead sends a unary `CallServoJointCommand(pos, timestamp_ns, blocking=True, current_threshold)`. The vendor helper `servo_return_zero_before_planning` uses this to drive the arm to `[0]*7` in servo mode, so a single far target in servo mode is a legal, speed-limited move. — SDK source `_backends/grpc_route.py` L1070-1088; `example/_entry.py` L68-78
- **Position handling.** Positions are clamped into joint limits: `_normalize_arm_joint_positions(..., clamp_to_limit=True)`, using the per-revision tables `ARM_JOINT_LIMITS_V3/V4/...` with a 4e-3 rad margin. — SDK source `grpc_route.py` L1048-1052; `models.py` L33-113
- **`eff` field.** In servo mode the only `JointMoveOptions` field used is `eff`, a per-joint "effort / current threshold" vector bounded by `ARM_JOINT_EFFORT_LIMITS`. A wrong-length list falls back to the defaults. The examples pass `[8.0]*7`. — SDK source `models.py` L410-420; `grpc_route.py` L447-487; `example/airbot_example_move_joint_SERVO.py`
- **Fields servo mode ignores.** `torque`, `kp`, `kd` are MIT-only. `motion_type`, `velocity_scaling_factor` (default 0.4), `acceleration_scaling_factor` (0.3), `sampling_time` (0.01), `allow_planning_time` and others are planning-only. — SDK source `models.py` L422-470; `grpc_route.py` L1111-1215
- **Stream mechanics.** `GrpcServoCommandStream`, documented as "One persistent latest-wins servo command stream":
  - It uses `queue.Queue(maxsize=1)`. When the queue is full, `_offer` drops the older pending request and inserts the new one.
  - Each command carries a monotonically increasing `sequence` and `timestamp_ns`.
  - The server replies with `ServoStreamStatus{received_sequence, published_sequence, dropped_count, state, accepted, message}`.
  - A non-accepted status marks the stream as errored, and the next `move_joint` reopens it.
  - Opening the stream requires a lease and the FSM state `SERVO_CONTROL`.

  — SDK source `_backends/grpc_servo_stream.py`; `grpc_route.py` L340-417; proto stub `fsm_service_v2_pb2.pyi` L1503-1590
- **Servo sub-modes in the proto.** `SERVO_CONTROL_MODE_JOINT`, `SERVO_CONTROL_MODE_CARTESIAN_POSE` (used by `move_end_pose` in servo mode, which sends pose, velocity and current_threshold) and `SERVO_CONTROL_MODE_CARTESIAN_TWIST`. The SDK does not expose TWIST. — `fsm_service_v2_pb2.pyi` L103-111; `grpc_route.py` L1353-1372
- **Teleop follower example rate.** `airbot_example_1f1_arm.py` uses `hz=50.0` by default. Its loop is `get_arm_joint_state` on the leader, `move_joint(pos, JointMoveOptions(eff, blocking=False))` on the follower, then `time.sleep(1/hz)`. It sets `set_arm_speed([2π]*7)` on the follower and calls `switch_controller(idle)` in `finally`. — SDK source `example/airbot_example_1f1_arm.py` L105-250
- **Keyboard teleop example rate.** `airbot_example_keyboard_control_joint.py` uses `CONTROL_HZ = 250.0` and resends the current target every 4 ms with `blocking=False`. Each keypress moves the target by `DEFAULT_VEL_STEP = 0.05` rad, so the server smooths step changes in the target. It sets `set_arm_speed([π/3]*7)` and calls `return_zero` then `switch_controller(idle)` in `finally`. — SDK source `example/airbot_example_keyboard_control_joint.py` L27-29, L240-300
- **Servo speed scale.** `set_arm_speed(list)` validates each joint speed against `[_MIN_PHYS_SPD, _MAX_PHYS_SPD]`:
  - `_MIN_PHYS_SPD = 0.17507044π − 1e-4 ≈ 0.55 rad/s`
  - `_MAX_PHYS_SPD = 2.5π + 1e-3 ≈ 7.85 rad/s`

  It then sends `CallServoUpdateScale(scale=[linear, rotational, joint_scale])` with `joint_scale = mean(|v|) / (2.5π)`. So servo joint speed is one scalar fraction (mean of the list), not a per-joint limit. The SDK default is π/3 rad/s per joint, a scale of about 0.133. The Cartesian linear and rotational scales default to 0.5, and `set_servo_cartesian_scale_limit` is marked "FIXME: NOT SUPPORTED YET". — SDK source `models.py` L18-21; `_backends/base.py` L67, L324-349; `grpc_route.py` L39-43, L428-434, L489-574; `client.py` L250-299
- **Stream loss.** The `clear_error()` docstring says it "covers arm motor errors and latched RateCheck stream-loss errors… may take up to two 8-second verification attempts". So the server runs a rate watchdog on servo input, and losing the stream latches an error state (likely `FSM_STATE_UNKNOWN_ERROR`). — SDK source `client.py` L422-433, L647-658
- **Lease.** The control lease defaults to `lease_ms=15000`, renewed every 5 s by a background thread, plus a 3 s registration heartbeat. If the process dies, the lease lapses after up to 15 s. — SDK source `client.py` L215-238; `_backends/base.py` L83-98, L500-530
- **Controller switching.** `switch_controller()` first calls `_stop_servo_stream()` (closes the stream locally), then `CallSwitchControlState(blocking=True)`, then sleeps a settle delay. — SDK source `grpc_route.py` L667-712
- **E-stop.** `set_arm_emergency_stop()` also closes the stream. The docstring says "The previous servo session is invalidated for both enable and clear. Switch the controller again before resuming motion after a clear." — SDK source `client.py` L407-420; `grpc_route.py` L949-972
- **Older AIRBOT Play SDK (different product line, `airbot_py` 5.x).** It exposes `servo_joint_pos`, `servo_joint_vel`, `servo_cart_pose` and `servo_cart_twist`, and has an internal `gap = 1/250`. The C++ `servo_joint_pos` example streams with a 3 ms sleep (about 333 Hz), while its page text says 250 Hz. No stop or cancel method is documented. — [AIRBOT Play Python SDK API](https://docs.discover-robotics.com/airbot-play-python-sdk/latest/Python%20SDK/api.html); [C++ servo_joint_pos example](https://docs.discover-robotics.com/airbot-play-python-sdk/5.1.4/C%2B%2B%20SDK/html/servo_joint_pos_8cpp-example.html)

### Inferences
- **Recommended loop.** Use `acquire_control()` → `switch_controller(servo_control)` → `set_arm_speed([v]*7)` → loop at 100-250 Hz calling `move_joint(q_k, JointMoveOptions(eff=..., blocking=False))`.
  - To **hold**, keep resending the same `q`. Do not stop sending: stopping the stream likely trips RateCheck.
  - To **stop**, stream a decelerating trajectory that ends at rest, or at minimum resend the current measured position.
  - On exit, call `switch_controller(idle)`.
- **Why this is interruptible.** The queue is latest-wins and every call replaces the target, so this is the interruptible counterpart of the non-preemptable planning moves.
- **The server is probably not a full trajectory generator.** The keyboard example steps the target 0.05 rad and the servo-mode return-to-zero moves the whole way, so the server clearly limits velocity toward a distant target, at the speed set by `set_arm_speed`. Whether it also limits acceleration or jerk is unknown. Treat it as a velocity clamp at most and do your own smoothing client-side. A stop done by resending the current position could produce an abrupt deceleration from the clamped velocity.
- **Keep the setpoint stream continuous.** `move_joint` in servo mode is non-blocking and only enqueues, so a Python loop with `time.sleep` jitter is tolerable. Use a dedicated thread and a monotonic-clock loop, and do not block that thread on camera or inference work.
- **Prefer a slow servo scale for a rehab or reach-coach use case.** `set_arm_speed` with about 0.6-1.0 rad/s gives a server-side ceiling. The floor is about 0.55 rad/s, which is a scale of about 0.07.
- **Respect `eff`.** It is a current threshold, possibly a collision or effort cutoff. The examples use 8.0 per joint.

### Gaps
- The exact RateCheck timeout (milliseconds without a command before the error latches) and the minimum required rate are not in the SDK. The logic is server-side in arm_app or cora, which is not on PyPI.
- Whether the server-side servo filter limits acceleration or jerk, or only velocity, is unconfirmed. This needs a careful low-speed bench test.
- The FSM state after stream loss (UNKNOWN_ERROR versus staying in SERVO_CONTROL holding position) is inferred from the `clear_error` docstring, not verified.
- What happens if the client sends the same target forever versus stops sending while still in SERVO_CONTROL is unknown.

## Q2. Does any SDK call cancel, abort or pause a planned move? Can set_arm_speed scale a running planned move to 0? Can waypoint moves be cancelled?

### Takeaway
No. The gRPC service has no cancel, abort, pause or stop RPC other than `CallEmergencyStop`. The vendor README states that preemption does not cancel accepted trajectories. `set_arm_speed` cannot reach 0 (its floor is about 0.55 rad/s), and it only updates the servo scale, so it is very unlikely to affect a planned move that is already running. Waypoint moves (`CallJointPlanSequence`) are planned trajectories with no cancel path either.

### Cited Findings
- **Full RPC list.** The service exposes:
  - Control and session: AcquireControl, RenewControl, ReleaseControl, HandoverToPrevious, Register/Unregister/HeartbeatControlClient, CallSwitchControlState, CallSwitchEefControlMode
  - State: GetController, GetRuntimeInfo, GetFsmStatus, GetJointState, GetCartesianPose, GetImuState, GetHardwareStatus, GetControllerState, GetArmMotorState, GetEefMotorState, GetEefMode
  - Planning: CallJointPlan, CallCartesianPlan, CallJointPlanSequence, CallCartesianPlanSequence
  - Servo: CallServoJointCommand, CallServoPoseCommand, StreamServoCommands, CallServoUpdateScale
  - Direct and force control: CallJointPositionControl, CallCartesianPositionControl, CallEndEffectorPositionControl, CallForceControl, CallEndEffectorForceControl
  - Stop and recovery: CallEmergencyStop, CallEmergencyStopReset, CallCollisionCleared, CallClearError
  - Misc: Ping

  There is no Cancel, Abort, Pause or Stop RPC. — SDK source `_internal/airbot_proto/fsm_service_v2_pb2_grpc.py`
- **Vendor README (in package METADATA, section 4).** "抢占不会 stop、切换 IDLE、重置 FSM、取消已接受轨迹或清除 Servo session". Translation: preemption does not stop the arm, switch to IDLE, reset the FSM, cancel an accepted trajectory, or clear the Servo session. — SDK source `arm_p7_sdk-1.2.8.dist-info/METADATA`, around L336
- **Where planning speed is set.** Planning speed is fixed at request time through `velocity_scaling_factor` and `acceleration_scaling_factor` in `JointPlanRequest`, with ranges 0.01-1.0 and defaults 0.4 and 0.3. `_arm_motor_speed` from `set_arm_speed` is not used in `JointPlanRequest`. — SDK source `grpc_route.py` L1194-1229; `models.py` L455-461, L682-686
- **What `set_arm_speed` actually does.** It sends only `CallServoUpdateScale`. A commented-out guard shows it was once meant to apply only in servo_control. The minimum accepted value is about 0.55 rad/s, so 0 is rejected client-side. — SDK source `grpc_route.py` L559-574; `models.py` L21
- **Waypoint options.** `JointWaypointsMoveOptions` has `motion_type`, `sampling_time`, `min_blend_radius`, `velocity_scaling_factor`, `acceleration_scaling_factor` and `allow_planning_time`, with no cancel hook. — SDK source `models.py` L657-690
- **Plan result field.** `PlanResult` and the sequence results carry `finished` and `rpc_timeout` fields, so a non-blocking planned move returns once it is accepted and then runs to completion on the server. — `fsm_service_v2_pb2.pyi` L1899-1996
- **Same pattern on xArm.** UFACTORY documents an analogous limitation for its servo mode: "the subsequent motion command cannot interrupt the current motion". — [UFACTORY Servo Mode Guide](https://docs.supportarticle.ufactory.cc/support_articles/developer/ufactory-servo-mode-guide.html)

### Inferences
- **Planned moves are fire-and-forget.** This matches the observed behaviour: a new move_joint was rejected mid-move, switching to idle was refused, and only e-stop worked. Use planning_control only for short, pre-validated moves where nothing should need to interrupt them, or not at all.
- **Use servo streaming for interruptible motion.** Generate the trajectory yourself and stream it.
- **Mitigation if planning is unavoidable.** Split long planned moves into short segments, about 0.2-0.5 s each, with blocking or polled completion, and check a stop flag between segments. Worst-case stop latency is then one segment. The SDK alone does not provide true mid-segment interruption.

### Gaps
- Whether the server internally applies the servo scale to running planning trajectories was not verified. The source strongly suggests it does not, and the 0.55 rad/s floor rules out scaling to 0 anyway.
- Whether `CallCollisionCleared` or some FSM path halts a planned trajectory more gently than e-stop is unknown.

## Q3. Vendor docs and pitfalls (AIRBOT P7 / airbot_py / AIRBOT Play)

### Takeaway
No public AIRBOT P7 / `arm_p7_sdk` documentation was found. The board's SDK (README in METADATA plus examples) is the best primary source. Public discover-robotics docs cover the older AIRBOT Play `airbot_py` 5.x SDK, which follows the same servo-streaming pattern at about 250 Hz.

### Cited Findings
- **airbot_py 5.x API.** It has `servo_joint_pos`, `servo_joint_vel`, `servo_cart_pose`, `servo_cart_twist` and `servo_eef_pos`, plus speed profiles DEFAULT, SLOW and FAST. FAST is flagged: "experimental and may cause the robot to move too fast". There is no stop or cancel method. — [AIRBOT Play Python SDK API](https://docs.discover-robotics.com/airbot-play-python-sdk/latest/Python%20SDK/api.html)
- **airbot_py C++ servo example.** It requires reaching a valid pose in PLANNING_POS before switching to SERVO_JOINT_POS, then streams sinusoidal setpoints every 3 ms. — [C++ servo_joint_pos example](https://docs.discover-robotics.com/airbot-play-python-sdk/5.1.4/C%2B%2B%20SDK/html/servo_joint_pos_8cpp-example.html)
- **Pitfall: settle delay on mode switch.** `switch_controller` sleeps a settle delay to "wait out the known post-switch transient". A tight `timeout_ms` cuts the delay short but does not undo the switch. — SDK source `grpc_route.py` L696-712
- **Pitfall: e-stop clears the servo session.** After clearing an e-stop, the servo session is invalid and the controller must be switched again. — SDK source `client.py` L407-420
- **Pitfall: different examples clean up differently.** The examples exit with `return_zero` (keyboard) or `switch_controller(idle)` (1f1). An app should own its own safe-exit sequence. — SDK source examples

### Inferences
- The client-side clamp to joint limits plus a 4 mrad margin means out-of-range setpoints are silently clamped, not rejected. Validate targets yourself so you can detect bad IK or vision targets.

### Gaps
- There is no public changelog or issue tracker for arm_p7_sdk, so known servo bugs could not be checked.

## Q4. General best practice: streaming rate, interpolation, vel/acc/jerk limiting, online trajectory generation (ruckig), watchdog

### Takeaway
Position-streaming arms expect a fixed-rate stream of small, already-smooth setpoint steps:
- UR: 500 Hz (125 Hz on CB3)
- xArm: 50-200 Hz, max 250 Hz
- Franka: 1 kHz
- AIRBOT examples: 50-250 Hz

The standard pattern is a client-side online trajectory generator (OTG) running every cycle. Ruckig is the reference OTG: it re-plans each cycle from the current state to the latest target, which makes retargeting and stopping smooth and instant. Ruckig has no Linux aarch64 wheel on PyPI, so on the RDK it must be built from the sdist, or replaced by a small hand-written velocity- and acceleration-limited filter.

### Cited Findings
- **UR servoj parameters.** `servoj(q, a, v, t=0.002, lookahead_time=0.1, gain=300)`:
  - Calling it "with a new setpoint (q) in each time step" is preferred, hence t=0.002 (500 Hz).
  - gain range is [100, 2000]; lookahead_time range is [0.03, 0.2] s.
  - "A high gain or a short lookahead time may cause instability and vibrations", especially with noisy or low-rate targets.

  — [UR Script manual: servoj](https://www.universal-robots.com/manuals/EN/HTML/SW5_23/Content/prod-scriptmanual/all_scripts/servoj_qavt0-008lookahead_time.htm); [UR article on servoj](https://www.universal-robots.com/articles/ur/programming/servoj-command/)
- **UR rate in practice.** A UR forum answer says servoj is meant for continuous streaming at a fixed rate, typically 125 Hz (8 ms). — [UR forum: Usage of servoj](https://forum.universal-robots.com/t/usage-of-servoj/4447)
- **xArm servo mode.** UFACTORY's guide says:
  - "The recommended control frequency is 50-200Hz". Commands above 250 Hz are dropped.
  - Below 50 Hz "motion may not be continuous".
  - Single steps should not exceed 10 mm.
  - "User-planned trajectories need to be sent at a fixed frequency with interpolated smooth trajectory points".
  - Speed and acceleration arguments are ignored, and the arm moves at max speed toward each point.
  - It needs low-latency networking (<0.5 ms; connect directly to the control box, avoid Windows).

  — [UFACTORY Servo Mode Guide](https://docs.supportarticle.ufactory.cc/support_articles/developer/ufactory-servo-mode-guide.html)
- **xArm stability caveat.** A GitHub issue report saw the end effector exceed 1000 mm/s with `set_servo_angle_j` at 5 ms steps, which shows the danger of unsmoothed targets. This is a secondary source and not independently verified. — summarized from search results pointing to [xArm-Python-SDK](https://github.com/xArm-Developer/xArm-Python-SDK)
- **Ruckig capabilities.** Instantaneous, jerk-limited online trajectory generation:
  - Inputs are the current state (pos, vel, acc), a target state (pos, vel, acc) and limits (max vel, acc, jerk). It outputs the next setpoint each cycle.
  - If the state differs from the pre-calculated trajectory, it recomputes. Targets can change every cycle.
  - It is time-optimal for state-to-state motion and has phase synchronization for straight-line joint motion.
  - "A stop trajectory or visual servoing can be easily implemented with the velocity interface".
  - The Community version suits "control cycles down to 500 microseconds (2000 Hz)". Its intermediate waypoints use a cloud API (not real-time). The Pro version adds a tracking interface and local waypoints.

  — [ruckig GitHub](https://github.com/pantor/ruckig); [ruckig on PyPI](https://pypi.org/project/ruckig/)
- **Ruckig wheels and build.** The latest release, 0.19.4, ships wheels for CPython 3.9-3.14 on Windows, manylinux x86-64, musllinux x86-64 and macOS arm64. The PyPI JSON API shows **no linux aarch64 wheel**, and none existed in recent past releases. Building from source works with `pip install .` (Python module only) or `-DBUILD_PYTHON_MODULE`. The core C++ library has no dependencies and the Python binding uses nanobind. — [ruckig on PyPI](https://pypi.org/pypi/ruckig/json), queried 2026-12-06; [ruckig GitHub](https://github.com/pantor/ruckig)

### Inferences (design recommendations for this project)
1. **Architecture.**
   - A dedicated control thread runs a fixed-period loop of 100-200 Hz using a `time.monotonic()` deadline, not plain sleep. On each cycle it:
     - reads the latest goal from a thread-safe "latest-wins" slot written by the vision or coach logic
     - steps the OTG: `next_q = otg.step(current_state, goal)`
     - sends `move_joint(next_q, blocking=False)`
   - Feed the OTG its own previous output, as Ruckig's `pass_to_input` does, not noisy measured joints. Occasionally check tracking error against `get_arm_joint_state()`.
2. **Interruption.** Stop by setting the goal to "velocity 0": Ruckig `control_interface=Velocity` with `target_velocity=0`, or in a hand-rolled filter, decelerate at a_max. This gives a smooth, bounded stop distance of `v²/(2a)`. Retargeting is the same operation with a new goal. No e-stop or controller switch is needed.
3. **Limits.** Pick conservative joint velocity, acceleration and jerk limits, for example v about 0.5 rad/s, a about 1-2 rad/s², j about 5-10 rad/s³, for a person-facing reach coach. Keep the server servo scale (`set_arm_speed`) at or just above v_max as a second ceiling (minimum about 0.55 rad/s). Per-cycle step at 200 Hz and 0.5 rad/s is 2.5 mrad, well within "small step" practice.
4. **Fallback if ruckig cannot be built on aarch64.** A per-joint second-order limiter is about 30 lines of numpy: clamp the velocity toward the goal using `v_des = sign(e)·min(v_max, sqrt(2·a_max·|e|))`, then clamp `Δv` to `a_max·dt`, all synchronized by scaling. It is not jerk-limited but is usually smooth enough with a low a_max. Optionally use the ruckig sdist build (`uv pip install ruckig` compiles with cmake and a C++17 compiler on the board).
5. **Watchdogs, three layers.**
   - **Client loop health.** If the loop misses more than N cycles, or the goal source (camera or pose estimator) is stale for more than about 200-300 ms, switch the goal to "stop" automatically. Keep streaming the hold position; do not stop streaming.
   - **Server RateCheck.** This is the backstop if the process dies. It latches a stream-loss error, and recovery needs `clear_error()`, which can take up to about 16 s.
   - **E-stop.** Keep `set_arm_emergency_stop(True)` for real emergencies only, since recovery needs a controller re-switch and possibly gravity compensation.
6. **Clean exit.** Decelerate to rest, hold for a few cycles, then `switch_controller(idle)` and release control. Do not just kill the stream mid-motion.

### Gaps
- No vendor guidance on recommended servo rate specific to P7. The 50 Hz and 250 Hz example values are the only evidence.
- Franka libfranka docs (1 kHz, strict continuity requirements) could not be fetched (404). Statements about Franka here are general knowledge and should be treated as unverified.
- Ruckig's Python API syntax (e.g., `ControlInterface.Velocity`) was not confirmed from the fetched pages, which show C++ only. Check the ruckig examples directory before coding.
- Whether a ruckig sdist build on the RDK S100P (aarch64, Python 3.10) succeeds was not tested.
