"""Checks of run.py on the real days: a label scored against itself gives
exactly 1 on every day, and a refused program is kept with its message
and runs nothing.

    python checks/check_run.py
"""

import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
from study import data  # noqa: E402


def check(condition, what):
    if not condition:
        sys.exit("FAILED: " + what)


days = data.days()
check(len(days) == 8, "eight exported days (found %d in %s)" % (len(days), os.path.abspath(data.PANELS)))

with tempfile.TemporaryDirectory() as tmp:
    env = dict(os.environ, FLOW_STUDY_REFUSED=os.path.join(tmp, "refused"),
               FLOW_STUDY_RESULTS=os.path.join(tmp, "results"))

    run = subprocess.run([sys.executable, "run.py", "checks/programs/echo_label.hto", "--label", "target"],
                         cwd=ROOT, env=env, capture_output=True, text=True)
    check(run.returncode == 0, "echo_label runs:\n" + run.stdout + run.stderr)
    with open(os.path.join(tmp, "results", "echo_label.json"), encoding="utf-8") as f:
        result = json.load(f)
    echo = result["outputs"]["echo"]
    check(result["days"] == days, "every day was run")
    check(echo["kind"] == "label", "a second label is marked as a label")
    check(all(abs(row["ic"] - 1.0) < 1e-12 for row in echo["days"]), "the label against itself is 1 every day")
    check(all(row["minutes"] > 300 for row in echo["days"]), "every day has more than 300 scored minutes")

    run = subprocess.run([sys.executable, "run.py", "checks/programs/refused.hto"],
                         cwd=ROOT, env=env, capture_output=True, text=True)
    check(run.returncode == 1, "a refused program exits 1")
    check("feature reads the future" in run.stdout, "the compiler's message is printed")
    kept = sorted(os.listdir(os.path.join(tmp, "refused")))
    check(len(kept) == 3 and kept[-1] == "LOG.md", "the program, its message and the log are kept: %s" % kept)
    check(not os.path.exists(os.path.join(tmp, "results", "refused.json")), "nothing was run")

print("run.py: every check passed on %d days" % len(days))
