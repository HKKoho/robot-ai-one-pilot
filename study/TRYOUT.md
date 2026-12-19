# The tryout: 2–3 students, before the class

**Purpose:** find out whether everything *works* (devices, Wi-Fi, robots, timing, wording) before 10 students depend on it. **It is not evidence of learning.** Its answers are kept apart and never go in the report.

## The steps at a glance

**Two weeks before**

1. **Choose 3 students** the same age as the class, but not from it. Give them codes X01, X02, X03. ([§1](#1-who))
2. **Get parents' permission**, using the "tryout only" box on the consent form.
3. **Book the real room**, and check you can use the school Wi-Fi and 3 school devices.
4. **Find a second adult** to observe and time.

**The week before**

5. **Bench-test 2 robots** (`python3.12 trust.py bench` on each Pi), and fix anything that fails. ([HARDWARE.md](../HARDWARE.md))
6. **Prepare the Mac:** create `results-tryout/groups.csv` (X01 and X02 robot, X03 screen). ([§2](#2-where-and-with-what))
7. **Print** the answer sheet, written test and observation sheet, as backups.

**On the day, before students arrive (30 min)**

8. **Mark the floor** with tape at 20, 25, 30, 40, 50, 60, 70 and 80 cm. Charge the robots and the Mac.
9. **Start the server:** `python3.12 trust.py web --results results-tryout`. Open the address it prints on all 3 school devices, and `http://localhost:8090/teacher` on the Mac.
10. **Test one card yourself** on a device, from the code screen to the answer, so you know the school Wi-Fi works.

**With the students (75 min)** ([§3](#3-the-plan-about-75-minutes))

11. **Connect** (10 min): they type their codes. Time how long it takes.
12. **Pre-test** (15 min): open **Pre** on the teacher page. One student thinks aloud on 3–4 cards.
13. **Break** (5 min): the observer writes down problems.
14. **Real-robot practice** (30 min): open **Practice**, lesson 3. The robot students try each card on the robot and tap same or different.
15. **Exit ticket** (5 min): it appears on their devices at the end of practice.
16. **Talk with them** (10 min): the six questions in [§4](#4-ask-them-afterwards-10-min). Write their answers down.

**Afterwards (the same week)**

17. **Check the data:** `python3.12 trust.py report --results results-tryout` runs, and `results-tryout/` holds game, robot and exit files.
18. **Go or no-go:** tick the checklist in [§5](#5-go-or-no-go-for-the-class). Any no means fix it and try again.
19. **Make your last changes** to wording, cards or timing, and record them at the end of this page. ([§6](#6-what-changes-are-allowed-after-the-tryout))
20. **Freeze everything** before the class's pre-test.

The sections below give the details of each step.

## 1. Who

- **3 students, the same age as the class**, but **not from the class you will study.** They will see the 12 test cards: if they are in the study later, their pre-test is spoiled.
- If you can, choose a mix:
  - one confident student;
  - one who finds reading harder (does the page work for them?);
  - one who prefers Cantonese / 繁體中文 (are the Chinese words and the voice right?).
- Get parents' permission even for a tryout. The [consent form](consent/parent_information_and_consent.md) works: tick "tryout, answers not used in the study".
- Give them codes **X01, X02, X03** (X = tryout).

## 2. Where and with what

Use **the real room, the real school Wi-Fi and the school's own iPads or Chromebooks**, not your home network or your own laptop. Most problems hide there.

| Bring | Check |
|---|---|
| The Mac, charged, with the pilot | `python3.12 trust.py web --results results-tryout` starts |
| 2 robots, bench-tested ([HARDWARE.md](../HARDWARE.md)) | one for a **robot** student, one as a spare |
| School devices × 3 | each opens the address the Mac prints |
| Projector or big screen | the teacher page's class view is readable from the back |
| Boxes, tape measure, masking tape | mark 20, 25, 30, 40, 50, 60, 70, 80 cm on the floor in advance |
| Spare batteries or the 8 V supply | a robot running out mid-session is a real risk |
| Printed: answer sheet, written test, observation sheet | the backup if Wi-Fi fails, and for timing the paper version |
| A second adult | to observe and time while you run it |

Put one tryout student in the screen-only group, so both versions are tried: create `results-tryout/groups.csv`:

```
student,group
X01,robot
X02,robot
X03,screen
```

## 3. The plan (about 75 minutes)

This is a compressed run of the riskiest parts, not the whole course.

| Min | Do | Watch and time |
|---|---|---|
| 0–10 | Setup with the students in the room: they connect, type their code | How long until all 3 are in? Any device or Wi-Fi refusing? |
| 10–25 | **Pre-test** (Pre on the teacher page), alone | Time per card. Do they understand "which check stops it"? The 1–5 scale? Do they write any reasons? |
| 25–30 | Break; the observer notes problems | |
| 30–60 | **Session 3** (the real robot) in short: Practice, lesson 3 | Can they place the box where the picture shows? How long per card on the robot? Do they tap "same / different" honestly? Does the robot behave like the bench test? |
| 60–65 | The exit ticket | Do they write sentences or one word? |
| 65–75 | **Talk with them** (below) | |

**Think-aloud** on 3 or 4 pre-test cards: ask one student to say what they're thinking as they answer. You will hear which words confuse them.

## 4. Ask them afterwards (10 min)

1. Which card was the most confusing? Why?
2. What did you think "rules check" meant? And "sensor check"?
3. Did the robot do anything you didn't expect?
4. Was anything boring, or too long?
5. Did you use the 🔊 button, or the Chinese? Was it right?
6. If a friend did this tomorrow, what should we change?

Write their answers down. They are the best evidence you'll get about the wording.

## 5. Go or no-go for the class

Go to the class of 10 only when every line is a yes. Fix and try again if not.

- [ ] All devices reached the page on the school Wi-Fi within 10 minutes.
- [ ] Every robot passed the bench test, and none failed during the tryout.
- [ ] The pre-test took 15 minutes or less.
- [ ] A practice session on the robot fits in one lesson.
- [ ] Students understood the four checks and the 1–5 scale, with at most one explanation.
- [ ] The Chinese text and read-aloud were right, or you fixed what wasn't.
- [ ] Answers appear in `results-tryout/` and `python3.12 trust.py report --results results-tryout` runs.
- [ ] You know your backup if the Wi-Fi fails: the paper answer sheet.

## 6. What changes are allowed after the tryout

The tryout is the **last chance** to change cards, wording or timing. Once the class's pre-test starts, freeze everything ([FOCUS.md](../FOCUS.md#during-the-study-freeze)).

Write each change and its reason in [HARDWARE.md](../HARDWARE.md#fixes-made) (hardware) or at the end of this page (everything else).

## 7. With a class of 10

Ten students is enough for a first study, but **too small to split into a robot group and a screen-only group** (5 against 5 tells you almost nothing). Suggested:

- **Everyone in the robot group**, in 3 groups (3, 3 and 4 students), one robot each.
- Rest the "why the robot" evidence on the hands-on record, the exit tickets ("did the real robot surprise you?"), the observation sheet and the students' quotes.
- Run the robot vs screen comparison later, with two classes, one in each arm.

## Changes made after the tryout

| Date | What changed | Why (what the students showed us) |
|---|---|---|
| | | |
