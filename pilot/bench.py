"""
Bench test: does the real robot keep the promises the code makes?

A teacher runs this once per robot, with a ruler, a box and the robot on the floor.
Each test says what the code promises, measures what the robot does, and saves
PASS or FAIL to evidence/bench/. Nothing here changes config.py: it only suggests.

The promises tested:
  power     the Build HAT gets enough voltage to drive the motors properly
  ports     the motors and the distance sensor are found
  sensor    the distance sensor reads a box at 30 cm correctly
  blind     with nothing in sight, the robot refuses to drive forward
  drive     "forward 20" drives 20 cm
  turn      "turn left 90" turns 90°
  refuse    with a box too close, the robot refuses BEFORE moving
  wall      a box put in its path while it drives makes it stop in time
  stop      pressing Enter (the Director's stop) stops it within half a second
"""

import csv
import os
import statistics
import threading
import time
from dataclasses import asdict, dataclass

from rai1j.driver import CHUNK_CM
from rai1j.safety import SAFE_GAP_MM
from rai1j.state import Step

from .outcome import make_robot

MIN_VOLTS = 7.2                      # the Build HAT's motors need about 8 V
SENSOR_TOLERANCE_MM = 20
DRIVE_TOLERANCE_CM = 1.5
TURN_TOLERANCE_DEG = 10
MIN_WALL_GAP_CM = SAFE_GAP_MM / 10 - CHUNK_CM   # checked every 5 cm, so up to 5 cm under the 12 cm promise
MAX_STOP_SECONDS = 0.5


@dataclass
class BenchResult:
    test: str
    promise: str
    measured: str
    passed: bool
    note: str = ""


def judge_sensor(readings_mm: list[int], true_mm: int = 300) -> tuple[int, bool]:
    good = [r for r in readings_mm if r is not None and r >= 0]
    if not good:
        return -1, False
    median = int(statistics.median(good))
    return median, abs(median - true_mm) <= SENSOR_TOLERANCE_MM


def suggest_wheel(current_mm: float, asked_cm: float, measured_cm: float) -> float:
    """Drove too far = the wheel is bigger than config says."""
    return round(current_mm * measured_cm / asked_cm, 1)


def suggest_track(current_mm: float, asked_deg: float, measured_deg: float) -> float:
    """Turned too little = the wheels are further apart than config says."""
    return round(current_mm * asked_deg / measured_deg, 1)


def _number(ask, prompt: str) -> float | None:
    while True:
        text = ask(prompt).strip().replace(",", ".")
        if text.lower() in ("s", "skip"):
            return None
        try:
            return float(text)
        except ValueError:
            pass


def _yes(ask, prompt: str) -> bool:
    return ask(prompt).strip().lower().startswith("y")


def run_bench(driver, ask=input, say=print, hat=None, wheel_mm: float = 56, track_mm: float = 112,
              only: set[str] | None = None) -> list[BenchResult]:
    results: list[BenchResult] = []

    def wanted(name):
        return only is None or name in only

    def robot():
        return make_robot(driver)

    def instruct(text):
        return robot().instruct(text)

    say("\nBench test. You need: a ruler or tape measure, a box, and 1 m of clear floor.")
    say("Type a number when asked, or 's' to skip a test. Keep a hand near the robot.\n")

    if wanted("power") and hat is not None:
        v = hat.get_vin()
        results.append(BenchResult("power", f"Build HAT gets at least {MIN_VOLTS} V", f"{v:.1f} V", v >= MIN_VOLTS,
                                   "" if v >= MIN_VOLTS else "use the 8 V supply or charge the battery pack"))

    if wanted("ports"):
        caps = driver.capabilities
        ok = {"drive_motors", "distance_sensor"} <= caps
        results.append(BenchResult("ports", "motors on A and B, distance sensor on C", ", ".join(sorted(caps)), ok))

    if wanted("sensor"):
        ask("SENSOR: put the box exactly 30 cm from the front of the distance sensor. Press Enter. ")
        readings = []
        for _ in range(5):
            readings.append(driver.read_distance())
            time.sleep(0.1)
        median, ok = judge_sensor(readings)
        results.append(BenchResult("sensor", f"reads 300 mm ± {SENSOR_TOLERANCE_MM}", f"{median} mm (readings {readings})",
                                   ok, "" if ok else "check the sensor faces straight ahead and the box is flat"))

    if wanted("blind"):
        ask("BLIND: point the robot at open space, nothing within 2 m. Press Enter. ")
        r = instruct("forward 10")
        refused = not r.ok and not r.ran[1:]
        results.append(BenchResult("blind", "refuses to drive when it sees nothing", r.message, refused,
                                   "a robot that cannot see must not drive forward"))

    if wanted("drive"):
        ask("DRIVE: put the box 70 cm in front. Mark where the robot's front is. Press Enter to drive 20 cm. ")
        r = instruct("forward 20")
        cm = _number(ask, "  How far did it drive? (cm) ") if r.ok else None
        if cm is not None:
            ok = abs(cm - 20) <= DRIVE_TOLERANCE_CM
            results.append(BenchResult("drive", f"drives 20 cm ± {DRIVE_TOLERANCE_CM}", f"{cm} cm", ok,
                                       "" if ok else f"set WHEEL_DIAMETER_MM = {suggest_wheel(wheel_mm, 20, cm)} in config.py"))
        elif not r.ok:
            results.append(BenchResult("drive", "drives 20 cm", r.message, False, "it did not drive: run the sensor test"))

    if wanted("turn"):
        ask("TURN: mark the direction the robot faces. Press Enter to turn left 90°. ")
        instruct("turn left 90")
        deg = _number(ask, "  How many degrees did it turn? ")
        if deg:
            ok = abs(deg - 90) <= TURN_TOLERANCE_DEG
            results.append(BenchResult("turn", f"turns 90° ± {TURN_TOLERANCE_DEG}", f"{deg}°", ok,
                                       "" if ok else f"set TRACK_WIDTH_MM = {suggest_track(track_mm, 90, deg)} in config.py"))

    if wanted("refuse"):
        ask("REFUSE: put the box 25 cm in front. Press Enter, then watch the wheels. ")
        r = instruct("forward 20")
        moved = _yes(ask, "  Did the wheels move at all? (y/n) ")
        ok = not r.ok and not moved
        results.append(BenchResult("refuse", "refuses BEFORE moving when the box is too close",
                                   f"{r.message}; wheels moved: {'yes' if moved else 'no'}", ok))

    if wanted("wall"):
        ask("WALL: put the box 80 cm in front. Hold a second box beside the robot.\n"
            "  Press Enter: as it drives, put the second box about 25 cm in front of it. ")
        r = instruct("forward 50")
        seen = driver.read_distance()
        gap = _number(ask, "  Gap between the robot's front and the box now? (cm, 0 if it touched) ")
        if gap is not None:
            ok = gap >= MIN_WALL_GAP_CM
            results.append(BenchResult("wall", f"stops at least {MIN_WALL_GAP_CM:g} cm away (promise {SAFE_GAP_MM // 10} cm, "
                                       f"checked every {CHUNK_CM} cm)", f"{gap} cm (sensor {seen} mm); {r.message}", ok,
                                       "" if ok else "it stopped too late: do not use this robot until fixed"))

    if wanted("stop"):
        ask("STOP: put the box 80 cm in front. Press Enter to start; press Enter AGAIN to stop it. ")
        robot_ = robot()
        done = {}
        started = time.monotonic()

        def go():   # since=started: a stop pressed very early is kept, not wiped by the new plan
            done["result"] = robot_.act([Step("CHECK_DISTANCE"), Step("DRIVE_FORWARD", {"cm": 50})], since=started)
            done["at"] = time.monotonic()

        t = threading.Thread(target=go, daemon=True)
        t.start()
        ask("")
        pressed = time.monotonic()
        robot_.safety.trigger_estop("bench: Director pressed stop")
        t.join(timeout=5)
        driver.stop()
        if "at" not in done:
            results.append(BenchResult("stop", f"stops within {MAX_STOP_SECONDS} s", "did not stop within 5 s", False,
                                       "do not use this robot until fixed"))
        else:
            secs = max(0.0, done["at"] - pressed)
            ran = done["result"].ran
            finished = done["result"].ok
            ok = secs <= MAX_STOP_SECONDS and not finished
            results.append(BenchResult("stop", f"stops within {MAX_STOP_SECONDS} s", f"{secs:.2f} s; {ran[-1] if ran else 'no move'}",
                                       ok, "it finished the move before you pressed: try again sooner" if finished else ""))

    say("\nResults")
    for r in results:
        say(f"  {'PASS' if r.passed else 'FAIL'}  {r.test:7} {r.measured}" + (f"\n                 → {r.note}" if r.note else ""))
    return results


def save(results: list[BenchResult], station: int, folder: str = "evidence/bench") -> str:
    os.makedirs(folder, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M")
    path = os.path.join(folder, f"station-{station:02d}-{stamp}.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["station", "date"] + list(BenchResult.__dataclass_fields__))
        w.writeheader()
        for r in results:
            w.writerow({"station": station, "date": stamp, **asdict(r)})
    return path
