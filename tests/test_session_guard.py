"""Session guard: keep-out e-stops only while the arm moves; near a stationary arm it refuses (gentle)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import pytest  # noqa: E402

p7_rehab_session = pytest.importorskip("p7_rehab_session")


class FakeWatcher:
    moving = True

    def check_move(self, deg):
        return ("estop", "arm (gripper) 8 mm from l_forearm keep-out")


def test_keepout_near_stationary_arm_is_gentle():
    g = p7_rehab_session.make_session_guard(lambda qc, qm: None, FakeWatcher())
    q = [90.0, -47, 0, -57, 90, -40, 0]
    v = g(q, q)
    assert v[0] == "stop"
    v = g(q, q)                                   # still not moving
    assert v[0] == "stop"


def test_keepout_while_moving_estops():
    g = p7_rehab_session.make_session_guard(lambda qc, qm: None, FakeWatcher())
    q0 = [90.0, -47, 0, -57, 90, -40, 0]
    g(q0, q0)
    q1 = [90.2] + q0[1:]
    assert g(q1, q1)[0] == "estop"


def test_model_fault_always_estops():
    g = p7_rehab_session.make_session_guard(lambda qc, qm: ("estop", "model"), FakeWatcher())
    q = [90.0, -47, 0, -57, 90, -40, 0]
    assert g(q, q) == ("estop", "model")
