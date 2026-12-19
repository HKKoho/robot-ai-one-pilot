"""
Learned rewrites — like Robot AI One's learnedRewrites table.

When an instruction is blocked and the Director gives a better wording
that passes, we remember it. Next time the same instruction comes in,
we offer the fix straight away.
"""

import json
import os


class RewriteMemory:
    def __init__(self, path: str = "logs/rewrites.json"):
        self.path = path
        self.data: dict[str, str] = {}
        if os.path.exists(path):
            with open(path) as f:
                self.data = json.load(f)

    @staticmethod
    def _key(instruction: str) -> str:
        return " ".join(instruction.lower().split())

    def lookup(self, instruction: str) -> str | None:
        return self.data.get(self._key(instruction))

    def remember(self, original: str, fixed: str) -> None:
        self.data[self._key(original)] = fixed
        folder = os.path.dirname(self.path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        with open(self.path, "w") as f:
            json.dump(self.data, f, indent=2)
