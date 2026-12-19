"""
The Orchestrator — not an AI. The control loop that decides what may happen.

Same shape as Robot AI One's POST /api/robot/instruct:

   PLAN      safety-monitor → motion-planner → servo-drive      (AI agents, PASS/BLOCK)
   VALIDATE  validator.py                                       (code, no AI)
   ACT       safety.py check → audit row → driver.run()         (code, no AI)

The AI's answer never reaches the driver directly.
"""

import time
from dataclasses import dataclass, field

from .agents import make_agents
from .audit import AuditLog
from .rewrites import RewriteMemory
from .safety import SafetyLayer
from .state import RobotState, Step
from .validator import validate


@dataclass
class Result:
    ok: bool
    message: str
    plan: list[Step] = field(default_factory=list)
    ran: list[str] = field(default_factory=list)


class Orchestrator:
    def __init__(self, backend, driver, director, audit: AuditLog | None = None,
                 rewrites: RewriteMemory | None = None, say=print):
        self.agents = make_agents(backend)
        self.driver = driver
        self.director = director
        self.audit = audit or AuditLog()
        self.rewrites = rewrites or RewriteMemory()
        self.safety = SafetyLayer()
        self.state = RobotState()
        self.say = say

    # ---------------------------------------------------------------- PLAN
    def plan(self, instruction: str):
        data = instruction
        for agent in self.agents:
            v = agent.run(data)
            self.audit.write("PASS" if v.passed else "BLOCK", v.reason or str(v.output), agent.name)
            if not v.passed:
                return v
            data = v.output
        return validate(data, self.state, self.driver.capabilities), data

    # ------------------------------------------------------------- RUN ALL
    def instruct(self, instruction: str, _retry: bool = True) -> Result:
        started = time.monotonic()
        self.audit.write("INSTRUCTION", instruction)
        known_fix = self.rewrites.lookup(instruction)
        if known_fix and _retry:
            self.say(f"  (using a fix that worked before: \"{known_fix}\")")
            instruction = known_fix

        planned = self.plan(instruction)
        if not isinstance(planned, tuple):          # an agent said BLOCK
            return self._blocked(instruction, planned.reason, _retry)
        check, plan = planned
        self.audit.write("PASS" if check.passed else "BLOCK", check.reason, "validator")
        if not check.passed:
            return self._blocked(instruction, check.reason, _retry, plan)

        self.say("  Plan: " + " → ".join(str(s) for s in plan))
        return self.act(plan, since=started)

    def _blocked(self, instruction, reason, retry, plan=None) -> Result:
        if retry:
            fixed = self.director.suggest_rewrite(instruction, reason)
            if fixed:
                result = self.instruct(fixed, _retry=False)
                if result.ok:
                    self.rewrites.remember(instruction, fixed)
                    self.audit.write("REWRITE_LEARNED", f"{instruction!r} -> {fixed!r}")
                return result
        return Result(False, f"blocked: {reason}", plan or [])

    # ----------------------------------------------------------------- ACT
    def act(self, plan: list[Step], since: float | None = None) -> Result:
        self.safety.reset(keep_stops_after=since)
        ran = []
        for n, step in enumerate(plan, start=1):
            if not self.director.approve(step, n, len(plan)):
                self.safety.trigger_estop("Director pressed stop")
                self.driver.stop()
                self.audit.write("DIRECTOR_STOP", str(step))
                return Result(False, "stopped by the Director", plan, ran)

            front = self.driver.read_distance()
            check = self.safety.check_step(step, front)
            if not check.passed:
                self.driver.stop()
                self.audit.write("SAFETY_BLOCK", check.reason, "safety")
                return Result(False, f"safety stop: {check.reason}", plan, ran)

            self.audit.write("RUN", str(step))           # logged BEFORE motion
            outcome = self.driver.run(step, self.safety)
            self.audit.write("DONE", outcome)
            ran.append(outcome)
            self.say(f"  ✔ {step}: {outcome}")
            if self.safety.stopped:
                return Result(False, f"safety stop: {self.safety.reason}", plan, ran)

            self.state = validate([step], self.state, self.driver.capabilities).output or self.state
        return Result(True, "done", plan, ran)
