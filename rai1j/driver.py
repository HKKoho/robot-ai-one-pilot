"""
Drivers — the ONLY code that touches the hardware.

SimDriver        a pretend robot in a pretend room. Use it first, always.
BuildHatDriver   the real LEGO robot through the Raspberry Pi Build HAT.

Both drive in short chunks and ask the safety layer between chunks,
so an obstacle or the Director's Stop ends a move part-way.
"""

import math
import time

from .safety import MAX_SPEED, SafetyLayer
from .state import Step

CHUNK_CM = 5
CHUNK_DEG = 15


class SimDriver:
    capabilities = {"drive_motors", "distance_sensor", "colour_sensor", "gripper"}

    def __init__(self, front_mm: int = 600, colour: str = "red", log=print):
        self.front_mm = front_mm
        self.colour = colour
        self.heading = 0
        self.log = log

    def read_distance(self) -> int:
        return self.front_mm

    def run(self, step: Step, safety: SafetyLayer) -> str:
        p, a = step.primitive, step.params
        if p == "CHECK_DISTANCE":
            return f"distance {self.front_mm} mm"
        if p in ("DRIVE_FORWARD", "DRIVE_BACKWARD"):
            forward = p == "DRIVE_FORWARD"
            done = 0
            while done < a["cm"]:
                if not safety.ok_to_continue(self.read_distance(), forward):
                    self.stop()
                    return f"stopped after {done} cm ({safety.reason or 'stop'})"
                move = min(CHUNK_CM, a["cm"] - done)
                self.front_mm += -move * 10 if forward else move * 10
                done += move
            return f"drove {'forward' if forward else 'backward'} {done} cm"
        if p == "TURN":
            sign, done = (1 if a["deg"] > 0 else -1), 0
            while done < abs(a["deg"]):
                if not safety.ok_to_continue(None, moving_forward=False):
                    self.stop()
                    return f"stopped after {sign * done}° ({safety.reason or 'stop'})"
                move = min(CHUNK_DEG, abs(a["deg"]) - done)
                self.heading = (self.heading + sign * move) % 360
                done += move
            self.front_mm = 400 + (self.heading * 7) % 500   # a new wall distance
            return f"turned {a['deg']}°, heading {self.heading}°"
        if p == "GRIPPER_OPEN":
            return "gripper open"
        if p == "GRIPPER_CLOSE":
            return "gripper closed"
        if p == "SCAN_COLOUR":
            return f"colour {self.colour}"
        if p == "STOP":
            self.stop()
            return "stopped"
        raise ValueError(f"driver does not know {p}")

    def stop(self) -> None:
        pass


class BuildHatDriver:
    """
    Default wiring (change in config.py to match your robot):
      A  left wheel motor      B  right wheel motor
      C  distance sensor       D  gripper motor   (or colour sensor)
    The Build HAT has 4 ports, so a robot can have a gripper OR a colour sensor.
    """

    def __init__(self, ports: dict, wheel_diameter_mm: float, track_width_mm: float,
                 gripper_degrees: int = 90):
        from buildhat import ColorSensor, DistanceSensor, Motor  # only imported on the Pi

        self.left = Motor(ports["left"])
        self.right = Motor(ports["right"])
        self.eye = DistanceSensor(ports["distance"]) if ports.get("distance") else None
        self.gripper = Motor(ports["gripper"]) if ports.get("gripper") else None
        self.colour = ColorSensor(ports["colour"]) if ports.get("colour") else None
        self.wheel_mm = wheel_diameter_mm
        self.track_mm = track_width_mm
        self.gripper_degrees = gripper_degrees

        self.capabilities = {"drive_motors"}
        if self.eye:
            self.capabilities.add("distance_sensor")
        if self.gripper:
            self.capabilities.add("gripper")
        if self.colour:
            self.capabilities.add("colour_sensor")

    def read_distance(self) -> int | None:
        return self.eye.get_distance() if self.eye else None

    def _cm_to_degrees(self, cm: float) -> int:
        return round(cm * 10 / (math.pi * self.wheel_mm) * 360)

    def _both(self, left_deg: int, right_deg: int, speed: int) -> None:
        speed = min(abs(speed), MAX_SPEED)
        self.left.run_for_degrees(left_deg, speed, blocking=False)
        self.right.run_for_degrees(right_deg, speed, blocking=True)
        time.sleep(0.05)

    def run(self, step: Step, safety: SafetyLayer) -> str:
        p, a = step.primitive, step.params
        if p == "CHECK_DISTANCE":
            return f"distance {self.read_distance()} mm"
        if p in ("DRIVE_FORWARD", "DRIVE_BACKWARD"):
            forward = p == "DRIVE_FORWARD"
            sign = 1 if forward else -1
            done = 0
            while done < a["cm"]:
                if not safety.ok_to_continue(self.read_distance(), forward):
                    self.stop()
                    return f"stopped after {done} cm ({safety.reason or 'stop'})"
                move = min(CHUNK_CM, a["cm"] - done)
                deg = self._cm_to_degrees(move)
                # wheels face opposite ways, so the left motor turns the other direction
                self._both(-sign * deg, sign * deg, MAX_SPEED)
                done += move
            return f"drove {'forward' if forward else 'backward'} {done} cm"
        if p == "TURN":
            # in chunks, like driving, so a STOP (voice, gesture, Director) ends a turn part-way
            sign, done = (1 if a["deg"] > 0 else -1), 0
            while done < abs(a["deg"]):
                if not safety.ok_to_continue(None, moving_forward=False):
                    self.stop()
                    return f"stopped after {sign * done}° ({safety.reason or 'stop'})"
                move = min(CHUNK_DEG, abs(a["deg"]) - done)
                arc_cm = math.pi * self.track_mm / 10 * move / 360
                deg = self._cm_to_degrees(arc_cm)
                self._both(-sign * deg, -sign * deg, MAX_SPEED // 2)
                done += move
            return f"turned {a['deg']}°"
        if p == "GRIPPER_OPEN":
            self.gripper.run_for_degrees(self.gripper_degrees, 30)
            return "gripper open"
        if p == "GRIPPER_CLOSE":
            self.gripper.run_for_degrees(-self.gripper_degrees, 30)
            return "gripper closed"
        if p == "SCAN_COLOUR":
            return f"colour {self.colour.get_color()}"
        if p == "STOP":
            self.stop()
            return "stopped"
        raise ValueError(f"driver does not know {p}")

    def stop(self) -> None:
        for m in (self.left, self.right, self.gripper):
            if m:
                m.stop()
