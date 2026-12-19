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
| **RQ6** The robot | Does hands-on with a real robot add to learning, compared with the screen alone? | Gains of the **robot group** vs the **screen-only group** (RQ2–RQ5); how often the real robot did something different from the screen; exit-ticket answers to "did the real robot surprise you?"; the [observation sheet](assessment/observation_sheet.md) | Robot group gains more |

**Hypotheses:** accuracy and written scores rise, Brier score and over-trust fall, from pre-test to post-test. **The robot group gains more than the screen-only group**, most of all on the sensor cards and the blind-spot question.

## Why RQ6 matters

The claim is *"how to trust AI **with a robot**"*. Without RQ6 the evidence could only show that students learned from a **simulation**, and any reviewer will ask why the robot is needed. The answer has to come from the data: what students learned **because** they had a real robot in front of them (a sensor that misreads, a turn that falls short, a blind spot behind, a stop button they pressed themselves).

## Design

- **One class**, about 20–30 students, age about 11–14, in groups of 3.
- **Two arms, by group (recommended):** half the groups are the **robot group** (practice on a real robot), half the **screen-only group** (the same sessions and cards, simulator only). Pick which groups by drawing lots, and write it in `results/groups.csv`:
  ```
  student,group
  S01,robot
  S02,screen
  ```
  The browser hides the "try it on your real robot" step for the screen-only group. **To be fair, the screen-only group gets the robot after the post-test.**
- **Pre-test → 4 sessions → post-test.** The same 12 TEST cards, shuffled differently per student. Lessons only use the different PRACTICE cards, so they never teach the test answers.
- **Pre- and post-tests use the screen only, for everyone**, so both arms are measured the same way. Students answer alone, without help and without seeing the answers.
- **If you can only run one arm:** run everyone as the robot group. Then RQ6 rests only on the hands-on log, the exit tickets and observations: weaker, but still evidence of what the robot added.
- **Optional, stronger:** with two classes, the second class takes the pre-test, waits (normal lessons) and takes the test again before starting the pilot. That gives a comparison for "they just got better at the test".
- **Optional:** a delayed post-test 4–6 weeks later, to see whether it lasts.

## Honest limits (say them in any report)

- There is no control group unless you run the waiting class. Students may improve just by seeing the test twice.
- One class is a small sample, and the robot vs screen comparison splits it in two. Report it as a first signal and the effect sizes, not as proof.
- Students in the same group are not independent: they talk to each other. Say so, and look at results by group too.
- The teacher who taught the sessions also gives the tests. Score the written tests **blind**: mix pre and post papers, with the session written only on the back.
- The robot's rules are frozen during the study ([FOCUS.md](../FOCUS.md#during-the-study-freeze)). If a robot is fixed mid-pilot, record it in HARDWARE.md.

## Timeline

| When | What | Who |
|---|---|---|
| 4+ weeks before | School approval; consent forms out | Principal, teacher |
| 2 weeks before | Bench test every robot; fix; commit evidence | Teacher |
| 2 weeks before | **Tryout** with 2–3 students from outside the class ([TRYOUT.md](TRYOUT.md)); fix, then freeze | Teacher, 2nd adult |
| 1 week before | Collect consent; give each consenting student a code (S01, S02 …) on paper | Teacher |
| 1 week before | Draw lots for robot and screen-only groups; write `results/groups.csv` | Teacher |
| Session 0 (15 min) | Pre-test: game + written test | Students |
| Sessions 1–4 | The four sessions ([SESSIONS.md](SESSIONS.md)); a second adult fills in the observation sheet | Class |
| End of session 4 | Post-test: game + written test | Students |
| The week after | Bench test every robot again; score written tests blind; `trust.py report` | Teacher |

## Running the sessions and tests

**In the browser (the normal way).** On the teacher's Mac:

```bash
python3.12 trust.py web
```

It prints the address students type, e.g. `http://192.168.1.20:8090`. Students open it on any iPad, Chromebook or laptop on the same Wi-Fi and type their code. The teacher opens `http://localhost:8090/teacher` on the Mac to:

- open the **pre-test**, a **practice** session (with its lesson number, 1–4) or the **post-test**, and close it again;
- see who has answered;
- show the class's answers to one card on the projector (codes are never shown), and students' reasons;
- make the report.

A student who reloads the page types their code again and carries on where they stopped. Each card counts once.

**Saved:** `results/game.csv` (answers, confidence, reasons), `results/robot.csv` (what the real robot did), `results/exit.csv` (exit tickets).

**Not enough devices?** Students fill in the paper [answer sheet](assessment/answer_sheet.md). Then the teacher types each student's answers with `python3.12 trust.py game --student S07 --session pre`: the screen shows the card number to read from the sheet.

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
- Students write reasons in their own words. Read them before sharing any: remove anything that could identify a child.
- In Hong Kong, follow the Personal Data (Privacy) Ordinance and your school's own policy. Elsewhere, follow your local law.
- Students without consent still do every session. Their answers are simply not saved, or not used.
- Any student may stop at any time, and ask for their answers to be deleted.
- Decide how long anonymous results are kept, write it in the consent form, and keep to it.
