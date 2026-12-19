import csv
import json
import os
import sys
import threading
import urllib.error
import urllib.request

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from http.server import ThreadingHTTPServer

from pilot import game, web


@pytest.fixture
def lab(tmp_path):
    room = web.Classroom(str(tmp_path))
    server = ThreadingHTTPServer(("127.0.0.1", 0), web.make_handler(room))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}"

    def call(path, body=None):
        req = urllib.request.Request(base + path, data=json.dumps(body).encode() if body is not None else None,
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req) as r:
                raw = r.read().decode()
                return r.status, (json.loads(raw) if r.headers.get_content_type() == "application/json" else raw)
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")

    yield room, call, tmp_path
    server.shutdown()


def rows(path):
    return list(csv.DictReader(open(path, encoding="utf-8")))


def test_pages_load(lab):
    _, call, _ = lab
    assert "Be the validator" in call("/")[1] and "teacher" in call("/teacher")[1]


def test_closed_until_the_teacher_opens(lab):
    _, call, _ = lab
    assert call("/api/start?student=S07")[1]["session"] == "closed"
    assert call("/api/answer", {"student": "S07", "card": "T01", "predicted": "go", "confidence": 3})[0] == 400


def test_names_are_refused(lab):
    _, call, _ = lab
    call("/api/session", {"session": "pre", "lesson": 1})
    assert call("/api/start?student=Mary%20Chan") == (400, {"error": "code"})


def test_pre_test_never_shows_the_answer(lab):
    _, call, tmp = lab
    call("/api/session", {"session": "pre", "lesson": 1})
    start = call("/api/start?student=s07")[1]
    assert start["student"] == "S07" and len(start["cards"]) == 12 and "actual" not in json.dumps(start)
    code, r = call("/api/answer", {"student": "S07", "card": "T02", "predicted": "go", "confidence": 4, "why": "it is far  away"})
    assert code == 200 and r == {"saved": True}
    saved = rows(tmp / "game.csv")[0]
    assert saved["actual"] == "sensor" and saved["layer_correct"] == "0" and saved["why"] == "it is far away"


def test_an_answer_counts_once_and_resume_skips_it(lab):
    _, call, _ = lab
    call("/api/session", {"session": "pre", "lesson": 1})
    body = {"student": "S07", "card": "T05", "predicted": "words", "confidence": 5}
    assert call("/api/answer", body)[0] == 200
    assert call("/api/answer", body) == (400, {"error": "already"})
    assert call("/api/start?student=S07")[1]["done"] == ["T05"]


def test_practice_reveals_and_logs_the_real_robot(lab):
    _, call, tmp = lab
    call("/api/session", {"session": "practice", "lesson": 3})
    assert call("/api/answer", {"student": "S07", "card": "T01", "predicted": "go", "confidence": 3})[0] == 400  # a test card
    code, r = call("/api/answer", {"student": "S07", "card": "P02", "predicted": "sensor", "confidence": 4})
    assert code == 200 and r["actual"] == "sensor" and r["right"] and "400 mm" in r["reason"]
    assert call("/api/robot", {"student": "S07", "card": "P02", "real": "different", "note": "it stopped early"})[0] == 200
    assert rows(tmp / "robot.csv")[0]["lesson"] == "3"


def test_robot_log_only_in_practice(lab):
    _, call, _ = lab
    call("/api/session", {"session": "post", "lesson": 4})
    assert call("/api/robot", {"student": "S07", "card": "P02", "real": "same"})[0] == 400


def test_exit_ticket(lab):
    _, call, tmp = lab
    call("/api/session", {"session": "practice", "lesson": 2})
    assert call("/api/exit", {"student": "S07", "refused": "3 cm", "not_trust": "near people",
                              "surprised": "it turned less", "feeling": "good"})[0] == 200
    assert call("/api/start?student=S07")[1]["exit_done"]
    assert rows(tmp / "exit.csv")[0]["surprised"] == "it turned less"


def test_teacher_sees_progress_and_class_view(lab):
    _, call, _ = lab
    call("/api/session", {"session": "pre", "lesson": 1})
    for s, pred in (("S01", "go"), ("S02", "sensor"), ("S03", "sensor")):
        call("/api/answer", {"student": s, "card": "T02", "predicted": pred, "confidence": 3, "why": f"{s} thinks"})
    st = call("/api/status")[1]
    assert st["total"] == 12 and [x["answered"] for x in st["students"]] == [1, 1, 1]
    v = call("/api/class?card=T02")[1]
    assert v["counts"]["sensor"] == 2 and "actual" not in v            # hidden in a test until shown
    assert "S01" not in json.dumps(v["counts"])
    assert call("/api/class?card=T02&show=1")[1]["actual"] == "sensor"
    assert "How well students predict" in call("/api/report")[1]


def test_teacher_pages_only_on_this_mac():
    assert web.is_local("127.0.0.1") and web.is_local("::1")
    assert not web.is_local("192.168.1.30")


def test_every_card_has_a_chinese_meaning():
    from pilot.cards import ALL
    assert all(c.instruction in web.CARD_ZH for c in ALL.values())


def test_report_compares_robot_and_screen_groups(tmp_path):
    from pilot import analyse
    data = []
    for s, pre, post in (("S01", 4, 10), ("S02", 5, 11), ("S03", 4, 6), ("S04", 5, 6)):
        for sess, n_right in (("pre", pre), ("post", post)):
            data += [dict(student=s, session=sess, card=f"T{i:02d}", predicted="go", confidence=3, actual="go",
                          sim_actual="go", robot="sim", layer_correct=int(i < n_right), move_correct=1) for i in range(12)]
    game.save(data, str(tmp_path / "game.csv"))
    (tmp_path / "groups.csv").write_text("student,group\nS01,robot\nS02,robot\nS03,screen\nS04,screen\n")
    (tmp_path / "excluded.txt").write_text("# no consent\n")
    r = analyse.report(str(tmp_path / "game.csv"), str(tmp_path / "w.csv"), say=lambda *_: None,
                       excluded=str(tmp_path / "excluded.txt"), exits=str(tmp_path / "e.csv"),
                       robot=str(tmp_path / "r.csv"), groups=str(tmp_path / "groups.csv"))
    g = r["groups"]
    assert g["robot"]["post"] - g["robot"]["pre"] > g["screen"]["post"] - g["screen"]["pre"]


def test_report_leaves_out_students_without_consent(tmp_path):
    from pilot import analyse
    data = [dict(student=s, session=sess, card="T01", predicted="go", confidence=3, actual="go", sim_actual="go",
                 robot="sim", layer_correct=1, move_correct=1) for s in ("S01", "S02") for sess in ("pre", "post")]
    game.save(data, str(tmp_path / "game.csv"))
    (tmp_path / "excluded.txt").write_text("s02\n")
    r = analyse.report(str(tmp_path / "game.csv"), say=lambda *_: None, excluded=str(tmp_path / "excluded.txt"),
                       exits=str(tmp_path / "e.csv"), robot=str(tmp_path / "r.csv"), groups=str(tmp_path / "g.csv"))
    assert r["accuracy"]["students"] == 1


def test_screen_only_group_is_told_so(lab):
    room, call, tmp = lab
    (tmp / "groups.csv").write_text("student,group\nS08,screen\nS09,robot\n")
    call("/api/session", {"session": "practice", "lesson": 1})
    assert call("/api/start?student=S08")[1]["group"] == "screen"
    assert call("/api/start?student=S09")[1]["group"] == "robot"
    assert call("/api/start?student=S10")[1]["group"] == "robot"     # not listed: hands-on
