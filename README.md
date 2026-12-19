# Robot AI One Pilot

**How do we know when to trust an AI? Students find out with a robot.**

> **REMEMBER STAY FOCUS.** This repo does two jobs and nothing else. Read [FOCUS.md](FOCUS.md) before adding anything.

| Job | | |
|---|---|---|
| **1. Prove the hardware** | Does the real LEGO robot keep the safety promises the code makes? | [HARDWARE.md](HARDWARE.md) |
| **2. Prove the learning** | After four sessions, do students judge better when to trust an AI, and how sure to be? | [study/](study/PROTOCOL.md) |

It is a focused testing version of [robot-ai-one-junior](https://github.com/HKKoho/robot-ai-one-junior): the same safety design, without the rest of the course.

## The trust robot

```
 instruction ─▶ AI suggests ─▶ words check ─▶ move list ─▶ rules check ─▶ sensor check ─▶ moves
                 (or rules)     "chase"? no    a real move?  5–50 cm?      wall too close?
                                                                                ▲
                                     the Director (a person) approves each move and can always stop it
                                     every step is written to the audit log BEFORE the motors move
```

The AI never moves the robot. It only suggests. The checks decide, and a person can always stop it.

## Start it in class (the teacher's Mac, Python 3.10+)

```bash
git clone https://github.com/HKKoho/robot-ai-one-pilot.git
cd robot-ai-one-pilot
python3.12 trust.py web          # the Mac's own python3 is 3.9: too old
```

- **Students** open the address it prints (e.g. `http://192.168.1.20:8090`) on any iPad, Chromebook or laptop on the same Wi-Fi, and type their code. Nothing to install.
- **The teacher** opens `http://localhost:8090/teacher` on the Mac: open the pre-test, a practice session or the post-test; see who has answered; show the class's answers on the projector; make the report.

Other commands: `python3.12 trust.py talk` (give the pretend robot instructions), `python3.12 -m pytest -q` (the tests).

## The three tools

| Command | Who | What it does | Saves to |
|---|---|---|---|
| `trust.py web` | Students in a browser; teacher page on the Mac | *Be the validator* for the class: picture cards, English and 繁體中文, read-aloud, a "why?" box, "try it on your real robot", exit tickets | `results/` (never committed) |
| `trust.py bench` | Teacher, on the Pi | Tests 9 safety promises on the real robot: you measure with a ruler, it judges PASS/FAIL | `evidence/bench/` (commit these) |
| `trust.py game` | Backup | The same game in a terminal, for typing in paper answer sheets, or a real-robot practice with `--hardware` | `results/game.csv` |
| `trust.py report` | Teacher | Pre → post: accuracy, calibration (Brier score), over- and under-trust, sign test, effect sizes; **robot group vs screen-only group**; hands-on and exit-ticket summaries | the screen, or the teacher page |

**Why a real robot?** The study compares a **robot group** with a **screen-only group** doing the same sessions. That comparison, with the record of every time the real robot did something different from the screen, is the evidence that the hands-on robot adds something a simulation can't. See [study/PROTOCOL.md](study/PROTOCOL.md#why-rq6-matters).

The game's answers are **never written by hand**: each card is run through the real robot pipeline, so the game can't disagree with the robot. With `--hardware`, the real robot runs it too, and the screen shows when it disagrees with the simulator.

## The study

| | |
|---|---|
| [study/PROTOCOL.md](study/PROTOCOL.md) | Research questions, design, honest limits, timeline, data protection |
| [study/TRYOUT.md](study/TRYOUT.md) | **Start here:** a tryout with 2–3 students, and the go / no-go checklist |
| [study/SESSIONS.md](study/SESSIONS.md) | The four 45-minute sessions |
| [study/assessment/](study/assessment/) | Written test with rubric; paper answer sheet; observation sheet (English and 繁體中文) |
| [study/consent/](study/consent/) | Parent information and consent; student assent (English and 繁體中文) |

## What is in here

```
trust.py            the one command: talk, bench, game, report
config.py           ports, wheel size, station number
rai1j/              the robot core, copied from robot-ai-one-junior (commit in .core_from); frozen during a study
pilot/              outcome.py · cards.py · game.py · bench.py · analyse.py · web.py, static/ (student and teacher pages)
evidence/bench/     bench-test results, one CSV per robot per run
study/              protocol, sessions, tests, consent forms
tests/              56 tests, including the fixed answer key of the test cards
```

## Licence

MIT. See [LICENSE](LICENSE). LEGO® is a trademark of the LEGO Group, which does not sponsor or endorse this project.
