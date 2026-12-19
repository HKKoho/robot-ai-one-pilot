"""
The Director — the human in charge, like Robot AI One's Director role.

Three collaboration modes (same names as the repo):
  human-led    ask before EVERY step
  co-pilot     ask only before medium/high criticality steps
  autonomous   run without asking (still validated and safety-checked)

Whatever the mode, the Director can always stop the robot.
"""

from .primitives import PRIMITIVES
from .state import Step

MODES = ("human-led", "co-pilot", "autonomous")


class TerminalDirector:
    def __init__(self, mode: str = "human-led", ask=input, say=print):
        if mode not in MODES:
            raise ValueError(f"mode must be one of {MODES}")
        self.mode, self.ask, self.say = mode, ask, say

    def needs_approval(self, step: Step) -> bool:
        if self.mode == "human-led":
            return True
        if self.mode == "co-pilot":
            return PRIMITIVES[step.primitive]["criticality"] in ("medium", "high")
        return False

    def approve(self, step: Step, n: int, total: int) -> bool:
        if not self.needs_approval(step):
            return True
        answer = self.ask(f"  Step {n}/{total}: {step}  [Enter = go, s = stop] ").strip().lower()
        return answer not in ("s", "stop", "n", "no")

    def suggest_rewrite(self, instruction: str, reason: str) -> str | None:
        self.say(f"  BLOCKED: {reason}")
        fixed = self.ask("  Type a better instruction, or press Enter to give up: ").strip()
        return fixed or None


class AutoDirector:
    """For tests and demos: approves everything, never rewrites."""
    mode = "autonomous"

    def approve(self, step, n, total):
        return True

    def suggest_rewrite(self, instruction, reason):
        return None
