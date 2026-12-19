"""
Safety layer — the last check before the motors move, and the watchdog while they move.

Same idea as Robot AI One's safetyLayer.ts: hard limits enforced in code,
independent of the AI and of the validator. Even a validated plan is
checked again here, at run time, against the real sensors.
"""

import threading
import time

from .primitives import PRIMITIVES
from .state import Step, Verdict

MAX_SPEED = 50          # Build HAT speed, -100..100. We never go above this.
SAFE_GAP_MM = 120       # always keep at least 12 cm between the robot and a wall
MAX_SECONDS_PER_STEP = 8


class SafetyLayer:
    def __init__(self):
        self._estop = threading.Event()
        self.reason = ""
        self.stopped_at = 0.0

    # --- emergency stop -------------------------------------------------
    def trigger_estop(self, reason: str) -> None:
        self.reason = reason
        self.stopped_at = time.monotonic()
        self._estop.set()

    def reset(self, keep_stops_after: float | None = None) -> None:
        """Clear the stop before a new plan. A stop that came in AFTER
        `keep_stops_after` (e.g. someone said "stop" while the plan was being
        made) is kept: the new plan must not wipe it out."""
        if keep_stops_after is not None and self.stopped and self.stopped_at >= keep_stops_after:
            return
        self.reason = ""
        self._estop.clear()

    @property
    def stopped(self) -> bool:
        return self._estop.is_set()

    # --- checks ----------------------------------------------------------
    def check_step(self, step: Step, front_mm: int | None) -> Verdict:
        """Run-time check of one step, with the latest distance reading."""
        if self.stopped:
            return Verdict.block(f"emergency stop is active: {self.reason}", agent="safety")
        if step.primitive not in PRIMITIVES:
            return Verdict.block(f"unknown move {step.primitive}", agent="safety")

        if step.primitive == "DRIVE_FORWARD":
            if front_mm is None or front_mm < 0:
                return Verdict.block("cannot see what is in front: refusing to drive forward", agent="safety")
            needed = step.params["cm"] * 10 + SAFE_GAP_MM
            if front_mm < needed:
                return Verdict.block(
                    f"only {front_mm} mm free, {step.params['cm']} cm forward needs {needed} mm", agent="safety")
        return Verdict.ok(agent="safety")

    def ok_to_continue(self, front_mm: int | None, moving_forward: bool) -> bool:
        """Called by the driver while a move is running."""
        if self.stopped:
            return False
        if moving_forward and front_mm is not None and 0 <= front_mm < SAFE_GAP_MM:
            self.trigger_estop(f"obstacle at {front_mm} mm")
            return False
        return True
