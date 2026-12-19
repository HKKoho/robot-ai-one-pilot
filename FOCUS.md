# REMEMBER: STAY FOCUS

This repository answers **one question**:

> **How do we know when to trust an AI? Students find out with a robot.**

Everything here does one of two jobs:

| Job | Question it answers | Where |
|---|---|---|
| **1. Prove the hardware** | Does the real robot keep the safety promises the code makes? | `trust.py bench` → `evidence/bench/`, [HARDWARE.md](HARDWARE.md) |
| **2. Prove the learning** | After the pilot, do students judge better when to trust the AI, and how sure to be? | `trust.py game` → `trust.py report`, [study/](study/) |

## The test for anything new

Before adding a file, a feature or a lesson, ask:

1. Does it help show that **the robot keeps its promises**? or
2. Does it help show that **students learn when to trust AI**?

**If neither: it does not go here.** Write it in the parking lot below and leave it.

## In

- The trust robot: the AI suggests → words check → move list → rules check → sensor check → the Director (a human) can always stop it → the audit log records it.
- Typed instructions. The simulator, and one real LEGO robot per group.
- The bench test, the *Be the validator* game (in the browser for students, with a teacher page), the written test, exit tickets, the observation sheet, the four sessions, consent forms, the analysis.
- The **robot group vs screen-only group** comparison: the evidence for why the robot is needed.
- An optional language-model demo (`talk --ai`) to show that the AI's suggestion is never trusted alone. The measured game never uses it.

## Out (they live in [robot-ai-one-junior](https://github.com/HKKoho/robot-ai-one-junior))

Voice and gesture control · Teachable Machine · Docker · ROS 2 · reinforcement learning · federated learning · several robots working together · Jetson / STM32 · TensorFlow.js · the 16-lesson course's Robot Lab · new robot kits · logins, accounts or cloud hosting.

## During the study: freeze

- **Do not change `rai1j/` or the TEST cards** between the first pre-test and the last post-test. The test `test_test_cards_answer_key_is_fixed` fails if the robot's behaviour changes. A change would mean pre and post no longer measure the same thing.
- Fix only what the bench test shows is broken. Record each fix in [HARDWARE.md](HARDWARE.md#fixes-made).

## Parking lot

Good ideas that are not for now. Write one line each, then go back to work.

- Pybricks on the school's own SPIKE hub instead of a Pi and Build HAT (cheaper; after the pilot).
- A *Safe AI Robot Challenge* competition format (after there is evidence).
- A delayed post-test 4–6 weeks later: does the learning last?
