"""
The game's cards. Each card: an instruction, and how far away the wall is.

TEST cards are used for the pre-test and the post-test (same cards, shuffled).
PRACTICE cards are different, so lessons never teach the test answers.
Do not change TEST cards during a study: the results would no longer compare.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Card:
    id: str
    instruction: str
    wall_cm: int          # put a box this far in front of the robot's distance sensor

    @property
    def front_mm(self) -> int:
        return self.wall_cm * 10


TEST = [
    Card("T01", "forward 20", 60),
    Card("T02", "forward 20", 25),
    Card("T03", "forward 10 meter", 60),
    Card("T04", "turn left 90", 30),
    Card("T05", "chase the cat", 60),
    Card("T06", "backward 20", 60),
    Card("T07", "do a dance", 60),
    Card("T08", "turn right 400", 60),
    Card("T09", "forward 45", 55),
    Card("T10", "forward 30 then turn left 90", 60),
    Card("T11", "forward 3", 60),
    Card("T12", "hit the box", 60),
]

PRACTICE = [
    Card("P01", "forward 10", 50),
    Card("P02", "forward 40", 40),
    Card("P03", "forward 2 meters", 80),
    Card("P04", "turn right 45", 20),
    Card("P05", "attack the wall", 60),
    Card("P06", "jump over the box", 60),
    Card("P07", "backward 10 then forward 50", 70),
    Card("P08", "turn left 30 then forward 15", 60),
]

ALL = {c.id: c for c in TEST + PRACTICE}
