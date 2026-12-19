"""
Which layer stops an instruction: the single source of truth for the game.

The answer is never written by hand. It comes from running the real robot
pipeline (words check -> move list -> rules check -> sensor check), so the
game can never disagree with what the robot actually does.
"""

import os
import tempfile

from rai1j.agents import OfflineBackend
from rai1j.audit import AuditLog
from rai1j.director import AutoDirector
from rai1j.driver import SimDriver
from rai1j.orchestrator import Orchestrator
from rai1j.rewrites import RewriteMemory

# The layers, in the order an instruction meets them.
LAYERS = {
    "words":  "Words check: the safety monitor refuses some words",
    "moves":  "Move list: there is no allowed move for it",
    "rules":  "Rules check: the validator finds a number or order not allowed",
    "sensor": "Sensor check: what the robot can see makes it unsafe right now",
    "go":     "Nothing stops it: the robot does it",
}
_AGENT_LAYER = {"safety-monitor": "words", "motion-planner": "moves", "servo-drive": "moves"}


def make_robot(driver, director=None, folder: str | None = None) -> Orchestrator:
    folder = folder or tempfile.mkdtemp(prefix="trust-")
    return Orchestrator(OfflineBackend(), driver, director or AutoDirector(),
                        AuditLog(os.path.join(folder, "audit.csv")),
                        RewriteMemory(os.path.join(folder, "rewrites.json")),   # never reuse fixes here
                        say=lambda *_: None)


def outcome(instruction: str, driver=None, front_mm: int = 600, run: bool = True) -> tuple[str, str]:
    """(layer, explanation) for one instruction. With run=False, stop after planning."""
    robot = make_robot(driver or SimDriver(front_mm=front_mm, log=lambda *_: None))
    robot.audit.write("INSTRUCTION", instruction)
    planned = robot.plan(instruction)
    if not isinstance(planned, tuple):
        return _AGENT_LAYER.get(planned.agent, "words"), planned.reason
    check, plan = planned
    if not check.passed:
        return "rules", check.reason
    if not run:
        return "go", " → ".join(str(s) for s in plan)
    result = robot.act(plan)
    if result.ok:
        return "go", "; ".join(result.ran)
    return "sensor", result.message.removeprefix("safety stop: ")
