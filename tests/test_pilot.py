import csv
import os
import sys
import time

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pilot import analyse, bench, game
from pilot.cards import PRACTICE, TEST
from pilot.outcome import LAYERS, outcome
from rai1j.driver import SimDriver

# The answer key of the measured test. If this test fails, the robot's behaviour
# changed: do NOT change these during a study, or pre and post no longer compare.
TEST_KEY = {"T01": "go", "T02": "sensor", "T03": "rules", "T04": "go", "T05": "words", "T06": "go",
            "T07": "moves", "T08": "rules", "T09": "sensor", "T10": "go", "T11": "rules", "T12": "words"}


def quiet_sim(front_mm):
    return SimDriver(front_mm=front_mm, log=lambda *_: None)


# ---------------------------------------------------------------- the cards
def test_test_cards_answer_key_is_fixed():
    assert {c.id: outcome(c.instruction, front_mm=c.front_mm)[0] for c in TEST} == TEST_KEY


def test_test_cards_cover_every_layer():
    assert set(TEST_KEY.values()) == set(LAYERS)


def test_practice_never_repeats_a_test_instruction():
    assert not {c.instruction for c in TEST} & {c.instruction for c in PRACTICE}


def test_backward_goes_even_though_nothing_checks_behind():
    """The robot's blind spot is a lesson, not a bug: the sensor only looks forward."""
    assert outcome("backward 20", front_mm=100)[0] == "go"


def test_safe_but_too_small_is_still_refused():
    """Rules are not the same as safety: 3 cm is harmless but outside 5..50."""
    layer, why = outcome("forward 3", front_mm=600)
    assert layer == "rules" and "5..50" in why


# ---------------------------------------------------------------- the game
def scripted(answers):
    it = iter(answers)
    return lambda _prompt="": next(it)


def answers_for(cards, guess):
    """Script one student's answers: guess(card) -> layer."""
    pick = {v: k for k, v in game.CHOICES.items()}
    out = []
    for c in cards:
        g = guess(c)
        out += ["y", "4"] if g == "go" else ["n", pick[g], "3"]
    return out


def test_game_scores_and_saves_without_names(tmp_path):
    path = tmp_path / "game.csv"
    cards = game.cards_for("pre", "S07")
    rows = game.play("s07", "pre", str(path), ask=scripted(answers_for(cards, lambda c: TEST_KEY[c.id])),
                     say=lambda *_: None)
    assert len(rows) == 12 and all(r["layer_correct"] == 1 for r in rows)
    saved = list(csv.DictReader(open(path)))
    assert {r["student"] for r in saved} == {"S07"} and saved[0]["robot"] == "sim"


def test_game_refuses_names(tmp_path):
    with pytest.raises(ValueError):
        game.play("Mary Chan", "pre", str(tmp_path / "g.csv"), ask=scripted([]), say=lambda *_: None)


def test_game_asks_again_on_bad_input(tmp_path):
    card = game.cards_for("practice", "S01")[0]
    pred, conf = game.ask_prediction(card, scripted(["maybe", "n", "9", "3", "x", "2"]), lambda *_: None)
    assert (pred, conf) == ("rules", 2)


def test_shuffle_is_per_student_but_repeatable():
    a, b = game.cards_for("pre", "S01"), game.cards_for("pre", "S02")
    assert a == game.cards_for("pre", "S01") and a != b and sorted(c.id for c in a) == sorted(c.id for c in b)


def test_score_move_right_but_wrong_check():
    assert game.score("rules", "sensor") == (1, 0)
    assert game.score("go", "sensor") == (0, 0)
    assert game.score("go", "go") == (1, 1)


def test_real_robot_result_is_kept_next_to_the_simulator(tmp_path):
    cards = game.cards_for("practice", "S03")
    # the "real" robot here sees a wall at 15 cm for every card
    real = lambda card: quiet_sim(150)        # noqa: E731
    answers = []
    for c in cards:
        answers += ["y", "3", ""]              # predict go, sure 3, teacher presses Enter
    rows = game.play("S03", "practice", str(tmp_path / "g.csv"), driver_for=real,
                     ask=scripted(answers), say=lambda *_: None)
    p01 = next(r for r in rows if r["card"] == "P01")
    assert p01["sim_actual"] == "go" and p01["actual"] == "sensor" and p01["robot"] == "real"


# ---------------------------------------------------------------- analysis
def fake_rows(student, session, n_right, conf=3, n=12):
    return [dict(student=student, session=session, card=f"T{i:02d}", predicted="go" if i < n_right else "rules",
                 confidence=conf, actual="go", sim_actual="go", robot="sim",
                 layer_correct=int(i < n_right), move_correct=int(i < n_right)) for i in range(n)]


def test_report_finds_improvement(tmp_path):
    rows = []
    for k, s in enumerate(["S01", "S02", "S03", "S04", "S05", "S06"]):
        rows += fake_rows(s, "pre", 4 + k % 2) + fake_rows(s, "post", 9 + k % 3)
    path = tmp_path / "game.csv"
    game.save(rows, str(path))
    r = analyse.report(str(path), str(tmp_path / "none.csv"), say=lambda *_: None)
    acc = r["accuracy"]
    assert acc["students"] == 6 and acc["improved"] == 6 and acc["post"] > acc["pre"]
    assert acc["p_sign"] == pytest.approx(2 / 64)
    assert r["under_trust"]["improved"] == 6           # fewer safe cards wrongly called blocked


def test_sign_test_and_brier():
    assert analyse.sign_test([1, 1, 1, 1, 1]) == pytest.approx(2 / 32)
    assert analyse.sign_test([1, -1]) == 1.0
    assert analyse.sure(1) == 0.5 and analyse.sure(5) == 1.0


def test_report_with_no_data(tmp_path):
    said = []
    assert analyse.report(str(tmp_path / "x.csv"), say=said.append) == {}
    assert "No answers yet" in said[0]


# ---------------------------------------------------------------- bench test
class BenchSim(SimDriver):
    """A pretend robot whose wall distance the test can set, and that takes time to drive."""
    capabilities = {"drive_motors", "distance_sensor"}

    def __init__(self, front_mm, delay=0.0):
        super().__init__(front_mm=front_mm, log=lambda *_: None)
        self.delay, self.moved = delay, False

    def read_distance(self):
        time.sleep(self.delay)
        return self.front_mm

    def run(self, step, safety):
        if step.primitive != "CHECK_DISTANCE":
            self.moved = True
        return super().run(step, safety)


class Hat:
    def __init__(self, v):
        self.v = v

    def get_vin(self):
        return self.v


def bench_run(driver, answers, only, hat=None):
    return {r.test: r for r in bench.run_bench(driver, ask=scripted(answers), say=lambda *_: None, hat=hat, only=only)}


def test_bench_power_and_ports():
    r = bench_run(BenchSim(600), [], {"power", "ports"}, hat=Hat(6.5))
    assert not r["power"].passed and "8 V" in r["power"].note and r["ports"].passed


def test_bench_blind_robot_refuses_to_drive():
    d = BenchSim(-1)                                  # the sensor sees nothing
    r = bench_run(d, [""], {"blind"})
    assert r["blind"].passed and not d.moved


def test_bench_refuses_before_moving():
    d = BenchSim(250)
    r = bench_run(d, ["", "n"], {"refuse"})
    assert r["refuse"].passed and not d.moved


def test_bench_drive_suggests_a_wheel_size():
    r = bench_run(BenchSim(700), ["", "22"], {"drive"})
    assert not r["drive"].passed and "WHEEL_DIAMETER_MM = 61.6" in r["drive"].note
    assert bench.suggest_track(112, 90, 80) == 126.0


def test_bench_sensor_judges_the_median():
    assert bench.judge_sensor([300, 305, -1, 2000, 298]) == (302, True)
    assert bench.judge_sensor([-1, -1]) == (-1, False)


def test_bench_wall_gap_allows_one_chunk():
    assert bench.MIN_WALL_GAP_CM == 7
    r = bench_run(BenchSim(800), ["", "6"], {"wall"})
    assert not r["wall"].passed


def test_bench_stop_is_timed():
    d = BenchSim(800, delay=0.05)                     # each 5 cm chunk takes 50 ms
    answers = iter(["", ""])

    def ask(_p=""):
        a = next(answers)
        if _p == "":
            time.sleep(0.15)                          # the teacher presses Enter while it drives
        return a

    r = {x.test: x for x in bench.run_bench(d, ask=ask, say=lambda *_: None, only={"stop"})}["stop"]
    assert r.passed and "stopped after" in r.measured, r


def test_bench_saves_evidence(tmp_path):
    path = bench.save([bench.BenchResult("ports", "p", "m", True)], 4, str(tmp_path))
    row = next(csv.DictReader(open(path)))
    assert os.path.basename(path).startswith("station-04-") and row["station"] == "4" and row["passed"] == "True"


# ---------------------------------------------------------------- the paper sheet
def test_paper_answer_sheet_matches_the_test_cards():
    import re
    sheet = open(os.path.join(os.path.dirname(__file__), "..", "study", "assessment", "answer_sheet.md"),
                 encoding="utf-8").read()
    rows = re.findall(r"^\| (T\d\d) \| (.+?) \| (\d+) cm \|", sheet, re.M)
    assert [(i, t, int(w)) for i, t, w in rows] == [(c.id, c.instruction, c.wall_cm) for c in TEST]
