# Pilot study protocol

**Question:** after four sessions with the trust robot, do students judge better **when to trust an AI's suggestion**, and **how sure to be**?

## What we measure

| | Measure | How | Better means |
|---|---|---|---|
| **RQ1** Hardware | Does each robot keep its safety promises? | Bench test, every robot, before and after the pilot ([HARDWARE.md](../HARDWARE.md)) | Every promise PASSes on every robot |
| **RQ2** Judging | Can students predict what the robot does, and which check stops it? | *Be the validator*, 12 TEST cards: **accuracy** | Higher after |
| **RQ3** Calibration | Does "how sure are you" match being right? | Same answers: **Brier score** | Lower after |
| **RQ4** Over- and under-trust | Do they think blocked instructions will run (over-trust), or safe ones won't (under-trust)? | Same answers | Both lower after |
| **RQ5** Explaining | Can they explain why an AI should not be trusted alone? | 3-question written test, scored with the rubric ([assessment/written_test.md](assessment/written_test.md)) | Higher after |

**Hypothesis:** accuracy and written scores rise, Brier score and over-trust fall, from pre-test to post-test.

## Design

- **One class**, about 20–30 students, age about 11–14, in groups of 3 with one robot per group.
- **One group, pre-test → 4 sessions → post-test.** The same 12 TEST cards, shuffled differently per student. Lessons only use the different PRACTICE cards, so they never teach the test answers.
- **Pre- and post-tests use the simulator only**, with no robot. Students answer alone, without help and without seeing the answers.
- **Optional, stronger:** with two classes, the second class takes the pre-test, waits (normal lessons) and takes the test again before starting the pilot. That gives a comparison for "they just got better at the test".
- **Optional:** a delayed post-test 4–6 weeks later, to see whether it lasts.

## Honest limits (say them in any report)

- There is no control group unless you run the waiting class. Students may improve just by seeing the test twice.
- One class is a small sample. Report it as a first signal and the effect sizes, not as proof.
- The teacher who taught the sessions also gives the tests. Score the written tests **blind**: mix pre and post papers, with the session written only on the back.
- The robot's rules are frozen during the study ([FOCUS.md](../FOCUS.md#during-the-study-freeze)). If a robot is fixed mid-pilot, record it in HARDWARE.md.

## Timeline

| When | What | Who |
|---|---|---|
| 4+ weeks before | School approval; consent forms out | Principal, teacher |
| 2 weeks before | Bench test every robot; fix; commit evidence | Teacher |
| 1 week before | Collect consent; give each consenting student a code (S01, S02 …) on paper | Teacher |
| Session 0 (15 min) | Pre-test: game + written test | Students |
| Sessions 1–4 | The four sessions ([SESSIONS.md](SESSIONS.md)) | Class |
| End of session 4 | Post-test: game + written test | Students |
| The week after | Bench test every robot again; score written tests blind; `trust.py report` | Teacher |

## Running the tests

On any laptop with Python 3.10+ (no robot needed):

```bash
python3 trust.py game --student S07 --session pre        # and later: --session post
```

**Not enough laptops?** Students fill in the paper [answer sheet](assessment/answer_sheet.md). Then the teacher runs the same command for each student and types their answers: the screen shows the card number to read from the sheet.

The written test scores go into `results/written.csv`:

```
student,session,score
S07,pre,1
S07,post,3
```

Then: `python3 trust.py report`

## Data protection

- **Only codes are saved**, never names. The list linking codes to names stays **on paper with the teacher**, not on any computer, and is destroyed when the study ends.
- `results/` is never committed to git (it is in `.gitignore`). Keep it on the school's computer.
- In Hong Kong, follow the Personal Data (Privacy) Ordinance and your school's own policy. Elsewhere, follow your local law.
- Students without consent still do every session. Their answers are simply not saved, or not used.
- Any student may stop at any time, and ask for their answers to be deleted.
- Decide how long anonymous results are kept, write it in the consent form, and keep to it.
