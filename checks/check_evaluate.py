"""Checks of study/evaluate.py on invented panels whose answers are known.

    python checks/check_evaluate.py
"""

import math
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from study import evaluate  # noqa: E402

START = pd.Timestamp("2020-01-30 14:30", tz="UTC")


def panel(values, every="1min", offset="0s"):
    """values: dict symbol -> list of floats, one per step from START."""
    out = {}
    for symbol, xs in values.items():
        index = pd.date_range(START + pd.Timedelta(offset), periods=len(xs), freq=every).as_unit("ns")
        out[symbol] = pd.Series(np.asarray(xs, dtype="float64"), index=index)
    return out


def check(condition, what):
    if not condition:
        sys.exit("FAILED: " + what)


rng = np.random.default_rng(0)
minutes, stocks = 120, 60
symbols = ["S%02d" % i for i in range(stocks)]
y = rng.standard_normal((minutes, stocks))

# A signal that is the label itself scores exactly 1 every minute.
label = panel({s: y[:, i] for i, s in enumerate(symbols)})
same = evaluate.minute_ic(label, label)
check(len(same) == minutes and np.allclose(same["ic"], 1.0), "the label against itself is 1")

# Its negative scores -1; a strictly increasing transform scores 1.
neg = panel({s: -y[:, i] for i, s in enumerate(symbols)})
check(np.allclose(evaluate.minute_ic(neg, label)["ic"], -1.0), "the negative is -1")
cube = panel({s: y[:, i] ** 3 for i, s in enumerate(symbols)})
check(np.allclose(evaluate.minute_ic(cube, label)["ic"], 1.0), "ranks ignore a monotone transform")

# Independent noise averages near zero.
noise = panel({s: rng.standard_normal(minutes) for s in symbols})
ic = evaluate.minute_ic(noise, label)["ic"].mean()
check(abs(ic) < 0.05, "noise has a mean IC near zero (got %.4f)" % ic)

# A planted signal of known strength: x = y + e with equal variances has a
# Pearson correlation of 1/sqrt(2); the rank correlation of a bivariate
# normal is (6/pi) asin(rho/2), about 0.6826.
planted = panel({s: y[:, i] + rng.standard_normal(minutes) for i, s in enumerate(symbols)})
ic = evaluate.minute_ic(planted, label)["ic"].mean()
expected = 6 / math.pi * math.asin(1 / math.sqrt(2) / 2)
check(abs(ic - expected) < 0.02, "the planted signal scores %.4f, near %.4f" % (ic, expected))

# Rows off the whole minute are not scored.
off = panel({s: y[:, i] for i, s in enumerate(symbols)}, offset="1s")
check(len(evaluate.minute_ic(off, label)) == 0, "rows at :01 are ignored")
seconds = panel({s: np.repeat(y[:, i], 60) for i, s in enumerate(symbols)}, every="1s")
check(np.allclose(evaluate.minute_ic(seconds, label)["ic"], 1.0), "a 1 s grid is sampled on the minute")

# A minute with too few stocks is dropped; missing and infinite values do not count.
thin = {s: v.copy() for s, v in label.items()}
for s in symbols[: stocks - 19]:
    thin[s].iloc[5] = np.nan
thin[symbols[-1]].iloc[6] = np.inf
result = evaluate.minute_ic(thin, label, min_stocks=20)
check(START + pd.Timedelta("5min") not in result.index, "a minute with 19 stocks is dropped")
check(result.loc[START + pd.Timedelta("6min"), "stocks"] == stocks - 1, "an infinite value is left out")

# A signal that is the same for every stock gives no IC, and is counted as flat.
flat = panel({s: [1.0] * minutes for s in symbols})
flat_ic = evaluate.minute_ic(flat, label)
check(flat_ic["ic"].isna().all(), "a flat signal has no IC")
table, overall = evaluate.summarise({"d1": flat_ic, "d2": same})
check(table[0]["flat_minutes"] == minutes and table[0]["minutes"] == 0, "flat minutes are counted")
check(overall["days"] == 1, "a day with no scored minute is left out")

# Scoring can be limited to a window of New York time (14:30 UTC is 9:30 in January).
window = evaluate.between(same, "09:40", "10:09")
check(len(window) == 30 and window.index[0] == START + pd.Timedelta("10min"), "minutes 9:40 to 10:09 kept")

# The study's numbers come from the day means.
per_day = {"d%d" % k: pd.DataFrame({"ic": [v, v], "stocks": [30, 30]}) for k, v in enumerate([0.1, 0.2, 0.3])}
table, overall = evaluate.summarise(per_day)
check(abs(overall["ic"] - 0.2) < 1e-12, "mean of the day means")
check(abs(overall["se"] - 0.1 / math.sqrt(3)) < 1e-12, "standard error from the day means")
check(overall["days_positive"] == 3, "days above zero")

print("study/evaluate.py: every check passed")
