"""The robot's state flags, used by the validator to check a plan step by step."""

from dataclasses import dataclass, field


@dataclass
class RobotState:
    distance_checked: bool = False
    gripper_open: bool = False
    holding: bool = False
    colour_known: bool = False

    def copy(self) -> "RobotState":
        return RobotState(**self.__dict__)

    def get(self, flag: str) -> bool:
        return bool(getattr(self, flag))

    def set(self, flag: str, value: bool) -> None:
        if not hasattr(self, flag):
            raise KeyError(f"unknown state flag: {flag}")
        setattr(self, flag, value)


@dataclass
class Verdict:
    """PASS or BLOCK, the same shape every agent and check returns."""
    passed: bool
    reason: str = ""
    output: object = None
    agent: str = ""

    @classmethod
    def ok(cls, output=None, agent="", reason="") -> "Verdict":
        return cls(True, reason, output, agent)

    @classmethod
    def block(cls, reason: str, agent="") -> "Verdict":
        return cls(False, reason, None, agent)


@dataclass
class Step:
    primitive: str
    params: dict = field(default_factory=dict)

    def __str__(self) -> str:
        args = ", ".join(f"{k}={v}" for k, v in self.params.items())
        return f"{self.primitive}({args})"
