# CLAUDE.md

Read [FOCUS.md](FOCUS.md) first. **REMEMBER STAY FOCUS**: this repo answers one question, *how do we know when to trust an AI, using a robot*, with two jobs: prove the hardware keeps its promises, and prove students learn.

- Before adding anything, apply the test in FOCUS.md. If it fails, add one line to its parking lot instead and tell the user.
- Do not change `rai1j/` or `pilot/cards.py` TEST cards while a study is running (see FOCUS.md, "freeze").
- Never write student names or personal data anywhere. Students are codes like `S07`. `results/` is gitignored and must stay that way.
- Run the tests: `python -m pytest -q` (Python 3.10+).
- `rai1j/` was copied from robot-ai-one-junior at the commit in `.core_from`.
