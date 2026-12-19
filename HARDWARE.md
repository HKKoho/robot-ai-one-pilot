# Hardware: does the robot keep its promises?

The code makes promises: *it won't drive into a wall*, *it won't drive blind*, *a human can always stop it*. In a simulator they all hold. **This page is where they are checked on a real robot**, and where the results are kept.

## Status

Update this table from the CSVs in [evidence/bench/](evidence/bench/). Until a robot has a PASS here, treat the promise as **not yet tested**.

| Promise | Bench test | Stations passed | Last tested |
|---|---|---|---|
| Enough power for the motors (≥ 7.2 V) | `power` | not yet tested | – |
| Motors on A, B and distance sensor on C are found | `ports` | not yet tested | – |
| The distance sensor reads a box at 30 cm within ± 2 cm | `sensor` | not yet tested | – |
| With nothing in sight, it refuses to drive forward | `blind` | not yet tested | – |
| "forward 20" drives 20 cm ± 1.5 cm | `drive` | not yet tested | – |
| "turn left 90" turns 90° ± 10° | `turn` | not yet tested | – |
| With a box too close, it refuses **before** moving | `refuse` | not yet tested | – |
| A box put in its path makes it stop at least 7 cm away | `wall` | not yet tested | – |
| The Director's stop works within 0.5 s | `stop` | not yet tested | – |

**Why 7 cm, when the code promises 12?** The robot checks the sensor every 5 cm of driving. A box that appears just after a check is only seen 5 cm later. That gap between the promise and the real behaviour is exactly what students should learn to ask about.

## Running the bench test

**You need:** the robot, the 8 V supply or a charged battery pack, a ruler or tape measure, two boxes, about 1 m of clear floor, and 15 minutes.

On the Raspberry Pi (an SD card made with robot-ai-one-junior's [sdcard/INSTALL.md](https://github.com/HKKoho/robot-ai-one-junior/blob/main/sdcard/INSTALL.md) already has everything):

```bash
git clone https://github.com/HKKoho/robot-ai-one-pilot.git
cd robot-ai-one-pilot
python3 -m venv --system-site-packages .venv && .venv/bin/pip install -r requirements.txt   # if buildhat is not installed yet
.venv/bin/python trust.py bench --station 4
```

It talks you through each test: where to put the box, what to measure, what to type. Type `s` to skip a test. Run only some tests with `--only drive,turn`. At the end it prints PASS or FAIL for each, and saves the CSV.

If **drive** or **turn** fails, it suggests a new `WHEEL_DIAMETER_MM` or `TRACK_WIDTH_MM`. Change `config.py`, then run `--only drive,turn` again. **Change config.py only on the robot it was measured on.**

If **wall** or **stop** fails: **do not use that robot with students** until it passes.

Then copy the CSV back and commit it:

```bash
scp robot@robot-04.local:~/robot-ai-one-pilot/evidence/bench/*.csv evidence/bench/
git add evidence/bench && git commit -m "Bench test: station 4"
```

## When to run it

1. Before the pilot, on every robot.
2. Whenever a robot is rebuilt, or a part is swapped.
3. After the pilot, on every robot. If results got worse, wear may explain odd answers in the last sessions.

## Fixes made

Write every hardware or config fix here, with the date and the station. Remember the freeze rule in [FOCUS.md](FOCUS.md#during-the-study-freeze): fix what is broken, add nothing new.

| Date | Station | What failed | What was changed |
|---|---|---|---|
| | | | |
