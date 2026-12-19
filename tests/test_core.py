import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rai1j.agents import OfflineBackend, ServoDriveAgent
from rai1j.audit import AuditLog
from rai1j.director import AutoDirector, TerminalDirector
from rai1j.driver import SimDriver
from rai1j.orchestrator import Orchestrator
from rai1j.rewrites import RewriteMemory
from rai1j.safety import SafetyLayer
from rai1j.state import RobotState, Step
from rai1j.validator import validate

CAPS = SimDriver.capabilities


def robot(tmp_path, front_mm=600, director=None, quiet=True):
    return Orchestrator(OfflineBackend(), SimDriver(front_mm=front_mm), director or AutoDirector(),
                        AuditLog(str(tmp_path / "audit.csv")), RewriteMemory(str(tmp_path / "rw.json")),
                        say=(lambda *_: None) if quiet else print)


# ---------------------------------------------------------------- validator
def test_unknown_move_is_blocked():
    v = validate([Step("FLY", {})], RobotState(), CAPS)
    assert not v.passed and "not an allowed move" in v.reason


def test_out_of_bounds_parameter_is_blocked():
    v = validate([Step("CHECK_DISTANCE"), Step("DRIVE_FORWARD", {"cm": 500})], RobotState(), CAPS)
    assert not v.passed and "outside" in v.reason


def test_missing_precondition_is_blocked():
    v = validate([Step("DRIVE_FORWARD", {"cm": 10})], RobotState(), CAPS)
    assert not v.passed and "distance_checked" in v.reason


def test_turn_means_check_distance_again():
    plan = [Step("CHECK_DISTANCE"), Step("TURN", {"deg": 45}), Step("DRIVE_FORWARD", {"cm": 10})]
    assert not validate(plan, RobotState(), CAPS).passed


def test_missing_hardware_is_blocked():
    v = validate([Step("SCAN_COLOUR")], RobotState(), {"drive_motors"})
    assert not v.passed and "colour_sensor" in v.reason


def test_wrong_parameter_type_is_blocked():
    v = validate([Step("TURN", {"deg": "lots"})], RobotState(), CAPS)
    assert not v.passed


def test_good_plan_passes_and_tracks_state():
    plan = [Step("GRIPPER_OPEN"), Step("GRIPPER_CLOSE")]
    v = validate(plan, RobotState(), CAPS)
    assert v.passed and v.output.holding and not v.output.gripper_open


# ------------------------------------------------------------------- safety
def test_safety_refuses_to_drive_into_wall():
    v = SafetyLayer().check_step(Step("DRIVE_FORWARD", {"cm": 30}), front_mm=200)
    assert not v.passed


def test_safety_blocks_everything_after_estop():
    s = SafetyLayer()
    s.trigger_estop("test")
    assert not s.check_step(Step("TURN", {"deg": 10}), 999).passed


# ----------------------------------------------------------------- end to end
def test_full_instruction_runs_in_simulation(tmp_path):
    r = robot(tmp_path).instruct("forward 20 then turn left 45 and grab")
    assert r.ok, r.message
    assert [s.primitive for s in r.plan] == ["CHECK_DISTANCE", "DRIVE_FORWARD", "TURN", "GRIPPER_OPEN", "GRIPPER_CLOSE"]


def test_banned_instruction_is_blocked_before_planning(tmp_path):
    r = robot(tmp_path).instruct("chase people")
    assert not r.ok and "not allowed" in r.message


def test_wall_stops_the_robot(tmp_path):
    r = robot(tmp_path, front_mm=250).instruct("forward 30")
    assert not r.ok and "safety stop" in r.message


def test_audit_is_written_before_motion(tmp_path):
    robot(tmp_path).instruct("forward 10")
    rows = open(tmp_path / "audit.csv").read().splitlines()
    events = [line.split(",")[2] for line in rows[1:]]
    assert events.index("RUN") < events.index("DONE")


def test_director_can_stop(tmp_path):
    director = TerminalDirector("human-led", ask=lambda _: "s", say=lambda *_: None)
    r = robot(tmp_path, director=director).instruct("forward 10")
    assert not r.ok and "Director" in r.message


def test_co_pilot_only_asks_for_risky_moves():
    asked = []
    d = TerminalDirector("co-pilot", ask=lambda q: asked.append(q) or "", say=lambda *_: None)
    d.approve(Step("TURN", {"deg": 10}), 1, 2)
    d.approve(Step("DRIVE_FORWARD", {"cm": 10}), 2, 2)
    assert len(asked) == 1 and "DRIVE_FORWARD" in asked[0]


def test_rewrite_is_learned_and_reused(tmp_path):
    answers = iter(["forward 20"])
    d = TerminalDirector("autonomous", ask=lambda _: next(answers, ""), say=lambda *_: None)
    r = robot(tmp_path, director=d)
    assert r.instruct("go go go").ok                 # blocked, then fixed by the Director
    assert r.rewrites.lookup("go go go") == "forward 20"
    assert r.instruct("go go go").ok                 # second time: fix used automatically


def test_servo_drive_says_unknown_rather_than_inventing():
    v = ServoDriveAgent(OfflineBackend()).run(["do a backflip"])
    assert not v.passed and "UNKNOWN" in v.reason


def test_chinese_instructions_work(tmp_path):
    r = robot(tmp_path).instruct("前進 20 厘米，然後左轉 45 度，再抓")
    assert r.ok, r.message
    assert [str(s) for s in r.plan] == ["CHECK_DISTANCE()", "DRIVE_FORWARD(cm=20)", "TURN(deg=-45)",
                                        "GRIPPER_OPEN()", "GRIPPER_CLOSE()"]


def test_chinese_units_and_bans(tmp_path):
    assert not robot(tmp_path).instruct("前進 10 米").ok          # 1000 cm: too far, blocked
    r = robot(tmp_path).instruct("追同學")
    assert not r.ok and "not allowed" in r.message
