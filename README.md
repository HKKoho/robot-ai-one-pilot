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

## Try it (any computer, Python 3.10+)

```bash
git clone https://github.com/HKKoho/robot-ai-one-pilot.git
cd robot-ai-one-pilot
python3 trust.py talk                                     # give the pretend robot instructions
python3 trust.py game --student S01 --session practice    # Be the validator
python3 -m pytest -q                                      # 42 tests (pip install pytest)
```

## The three tools

| Command | Who | What it does | Saves to |
|---|---|---|---|
| `trust.py bench` | Teacher, on the Pi | Tests 9 safety promises on the real robot: you measure with a ruler, it judges PASS/FAIL | `evidence/bench/` (commit these) |
| `trust.py game` | Students | *Be the validator*: predict whether the robot will do it, which check stops it, and how sure you are. Pre-test, practice, post-test. | `results/game.csv` (never committed) |
| `trust.py report` | Teacher | Pre → post: accuracy, calibration (Brier score), over- and under-trust, a sign test and effect sizes | the screen |

The game's answers are **never written by hand**: each card is run through the real robot pipeline, so the game can't disagree with the robot. With `--hardware`, the real robot runs it too, and the screen shows when it disagrees with the simulator.

## The study

| | |
|---|---|
| [study/PROTOCOL.md](study/PROTOCOL.md) | Research questions, design, honest limits, timeline, data protection |
| [study/SESSIONS.md](study/SESSIONS.md) | The four 45-minute sessions |
| [study/assessment/](study/assessment/) | Written test with rubric; paper answer sheet (English and 繁體中文) |
| [study/consent/](study/consent/) | Parent information and consent; student assent (English and 繁體中文) |

## What is in here

```
trust.py            the one command: talk, bench, game, report
config.py           ports, wheel size, station number
rai1j/              the robot core, copied from robot-ai-one-junior (commit in .core_from); frozen during a study
pilot/              outcome.py · cards.py · game.py · bench.py · analyse.py
evidence/bench/     bench-test results, one CSV per robot per run
study/              protocol, sessions, tests, consent forms
tests/              42 tests, including the fixed answer key of the test cards
```

## Licence

MIT. See [LICENSE](LICENSE). LEGO® is a trademark of the LEGO Group, which does not sponsor or endorse this project.
