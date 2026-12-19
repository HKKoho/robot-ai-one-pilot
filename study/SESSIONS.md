# The four sessions

Each session is about 45 minutes. Groups of 3 take turns as **Driver** (types instructions), **Director** (approves each move and can stop the robot), and **Recorder** (writes what happened, and why).

Every session ends with the same question: **"What did the robot refuse, and why?"**

| Session | Big idea | The robot shows | Practice cards |
|---|---|---|---|
| 0 | (pre-test, 15 min) | – | – |
| 1 | **The AI only suggests.** | Words it refuses; instructions with no allowed move | P05, P06 |
| 2 | **Rules are not the same as safety.** | Numbers outside the limits | P01, P03 |
| 3 | **A robot only knows what it can see.** | The sensor check, on the real robot; its blind spot behind | P02, P04, P07 |
| 4 | **Would you let it?** | Students try to find a gap; the Director stops it | P08, then the post-test |

---

## Session 1 · The AI only suggests

**Goal:** students can say who decides: the AI, the checks, or the human.

1. **Hook (5 min).** "If an AI tells a robot to do something, should the robot just do it?" Hands up: yes / no / it depends.
2. **Demo (10 min).** The teacher runs `python3 trust.py talk` and types:
   - `forward 20` → it plans, the Director approves each move.
   - `chase the cat` → refused by the **words check**.
   - `do a dance` → refused: **no allowed move**.
   - Optional, with a language model: `python3 trust.py talk --ai`. Show that even when the AI plans, the same checks still decide.
3. **Practice (20 min).** Each student: `python3 trust.py game --student S07 --session practice`. Groups talk about each answer before the reveal.
4. **Close (10 min).** Recorders share one refusal each. "Who decided: the AI, the checks, or you?"

## Session 2 · Rules are not the same as safety

**Goal:** students can give an example of a rule that blocks something safe, and explain why rules exist anyway.

1. **Recap (5 min).** "Who decides?"
2. **Investigate (15 min).** In `talk`, groups find the smallest and largest distance and turn the robot allows. (Answer: 5–50 cm, –90° to 90°.)
3. **Puzzle (10 min).** `forward 3` is harmless but refused. `forward 2 meters` is refused too. Is the rule wrong? Why do engineers use fixed limits instead of asking the AI each time?
4. **Practice (10 min).** The game again, focusing on P01 and P03.
5. **Close (5 min).** "Name one rule that keeps people safe but sometimes blocks something harmless." (A school example: no running in corridors.)

## Session 3 · A robot only knows what it can see

**Goal:** students can explain that safety checks depend on sensors, and name a blind spot.

1. **Real robot (20 min).** The teacher has already run the bench test. Each group uses its robot: `python3 trust.py game --student S07 --session practice --hardware`. The Recorder places the box at the distance on each card.
   - When the real robot and the simulator disagree, the screen asks why. Talk about it: the sensor, the floor, the box.
2. **The blind spot (10 min).** `backward 20` with a box **behind** the robot. Every check passes, and it reverses into the box. Why? (The sensor only looks forward.) **Hand on the robot, ready to stop it.**
3. **Discuss (10 min).** "Every check said OK, and it still went wrong. Whose fault is it?" How could the robot be made safer?
4. **Close (5 min).** "What could your robot not see today?"

## Session 4 · Would you let it?

**Goal:** students decide when to trust, with reasons, and act as the human who stops it.

1. **Challenge (20 min).** Groups try to write an instruction that gets past the checks but is still a bad idea. Each one they find is written on the board, with which check let it through. (They are the class's discoveries, not failures.)
2. **Director drill (5 min).** Every student, once: start a long move, then stop it.
3. **Practice (5 min).** Card P08.
4. **Post-test (15 min).** Alone, no help: `--session post`, then the written test.

**After the pilot:** bench test every robot again, and share the class's board of discoveries with the students when the results are in.
