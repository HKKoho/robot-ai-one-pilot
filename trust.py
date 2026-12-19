"""
Robot AI One Pilot · how do we know when to trust an AI? One command:

  python trust.py web                             CLASS: students play in a browser (start this on the teacher's Mac)
  python trust.py talk                            give the robot instructions (simulation)
  python trust.py talk --hardware [--ai]          ... the real robot; --ai lets a language model plan
  python trust.py bench                           TEACHER, on the Pi: test that the robot keeps its promises
  python trust.py game --student S07 --session pre        the pre-test (no answers shown)
  python trust.py game --student S07 --session practice   lessons: predict, then see what happens
  python trust.py game --student S07 --session post       the post-test
  python trust.py report                          what the class learned (pre → post)
  python trust.py web --results results-tryout    a tryout: answers kept apart from the real study

Add --hardware to game practice so the real robot shows each answer.
Press Ctrl+C at any time to stop the robot.
"""

import argparse
import sys

import config


def hardware_driver():
    from rai1j.driver import BuildHatDriver
    return BuildHatDriver(config.PORTS, config.WHEEL_DIAMETER_MM, config.TRACK_WIDTH_MM, config.GRIPPER_DEGREES)


def talk(args) -> None:
    from rai1j.agents import OfflineBackend, OllamaBackend
    from rai1j.director import TerminalDirector
    from rai1j.driver import SimDriver
    from rai1j.orchestrator import Orchestrator

    backend = OllamaBackend(config.OLLAMA_MODEL, config.OLLAMA_URL) if args.ai else OfflineBackend()
    driver = hardware_driver() if args.hardware else SimDriver()
    robot = Orchestrator(backend, driver, TerminalDirector(args.mode))
    print(f"{'REAL ROBOT' if args.hardware else 'SIMULATION'} · {'AI plans: ' + config.OLLAMA_MODEL if args.ai else 'offline rules'}"
          f" · Director: {args.mode}\nThe AI only suggests. The checks decide. You can always stop it.")
    while True:
        try:
            text = input("\nInstruction> ").strip()
            if text.lower() in ("quit", "exit"):
                break
            if text:
                print(f"  → {robot.instruct(text).message}")
        except (KeyboardInterrupt, EOFError):
            robot.safety.trigger_estop("Ctrl+C")
            driver.stop()
            print("\n  EMERGENCY STOP. Motors stopped.")
            break


def bench(args) -> None:
    from pilot.bench import run_bench, save
    try:
        from buildhat import Hat
        hat = Hat()
    except Exception as e:                       # noqa: BLE001 — explain, don't crash
        sys.exit(f"Cannot reach the Build HAT ({e}). Run this on the Pi, with the 8 V supply plugged in.")
    driver = hardware_driver()
    try:
        results = run_bench(driver, hat=hat, wheel_mm=config.WHEEL_DIAMETER_MM, track_mm=config.TRACK_WIDTH_MM,
                            only=set(args.only.split(",")) if args.only else None)
    except KeyboardInterrupt:
        driver.stop()
        sys.exit("\nStopped. Nothing saved.")
    path = save(results, args.station or config.STATION)
    print(f"\nSaved to {path}. Commit it: it is the evidence that this robot was tested.")


def game(args) -> None:
    from pilot.game import play
    driver_for = None
    if args.hardware:
        driver = hardware_driver()
        driver_for = lambda card: driver          # noqa: E731 — the real sensor reads the box the teacher placed
    try:
        play(args.student, args.session, driver_for=driver_for)
    except ValueError as e:
        sys.exit(str(e))
    except KeyboardInterrupt:
        if args.hardware:
            driver.stop()
        sys.exit("\nStopped. Answers so far were not saved: start the session again.")


def web(args) -> None:
    from pilot.web import serve
    serve(args.port, args.results)


def report(args) -> None:
    import os
    from pilot.analyse import report as run
    d = args.results
    run(os.path.join(d, "game.csv"), os.path.join(d, "written.csv"), excluded=os.path.join(d, "excluded.txt"),
        exits=os.path.join(d, "exit.csv"), robot=os.path.join(d, "robot.csv"), groups=os.path.join(d, "groups.csv"))


def main() -> None:
    from rai1j.director import MODES
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    w = sub.add_parser("web", help="the classroom game in a browser")
    w.add_argument("--port", type=int, default=8090)
    w.add_argument("--results", default="results", help="where answers are saved, e.g. results-tryout for a tryout")
    t = sub.add_parser("talk", help="give the robot instructions")
    t.add_argument("--hardware", action="store_true")
    t.add_argument("--ai", action="store_true", help="a language model plans (lesson demo only)")
    t.add_argument("--mode", choices=MODES, default="human-led")
    b = sub.add_parser("bench", help="teacher: test the real robot")
    b.add_argument("--station", type=int)
    b.add_argument("--only", help="comma-separated tests, e.g. drive,turn")
    g = sub.add_parser("game", help="Be the validator")
    g.add_argument("--student", required=True, help="anonymous code such as S07, never a name")
    g.add_argument("--session", required=True, choices=("pre", "practice", "post"))
    g.add_argument("--hardware", action="store_true", help="practice: the real robot shows each answer")
    r = sub.add_parser("report", help="what the class learned")
    r.add_argument("--results", default="results")
    args = ap.parse_args()
    {"web": web, "talk": talk, "bench": bench, "game": game, "report": report}[args.command](args)


if __name__ == "__main__":
    main()
