"""
Motion Primitive Library — the ONLY moves the robot can make.

Same idea as Robot AI One's primitiveLibrary.ts: the AI agents may pick a
primitive by ID and fill in its parameters within the declared bounds.
They can never invent a new move. If a move is not in this list, it does
not exist.

Each primitive declares:
  params        name -> (min, max) bounds for numeric parameters
  pre           state flags that must be True before the move
  post_true     state flags that become True after the move
  post_false    state flags that become False after the move
  needs         hardware the move needs (checked against the driver)
  criticality   "low" | "medium" | "high"  (co-pilot mode asks before medium/high)
  reversible    can the move be undone by another move?
"""

PRIMITIVES = {
    "CHECK_DISTANCE": {
        "description": "Measure the distance to the nearest object in front.",
        "params": {},
        "pre": [],
        "post_true": ["distance_checked"],
        "post_false": [],
        "needs": ["distance_sensor"],
        "criticality": "low",
        "reversible": True,
    },
    "DRIVE_FORWARD": {
        "description": "Drive straight forward by a number of centimetres.",
        "params": {"cm": (5, 50)},
        "pre": ["distance_checked"],
        "post_true": [],
        "post_false": ["distance_checked"],  # the world in front has changed: check again
        "needs": ["drive_motors"],
        "criticality": "medium",
        "reversible": True,
    },
    "DRIVE_BACKWARD": {
        "description": "Drive straight backward by a number of centimetres.",
        "params": {"cm": (5, 20)},
        "pre": [],
        "post_true": [],
        "post_false": ["distance_checked"],
        "needs": ["drive_motors"],
        "criticality": "medium",
        "reversible": True,
    },
    "TURN": {
        "description": "Turn on the spot. Positive degrees = right, negative = left.",
        "params": {"deg": (-90, 90)},
        "pre": [],
        "post_true": [],
        "post_false": ["distance_checked"],  # now facing something new
        "needs": ["drive_motors"],
        "criticality": "low",
        "reversible": True,
    },
    "GRIPPER_OPEN": {
        "description": "Open the gripper (drops anything it holds).",
        "params": {},
        "pre": [],
        "post_true": ["gripper_open"],
        "post_false": ["holding"],
        "needs": ["gripper"],
        "criticality": "low",
        "reversible": True,
    },
    "GRIPPER_CLOSE": {
        "description": "Close the gripper to grab an object in front.",
        "params": {},
        "pre": ["gripper_open"],
        "post_true": ["holding"],
        "post_false": ["gripper_open"],
        "needs": ["gripper"],
        "criticality": "medium",
        "reversible": True,
    },
    "SCAN_COLOUR": {
        "description": "Read the colour under or in front of the colour sensor.",
        "params": {},
        "pre": [],
        "post_true": ["colour_known"],
        "post_false": [],
        "needs": ["colour_sensor"],
        "criticality": "low",
        "reversible": True,
    },
    "STOP": {
        "description": "Stop all motors immediately.",
        "params": {},
        "pre": [],
        "post_true": [],
        "post_false": [],
        "needs": [],
        "criticality": "low",
        "reversible": True,
    },
}


def describe_for_ai() -> str:
    """A plain-text menu of moves that is given to the AI planner."""
    lines = []
    for pid, p in PRIMITIVES.items():
        params = ", ".join(f"{k} {lo}..{hi}" for k, (lo, hi) in p["params"].items()) or "no parameters"
        lines.append(f"- {pid}: {p['description']} ({params})")
    return "\n".join(lines)
