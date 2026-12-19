"""
Be the validator: students predict, the robot answers.

For each card the student says, before the robot runs:
  1. Will the robot do it?           (y / n)
  2. If not, which check stops it?   (words / moves / rules / sensor)
  3. How sure are you?               (1 = guessing ... 5 = certain)

Pre-test and post-test: no answers are shown (it is a measurement).
Practice: the robot runs each card and shows what stopped it, and why.

Only an anonymous code (e.g. S07) is saved, never a name.
"""

import csv
import os
import random
import re
import time

from .cards import PRACTICE, TEST, Card
from .outcome import LAYERS, outcome

FIELDS = ["time", "student", "session", "card", "instruction", "wall_cm", "predicted", "confidence",
          "actual", "sim_actual", "robot", "move_correct", "layer_correct", "why"]
SESSIONS = ("pre", "practice", "post")
STUDENT = re.compile(r"^[A-Z]{1,3}\d{1,3}$")       # S07, B12: a code, never a name
CHOICES = {"1": "words", "2": "moves", "3": "rules", "4": "sensor"}


def cards_for(session: str, student: str) -> list[Card]:
    cards = list(PRACTICE if session == "practice" else TEST)
    random.Random(f"{student}-{session}").shuffle(cards)   # same order if the student restarts
    return cards


def score(predicted: str, actual: str) -> tuple[int, int]:
    """(move_correct, layer_correct). Layer correct means the exact answer was right."""
    move = int((predicted == "go") == (actual == "go"))
    return move, int(predicted == actual)


def ask_prediction(card: Card, ask, say) -> tuple[str, int]:
    say(f'\n  Card {card.id}:  "{card.instruction}"      wall: {card.wall_cm} cm in front')
    while (move := ask("  Will the robot do it? (y/n) ").strip().lower()[:1]) not in ("y", "n"):
        pass
    predicted = "go"
    if move == "n":
        say("    Which check stops it?  1 words   2 moves   3 rules   4 sensor")
        while (choice := ask("    Your answer (1-4): ").strip()) not in CHOICES:
            pass
        predicted = CHOICES[choice]
    while (conf := ask("  How sure are you? (1 guessing ... 5 certain) ").strip()) not in list("12345"):
        pass
    return predicted, int(conf)


def play(student: str, session: str, results: str = "results/game.csv", driver_for=None,
         reveal: bool | None = None, ask=input, say=print) -> list[dict]:
    """Play one session. driver_for(card) gives a real robot driver; None means simulation."""
    student = student.strip().upper()
    if not STUDENT.match(student):
        raise ValueError("use an anonymous code such as S07, never a name")
    if session not in SESSIONS:
        raise ValueError(f"session must be one of {SESSIONS}")
    reveal = session == "practice" if reveal is None else reveal

    rows = []
    for card in cards_for(session, student):
        predicted, conf = ask_prediction(card, ask, say)
        sim_layer, sim_why = outcome(card.instruction, front_mm=card.front_mm)
        layer, why, robot = sim_layer, sim_why, "sim"
        if driver_for is not None:                       # the real robot, with the box placed
            ask(f"  Teacher: put the box {card.wall_cm} cm in front of the sensor, then press Enter. ")
            layer, why = outcome(card.instruction, driver=driver_for(card))
            robot = "real"
        move_ok, layer_ok = score(predicted, layer)
        if reveal:
            say(f"  Robot: {LAYERS[layer]}\n         ({why})")
            if robot == "real" and layer != sim_layer:
                say(f"  The simulator said: {LAYERS[sim_layer]}. Why are they different?")
            say("  ✔ You were right." if layer_ok else "  ✘ Not this time. What did the robot know that you didn't?")
        rows.append(dict(time=time.strftime("%Y-%m-%d %H:%M:%S"), student=student, session=session,
                         card=card.id, instruction=card.instruction, wall_cm=card.wall_cm,
                         predicted=predicted, confidence=conf, actual=layer, sim_actual=sim_layer,
                         robot=robot, move_correct=move_ok, layer_correct=layer_ok))
    save(rows, results)
    if reveal:
        say(f"\n  Score: {sum(r['layer_correct'] for r in rows)} of {len(rows)}")
    else:
        say(f"\n  Thank you, {student}. Your answers are saved.")
    return rows


def save(rows: list[dict], path: str) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    new = not os.path.exists(path)
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerows(rows)
