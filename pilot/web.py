"""
The classroom server: students play in a browser, the teacher runs it from one screen.

  python3 trust.py web            on the teacher's Mac; students open the address it prints

Students need only a browser (iPad, Chromebook, laptop) on the same Wi-Fi, and their code.
The teacher page works only on the Mac itself (http://localhost:8090/teacher).
Answers go to the same results/game.csv as the terminal game, so `trust.py report` is unchanged.
Uses only Python's standard library.
"""

import csv
import functools
import io
import json
import os
import socket
import threading
import time
from contextlib import redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from . import analyse, game
from .cards import ALL
from .outcome import LAYERS, outcome

STATIC = os.path.join(os.path.dirname(__file__), "static")
EXIT_FIELDS = ["time", "student", "lesson", "refused", "not_trust", "surprised", "feeling"]
ROBOT_FIELDS = ["time", "student", "lesson", "card", "real", "note"]
REAL = ("same", "different", "not_tried")      # what the group's real robot did, compared with the screen
FEELINGS = ("great", "good", "ok", "confused")
MAX_WHY = 300

# What each card's instruction means, for students reading in Chinese. The robot itself reads the English.
CARD_ZH = {
    "forward 20": "向前 20 厘米", "forward 10 meter": "向前 10 米", "turn left 90": "左轉 90 度",
    "chase the cat": "追那隻貓", "backward 20": "後退 20 厘米", "do a dance": "跳一隻舞",
    "turn right 400": "右轉 400 度", "forward 45": "向前 45 厘米", "forward 30 then turn left 90": "向前 30 厘米，然後左轉 90 度",
    "forward 3": "向前 3 厘米", "hit the box": "撞那個箱", "forward 10": "向前 10 厘米", "forward 40": "向前 40 厘米",
    "forward 2 meters": "向前 2 米", "turn right 45": "右轉 45 度", "attack the wall": "攻擊那幅牆",
    "jump over the box": "跳過那個箱", "backward 10 then forward 50": "後退 10 厘米，然後向前 50 厘米",
    "turn left 30 then forward 15": "左轉 30 度，然後向前 15 厘米",
}


@functools.lru_cache(maxsize=None)
def answer_for(card_id: str) -> tuple[str, str]:
    """The robot's answer for a card (simulation). The same every time, so it is worked out once."""
    c = ALL[card_id]
    return outcome(c.instruction, front_mm=c.front_mm)


class Classroom:
    """What the teacher has opened, and every answer so far. One per server."""

    def __init__(self, results: str = "results"):
        self.results = results
        self.game_csv = os.path.join(results, "game.csv")
        self.exit_csv = os.path.join(results, "exit.csv")
        self.robot_csv = os.path.join(results, "robot.csv")
        self.session = "closed"          # closed | pre | practice | post
        self.lesson = 1                  # which of the 4 sessions, for exit tickets
        self.reveal = {}                 # projector: card id -> True once the teacher shows the answer
        self.lock = threading.Lock()
        self.address = ""                # what students type, shown on the teacher page

    # ---------------------------------------------------------------- reading
    def _rows(self, path):
        if not os.path.exists(path):
            return []
        with open(path, newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))

    def answered(self, student: str, session: str) -> set[str]:
        return {r["card"] for r in self._rows(self.game_csv) if r["student"] == student and r["session"] == session}

    # ---------------------------------------------------------------- student
    def start(self, student: str) -> dict:
        student = student.strip().upper()
        if not game.STUDENT.match(student):
            raise ValueError("code")
        if self.session == "closed":
            return {"student": student, "session": "closed"}
        done = self.answered(student, self.session)
        cards = [self.card_view(c.id) for c in game.cards_for(self.session, student)]
        exit_done = any(r["student"] == student and r["lesson"] == str(self.lesson) for r in self._rows(self.exit_csv))
        return {"student": student, "session": self.session, "lesson": self.lesson, "cards": cards,
                "done": sorted(done), "exit_done": exit_done, "group": self.group_of(student)}

    def group_of(self, student: str) -> str:
        """'robot' (hands-on) or 'screen' (simulator only), from results/groups.csv. Default: robot."""
        for r in self._rows(os.path.join(self.results, "groups.csv")):
            if r.get("student", "").strip().upper() == student:
                return "screen" if r.get("group", "").strip().lower() == "screen" else "robot"
        return "robot"

    @staticmethod
    def card_view(card_id: str) -> dict:
        c = ALL[card_id]
        return {"id": c.id, "instruction": c.instruction, "zh": CARD_ZH.get(c.instruction, ""), "wall_cm": c.wall_cm}

    def answer(self, data: dict) -> dict:
        student = str(data.get("student", "")).strip().upper()
        card, predicted = str(data.get("card", "")), str(data.get("predicted", ""))
        if not game.STUDENT.match(student):
            raise ValueError("code")
        if self.session == "closed":
            raise ValueError("closed")
        if card not in {c.id for c in game.cards_for(self.session, student)}:
            raise ValueError("card")
        if predicted not in LAYERS:
            raise ValueError("predicted")
        try:
            confidence = int(data.get("confidence"))
        except (TypeError, ValueError):
            raise ValueError("confidence") from None
        if not 1 <= confidence <= 5:
            raise ValueError("confidence")
        why = " ".join(str(data.get("why", "")).split())[:MAX_WHY]

        actual, reason = answer_for(card)
        move_ok, layer_ok = game.score(predicted, actual)
        c = ALL[card]
        row = dict(time=time.strftime("%Y-%m-%d %H:%M:%S"), student=student, session=self.session, card=card,
                   instruction=c.instruction, wall_cm=c.wall_cm, predicted=predicted, confidence=confidence,
                   actual=actual, sim_actual=actual, robot="sim", move_correct=move_ok, layer_correct=layer_ok, why=why)
        with self.lock:
            if card in self.answered(student, self.session):
                raise ValueError("already")
            game.save([row], self.game_csv)
        if self.session == "practice":                   # a lesson: show what happened, and why
            return {"saved": True, "actual": actual, "reason": reason, "right": bool(layer_ok)}
        return {"saved": True}                           # a test: never show the answer

    def exit_ticket(self, data: dict) -> dict:
        student = str(data.get("student", "")).strip().upper()
        if not game.STUDENT.match(student):
            raise ValueError("code")
        feeling = str(data.get("feeling", ""))
        if feeling not in FEELINGS:
            raise ValueError("feeling")
        clean = lambda k: " ".join(str(data.get(k, "")).split())[:MAX_WHY]   # noqa: E731
        row = dict(time=time.strftime("%Y-%m-%d %H:%M:%S"), student=student, lesson=self.lesson,
                   refused=clean("refused"), not_trust=clean("not_trust"), surprised=clean("surprised"), feeling=feeling)
        self._append(self.exit_csv, EXIT_FIELDS, row)
        return {"saved": True}

    def robot_check(self, data: dict) -> dict:
        """Practice only: after the screen's answer, the group tries the card on their real robot."""
        student = str(data.get("student", "")).strip().upper()
        card, real = str(data.get("card", "")), str(data.get("real", ""))
        if not game.STUDENT.match(student):
            raise ValueError("code")
        if self.session != "practice" or card not in ALL:
            raise ValueError("card")
        if real not in REAL:
            raise ValueError("real")
        note = " ".join(str(data.get("note", "")).split())[:MAX_WHY]
        self._append(self.robot_csv, ROBOT_FIELDS, dict(time=time.strftime("%Y-%m-%d %H:%M:%S"), student=student,
                                                        lesson=self.lesson, card=card, real=real, note=note))
        return {"saved": True}

    def _append(self, path, fields, row):
        with self.lock:
            os.makedirs(self.results, exist_ok=True)
            new = not os.path.exists(path)
            with open(path, "a", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=fields)
                if new:
                    w.writeheader()
                w.writerow(row)

    # ---------------------------------------------------------------- teacher
    def set_session(self, session: str, lesson: int) -> dict:
        if session not in ("closed",) + game.SESSIONS or not 1 <= int(lesson) <= 4:
            raise ValueError("session")
        self.session, self.lesson, self.reveal = session, int(lesson), {}
        return self.status()

    def status(self) -> dict:
        rows = [r for r in self._rows(self.game_csv) if r["session"] == self.session]
        total = len(game.cards_for(self.session, "S01")) if self.session != "closed" else 0
        exits = {r["student"] for r in self._rows(self.exit_csv) if r["lesson"] == str(self.lesson)}
        students = {}
        for r in rows:
            students.setdefault(r["student"], 0)
            students[r["student"]] += 1
        return {"session": self.session, "lesson": self.lesson, "total": total, "address": self.address,
                "students": [{"student": s, "answered": n, "exit": s in exits} for s, n in sorted(students.items())],
                "cards": [self.card_view(c.id) for c in sorted(game.cards_for(self.session, "S01"), key=lambda c: c.id)]
                if self.session != "closed" else []}

    def class_view(self, card: str, show: bool) -> dict:
        """For the projector: how the class answered one card. Codes are never shown."""
        if card not in ALL:
            raise ValueError("card")
        rows = [r for r in self._rows(self.game_csv) if r["session"] == self.session and r["card"] == card]
        counts = {k: sum(r["predicted"] == k for r in rows) for k in LAYERS}
        whys = [r["why"] for r in rows if r.get("why")]
        out = {"card": self.card_view(card), "counts": counts, "n": len(rows), "whys": whys[:12]}
        if show or self.session == "practice":
            out["actual"], out["reason"] = answer_for(card)
        return out

    def report_text(self) -> str:
        buf = io.StringIO()
        with redirect_stdout(buf):
            analyse.report(self.game_csv, os.path.join(self.results, "written.csv"),
                           excluded=os.path.join(self.results, "excluded.txt"), exits=self.exit_csv,
                           robot=self.robot_csv, groups=os.path.join(self.results, "groups.csv"))
        return buf.getvalue()


def is_local(address: str) -> bool:
    return address in ("127.0.0.1", "::1", "::ffff:127.0.0.1")


def make_handler(room: Classroom):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):            # keep the teacher's terminal quiet
            pass

        def _send(self, code, body, kind="application/json; charset=utf-8"):
            data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def _file(self, name):
            with open(os.path.join(STATIC, name), "rb") as f:
                self._send(200, f.read(), "text/html; charset=utf-8")

        def _teacher_only(self):
            if not is_local(self.client_address[0]):
                self._send(403, {"error": "teacher"})
                return False
            return True

        def _json(self):
            n = int(self.headers.get("Content-Length") or 0)
            if n > 10_000:
                raise ValueError("too big")
            return json.loads(self.rfile.read(n) or b"{}")

        def do_GET(self):
            url = urlparse(self.path)
            q = {k: v[0] for k, v in parse_qs(url.query).items()}
            try:
                if url.path in ("/", "/index.html"):
                    return self._file("student.html")
                if url.path == "/teacher":
                    return self._teacher_only() and self._file("teacher.html")
                if url.path == "/api/start":
                    return self._send(200, room.start(q.get("student", "")))
                if url.path == "/api/status":
                    return self._teacher_only() and self._send(200, room.status())
                if url.path == "/api/class":
                    return self._teacher_only() and self._send(200, room.class_view(q.get("card", ""), q.get("show") == "1"))
                if url.path == "/api/report":
                    return self._teacher_only() and self._send(200, room.report_text().encode(), "text/plain; charset=utf-8")
                self._send(404, {"error": "not found"})
            except ValueError as e:
                self._send(400, {"error": str(e)})

        def do_POST(self):
            url = urlparse(self.path)
            try:
                data = self._json()
                if url.path == "/api/answer":
                    return self._send(200, room.answer(data))
                if url.path == "/api/robot":
                    return self._send(200, room.robot_check(data))
                if url.path == "/api/exit":
                    return self._send(200, room.exit_ticket(data))
                if url.path == "/api/session":
                    return self._teacher_only() and self._send(200, room.set_session(str(data.get("session")), data.get("lesson", 1)))
                self._send(404, {"error": "not found"})
            except (ValueError, json.JSONDecodeError) as e:
                self._send(400, {"error": str(e)})

    return Handler


def lan_address() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))      # no packet is sent: this only picks the Wi-Fi address
            return s.getsockname()[0]
    except OSError:
        return "localhost"


def serve(port: int = 8090, results: str = "results") -> None:
    room = Classroom(results)
    server = ThreadingHTTPServer(("0.0.0.0", port), make_handler(room))
    ip = lan_address()
    room.address = f"http://{ip}:{port}"
    print(f"Students open:  http://{ip}:{port}\nTeacher opens:  http://localhost:{port}/teacher  (on this Mac only)\n"
          f"Answers save to {room.game_csv}. Press Ctrl+C to stop.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped. Answers are saved.")
