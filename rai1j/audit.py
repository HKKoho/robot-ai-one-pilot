"""
Audit log — every instruction, verdict and move, written BEFORE the motors move.

Same rule as Robot AI One: if the robot did something, the log already says
what it was about to do and who approved it.
"""

import csv
import datetime as dt
import os
import threading
import uuid

FIELDS = ["time", "session", "event", "agent", "detail"]


class AuditLog:
    def __init__(self, path: str = "logs/audit.csv"):
        self.path = path
        self.session = uuid.uuid4().hex[:8]
        self._lock = threading.Lock()   # voice and gesture listeners write from other threads
        folder = os.path.dirname(path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        if not os.path.exists(path):
            with open(path, "w", newline="") as f:
                csv.writer(f).writerow(FIELDS)

    def write(self, event: str, detail: str = "", agent: str = "") -> None:
        row = [dt.datetime.now().isoformat(timespec="seconds"), self.session, event, agent, detail]
        with self._lock, open(self.path, "a", newline="") as f:
            csv.writer(f).writerow(row)
            f.flush()
            os.fsync(f.fileno())   # make sure it is on the SD card before we move
