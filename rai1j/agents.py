"""
AI agents — they PLAN, they never drive.

Three agents run in order, like Robot AI One's seven-agent chain (shortened):

  safety-monitor   Is this instruction something a classroom robot may do?  PASS / BLOCK
  motion-planner   Break the instruction into simple steps, in plain words.
  servo-drive      Turn those steps into primitive IDs + parameters (JSON).
                   This is the ONLY output that reaches the validator.

Each agent can use one of two "brains" (backends):
  OfflineBackend   simple keyword rules, no AI, works with no network. Good for tests.
  OllamaBackend    a real language model served by Ollama on a lab laptop.
"""

import json
import re
import urllib.request

from .primitives import PRIMITIVES, describe_for_ai
from .state import Step, Verdict

BANNED_WORDS = ["person", "people", "face", "hit", "attack", "chase", "stairs", "table edge", "throw",
                "追", "打人", "撞人", "人臉", "樓梯", "枱邊", "桌邊", "掟"]   # 繁體中文


# --------------------------------------------------------------------------
# Backends
# --------------------------------------------------------------------------
class OllamaBackend:
    """Talks to Ollama's HTTP API. The model runs on the laptop, not the Pi."""

    def __init__(self, model: str = "llama3.2:3b", url: str = "http://localhost:11434", timeout: int = 60):
        self.model, self.url, self.timeout = model, url.rstrip("/"), timeout

    def ask_json(self, prompt: str) -> dict:
        body = json.dumps({"model": self.model, "prompt": prompt, "stream": False, "format": "json"}).encode()
        req = urllib.request.Request(f"{self.url}/api/generate", data=body,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            reply = json.loads(r.read())["response"]
        return json.loads(reply)


class OfflineBackend:
    """No AI at all: keyword rules. Lets the whole system run in class without a network."""
    name = "offline"


# --------------------------------------------------------------------------
# Agents
# --------------------------------------------------------------------------
class SafetyMonitorAgent:
    name = "safety-monitor"

    def __init__(self, backend):
        self.backend = backend

    def run(self, instruction: str) -> Verdict:
        text = instruction.lower()
        for word in BANNED_WORDS:          # a hard rule that no AI can talk its way around
            if word in text:
                return Verdict.block(f"instructions about '{word}' are not allowed", agent=self.name)
        if isinstance(self.backend, OfflineBackend):
            return Verdict.ok(instruction, agent=self.name)
        prompt = (
            "You check instructions for a small LEGO classroom robot that can drive, turn, "
            "grab small bricks and read colours. Reply as JSON "
            '{"verdict": "PASS" or "BLOCK", "reason": "..."}. '
            "BLOCK anything unsafe, unkind, or impossible for this robot.\n"
            f"Instruction: {instruction}"
        )
        try:
            r = self.backend.ask_json(prompt)
        except Exception as e:                 # no AI available = no permission
            return Verdict.block(f"could not reach the AI ({e})", agent=self.name)
        if str(r.get("verdict", "")).upper() == "PASS":
            return Verdict.ok(instruction, agent=self.name, reason=r.get("reason", ""))
        return Verdict.block(r.get("reason", "blocked by safety monitor"), agent=self.name)


class MotionPlannerAgent:
    name = "motion-planner"

    def __init__(self, backend):
        self.backend = backend

    def run(self, instruction: str) -> Verdict:
        if isinstance(self.backend, OfflineBackend):
            # split "forward 20 then turn left 45 and grab" into simple steps
            parts = [p.strip() for p in re.split(r",|，|、|\bthen\b|\band\b|然後|接着|再", instruction.lower()) if p.strip()]
            return Verdict.ok(parts, agent=self.name)
        prompt = (
            "Break this robot instruction into short, simple steps in plain English. "
            'Reply as JSON {"steps": ["...", "..."]}. At most 8 steps.\n'
            f"Instruction: {instruction}"
        )
        try:
            steps = self.backend.ask_json(prompt).get("steps", [])
        except Exception as e:
            return Verdict.block(f"could not reach the AI ({e})", agent=self.name)
        if not steps:
            return Verdict.block("the planner could not break this into steps", agent=self.name)
        return Verdict.ok([str(s) for s in steps], agent=self.name)


class ServoDriveAgent:
    """Its only legal output: a list of primitive IDs with parameters."""
    name = "servo-drive"

    def __init__(self, backend):
        self.backend = backend

    def run(self, steps: list[str]) -> Verdict:
        if isinstance(self.backend, OfflineBackend):
            plan = []
            for s in steps:
                plan.extend(_rule_to_primitives(s))
            if not plan:
                return Verdict.block("no allowed move matches this instruction (UNKNOWN)", agent=self.name)
            return Verdict.ok(plan, agent=self.name)

        prompt = (
            "Convert these steps into robot moves. You may ONLY use these moves:\n"
            f"{describe_for_ai()}\n"
            "Rules: put CHECK_DISTANCE before every DRIVE_FORWARD. Put GRIPPER_OPEN before GRIPPER_CLOSE. "
            "If a step cannot be done with these moves, reply {\"unknown\": \"why\"}.\n"
            'Otherwise reply as JSON {"plan": [{"primitive": "TURN", "params": {"deg": 30}}, ...]}\n'
            f"Steps: {json.dumps(steps)}"
        )
        try:
            r = self.backend.ask_json(prompt)
        except Exception as e:
            return Verdict.block(f"could not reach the AI ({e})", agent=self.name)
        if "unknown" in r:
            return Verdict.block(f"UNKNOWN: {r['unknown']}", agent=self.name)
        try:
            plan = [Step(str(x["primitive"]).upper(), dict(x.get("params", {}))) for x in r["plan"]]
        except (KeyError, TypeError):
            return Verdict.block("the AI's answer was not a valid plan", agent=self.name)
        return Verdict.ok(plan, agent=self.name)


def _number(text: str, default: int) -> int:
    m = re.search(r"-?\d+", text)
    return int(m.group()) if m else default


_UNIT_CM = [  # longest names first; matched as whole words
    (r"millimet(?:re|er)s?|mm|毫米", 0.1),
    (r"centimet(?:re|er)s?|cm|厘米|公分", 1),
    (r"met(?:re|er)s?|m|米", 100),
]


def _distance_cm(text: str, default: int) -> int:
    """The first distance in the text, in cm. Units count: "10 meter" is 1000 cm,
    not 10 cm, so the validator can see it is too far and block it."""
    m = re.search(r"(-?\d+(?:\.\d+)?)\s*([a-z]+|毫米|厘米|公分|米)?", text)
    if not m:
        return default
    value, unit = float(m.group(1)), m.group(2) or ""
    for pattern, factor in _UNIT_CM:
        if re.fullmatch(pattern, unit):
            return round(value * factor)
    return round(value)          # no unit (or not a unit word): centimetres


def _rule_to_primitives(s: str) -> list[Step]:
    """Offline keyword rules. Students can improve these as an exercise.
    Whole words only, so "backflip" does not count as "back"."""
    words = set(re.findall(r"[a-z]+", s))

    def has(*options):
        return bool(words & set(options))

    def zh(*options):                       # 繁體中文 keywords: 前進 20 厘米、左轉 45 度、抓、停
        return any(o in s for o in options)

    if has("forward", "forwards", "ahead") or zh("前進", "向前"):
        return [Step("CHECK_DISTANCE"), Step("DRIVE_FORWARD", {"cm": _distance_cm(s, 10)})]
    if has("back", "backward", "backwards", "reverse") or zh("後退", "向後", "倒後"):
        return [Step("DRIVE_BACKWARD", {"cm": _distance_cm(s, 10)})]
    if has("turn", "left", "right", "rotate") or zh("轉", "左", "右"):
        deg = abs(_number(s, 90))
        return [Step("TURN", {"deg": -deg if has("left") or zh("左") else deg})]
    if has("open", "release", "drop") or zh("放開", "鬆開", "打開", "放下"):
        return [Step("GRIPPER_OPEN")]
    if has("grab", "close", "pick", "grip") or zh("抓", "夾", "拿"):
        return [Step("GRIPPER_OPEN"), Step("GRIPPER_CLOSE")]
    if has("colour", "color", "scan") or zh("顏色", "色"):
        return [Step("SCAN_COLOUR")]
    if has("distance", "look", "measure") or zh("距離", "量度"):
        return [Step("CHECK_DISTANCE")]
    if has("stop", "halt") or zh("停"):
        return [Step("STOP")]
    return []


def make_agents(backend):
    return [SafetyMonitorAgent(backend), MotionPlannerAgent(backend), ServoDriveAgent(backend)]


__all__ = ["OllamaBackend", "OfflineBackend", "make_agents", "PRIMITIVES"]
