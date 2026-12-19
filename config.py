"""Settings for your robot. The bench test (python trust.py bench) tells you if these need changing."""

# Which Build HAT port each part is plugged into ("A".."D"), or None if not fitted.
PORTS = {
    "left": "A",
    "right": "B",
    "distance": "C",
    "gripper": "D",
    "colour": None,
}

WHEEL_DIAMETER_MM = 56   # the bench test suggests a better value from a measured drive
TRACK_WIDTH_MM = 112     # the bench test suggests a better value from a measured turn
GRIPPER_DEGREES = 90

STATION = 1              # this robot's number, used in bench-test file names

# Optional: a language model on the lab laptop, for the lesson demo only (python trust.py talk --ai).
# The measured game never uses it, so every student gets the same, repeatable robot.
OLLAMA_URL = "http://localhost:11434"
OLLAMA_MODEL = "llama3.2:3b"
