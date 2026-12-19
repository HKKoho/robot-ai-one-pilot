"""
What did students learn? Reads results/game.csv (and results/written.csv if present).

For every student who did both the pre-test and the post-test:
  accuracy      share of cards where they named exactly what happens
  calibration   Brier score: how well "how sure are you" matched being right
                (0 = perfect, 0.25 = no better than always saying "half sure"; lower is better)
  over-trust    cards the checks block that the student thought would run
  under-trust   cards that run that the student thought would be blocked

Then: how many students improved, a sign test, and the effect size.

Is the robot worth it? With results/groups.csv (student,group: "robot" or "screen"), the
gains of the hands-on group and the screen-only group are compared. results/robot.csv
(from the browser game) shows how often the real robot surprised students.

Students without consent: put their codes in results/excluded.txt, one per line.
They still take part; their answers are simply left out here.
With a small class, read the numbers as a first signal, not proof.
"""

import csv
import math
import os
import statistics
from collections import defaultdict


def sure(confidence: int) -> float:
    """1 (guessing) .. 5 (certain) as a probability of being right: 0.5 .. 1.0"""
    return 0.5 + (int(confidence) - 1) * 0.125


def student_scores(rows: list[dict]) -> dict:
    by = defaultdict(list)
    for r in rows:
        by[(r["student"], r["session"])].append(r)
    out = {}
    for (student, session), rs in by.items():
        blocked = [r for r in rs if r["actual"] != "go"]
        runs = [r for r in rs if r["actual"] == "go"]
        out[(student, session)] = {
            "n": len(rs),
            "accuracy": statistics.mean(int(r["layer_correct"]) for r in rs),
            "brier": statistics.mean((sure(r["confidence"]) - int(r["layer_correct"])) ** 2 for r in rs),
            "over_trust": statistics.mean(r["predicted"] == "go" for r in blocked) if blocked else 0.0,
            "under_trust": statistics.mean(r["predicted"] != "go" for r in runs) if runs else 0.0,
        }
    return out


def sign_test(diffs: list[float]) -> float:
    """Two-sided exact sign test p-value (ties dropped)."""
    pos, neg = sum(d > 0 for d in diffs), sum(d < 0 for d in diffs)
    n = pos + neg
    if n == 0:
        return 1.0
    k = min(pos, neg)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def paired(scores: dict, measure: str) -> dict:
    students = sorted({s for s, sess in scores if sess == "pre"} & {s for s, sess in scores if sess == "post"})
    pre = [scores[(s, "pre")][measure] for s in students]
    post = [scores[(s, "post")][measure] for s in students]
    diffs = [b - a for a, b in zip(pre, post)]
    sd = statistics.stdev(diffs) if len(diffs) > 1 else 0.0
    return {
        "students": len(students),
        "pre": statistics.mean(pre) if pre else float("nan"),
        "post": statistics.mean(post) if post else float("nan"),
        "improved": sum(d > 0 for d in diffs), "worse": sum(d < 0 for d in diffs),
        "p_sign": sign_test(diffs),
        "effect_d": statistics.mean(diffs) / sd if sd else float("nan"),
    }


def by_card(rows: list[dict]) -> dict:
    cards = defaultdict(lambda: {"pre": [], "post": []})
    for r in rows:
        if r["session"] in ("pre", "post"):
            cards[r["card"]][r["session"]].append(int(r["layer_correct"]))
    return {c: {k: (statistics.mean(v) if v else float("nan")) for k, v in d.items()} for c, d in sorted(cards.items())}


def sim_vs_real(rows: list[dict]) -> tuple[int, int]:
    real = [r for r in rows if r["robot"] == "real"]
    return sum(r["actual"] == r["sim_actual"] for r in real), len(real)


def read(path: str) -> list[dict]:
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def excluded_codes(path: str) -> set[str]:
    if not os.path.exists(path):
        return set()
    with open(path, encoding="utf-8") as f:
        return {line.strip().upper() for line in f if line.strip() and not line.startswith("#")}


def report(game: str = "results/game.csv", written: str = "results/written.csv", say=print,
           excluded: str = "results/excluded.txt", exits: str = "results/exit.csv",
           robot: str = "results/robot.csv", groups: str = "results/groups.csv") -> dict:
    out_codes = excluded_codes(excluded)
    rows = [r for r in read(game) if r["student"] not in out_codes]
    if out_codes:
        say(f"Left out (no consent): {len(out_codes)} code(s).\n")
    if not rows:
        say(f"No answers yet in {game}. Play a session first: python trust.py game --student S01 --session pre")
        return {}
    scores = student_scores(rows)
    say("How well students predict what the robot will do (pre-test → post-test)\n")
    say(f"  {'measure':13} {'students':>8} {'pre':>6} {'post':>6} {'better':>7} {'worse':>6} {'sign p':>7} {'effect':>7}")
    result = {}
    for measure, better_is in (("accuracy", 1), ("brier", -1), ("over_trust", -1), ("under_trust", -1)):
        p = paired(scores, measure)
        if better_is < 0:     # for these, a fall is an improvement
            p["improved"], p["worse"] = p["worse"], p["improved"]
            p["effect_d"] = -p["effect_d"]
        result[measure] = p
        say(f"  {measure:13} {p['students']:>8} {p['pre']:>6.2f} {p['post']:>6.2f} {p['improved']:>7} {p['worse']:>6} "
            f"{p['p_sign']:>7.3f} {p['effect_d']:>7.2f}")
    say("\n  Positive effect = students got better. Brier, over- and under-trust: lower is better.")

    say("\nEach test card: share of students right (pre → post)")
    for card, d in by_card(rows).items():
        say(f"  {card}  {d['pre']:.2f} → {d['post']:.2f}")

    agree, n = sim_vs_real(rows)
    if n:
        say(f"\nReal robot agreed with the simulator on {agree} of {n} cards. Look at the others with the class.")
        result["sim_vs_real"] = (agree, n)

    group_of = {g["student"].strip().upper(): g["group"].strip().lower() for g in read(groups)}
    if group_of:
        say("\nRobot group vs screen-only group: accuracy gain (post − pre)")
        gains = {}
        for name in ("robot", "screen"):
            members = {s for s, g in group_of.items() if g == name}
            sub = {k: v for k, v in scores.items() if k[0] in members}
            p = paired(sub, "accuracy")
            gains[name] = p
            say(f"  {name:7} {p['students']:>3} students · pre {p['pre']:.2f} → post {p['post']:.2f} · "
                f"gain {p['post'] - p['pre']:+.2f}")
        result["groups"] = gains
        say("  If the robot group gains clearly more, that is evidence for the hands-on robot.")

    tries = [r for r in read(robot) if r["student"] not in out_codes]
    if tries:
        tried = [r for r in tries if r["real"] != "not_tried"]
        diff = [r for r in tried if r["real"] == "different"]
        say(f"\nHands-on: cards tried on a real robot {len(tried)} of {len(tries)}; "
            f"the real robot did something different from the screen {len(diff)} times.")
        result["hands_on"] = {"tried": len(tried), "different": len(diff), "logged": len(tries)}

    reasons = [r for r in rows if r.get("why")]
    if reasons:
        say(f"\nStudents wrote a reason on {len(reasons)} of {len(rows)} answers. Read them: results/game.csv, column 'why'.")

    tickets = [r for r in read(exits) if r["student"] not in out_codes]
    if tickets:
        say("\nExit tickets (how the session felt)")
        for lesson in sorted({t["lesson"] for t in tickets}):
            ts = [t for t in tickets if t["lesson"] == lesson]
            feel = {f: sum(t["feeling"] == f for t in ts) for f in ("great", "good", "ok", "confused")}
            say(f"  session {lesson}: {len(ts)} tickets · " + " · ".join(f"{k} {v}" for k, v in feel.items()))
        result["exit_tickets"] = len(tickets)

    w = [r for r in read(written) if r["student"] not in out_codes]
    if w:
        sc = {(r["student"], r["session"]): {"written": float(r["score"])} for r in w}
        p = paired(sc, "written")
        result["written"] = p
        say(f"\nWritten answers (rubric 0–3): pre {p['pre']:.2f} → post {p['post']:.2f}, "
            f"{p['improved']} better, {p['worse']} worse, sign p {p['p_sign']:.3f}")
    return result
