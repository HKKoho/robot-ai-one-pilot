"""
Plan validator — plain Python, no AI.

Same idea as Robot AI One's primitiveValidator.ts. Before anything moves,
we walk through the whole plan on a COPY of the robot's state and check
every step:

  1. Is the move in the primitive library?
  2. Does the robot have the hardware for it?
  3. Are the parameters exactly the declared ones, numbers, and in bounds?
  4. Are its preconditions true at that point in the plan?

Then we apply its postconditions and move on to the next step.
If any step fails, the WHOLE plan is rejected. Nothing runs.
"""

from .primitives import PRIMITIVES
from .state import RobotState, Step, Verdict

MAX_STEPS = 10


def validate(plan: list[Step], state: RobotState, capabilities: set[str]) -> Verdict:
    if not plan:
        return Verdict.block("the plan is empty", agent="validator")
    if len(plan) > MAX_STEPS:
        return Verdict.block(f"the plan has {len(plan)} steps; the limit is {MAX_STEPS}", agent="validator")

    sim = state.copy()
    for i, step in enumerate(plan, start=1):
        spec = PRIMITIVES.get(step.primitive)
        if spec is None:
            return Verdict.block(f"step {i}: '{step.primitive}' is not an allowed move", agent="validator")

        missing = [n for n in spec["needs"] if n not in capabilities]
        if missing:
            return Verdict.block(f"step {i}: {step.primitive} needs {', '.join(missing)}, which this robot does not have", agent="validator")

        declared = set(spec["params"])
        given = set(step.params)
        if given != declared:
            return Verdict.block(f"step {i}: {step.primitive} takes parameters {sorted(declared) or 'none'}, got {sorted(given) or 'none'}", agent="validator")

        for name, (lo, hi) in spec["params"].items():
            value = step.params[name]
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                return Verdict.block(f"step {i}: {name} must be a number", agent="validator")
            if not lo <= value <= hi:
                return Verdict.block(f"step {i}: {name}={value} is outside {lo}..{hi}", agent="validator")

        for flag in spec["pre"]:
            if not sim.get(flag):
                return Verdict.block(f"step {i}: {step.primitive} needs '{flag}' first", agent="validator")

        for flag in spec["post_true"]:
            sim.set(flag, True)
        for flag in spec["post_false"]:
            sim.set(flag, False)

    return Verdict.ok(output=sim, agent="validator", reason=f"{len(plan)} steps checked")
