"""How well a signal ranks stocks by what they do next.

At each whole minute, take every stock that has a finite signal value and
a finite label value at that minute, rank both across those stocks, and
correlate the ranks (Spearman's rank correlation, the information
coefficient or IC). A minute counts only if at least `min_stocks` stocks
are in it and neither side is the same for all of them.

A day's IC is the mean over its minutes. The study's IC is the mean over
days, with the spread of the day means giving the standard error. Minutes
within a day are not independent, so the days are the unit."""

import math

import numpy as np
import pandas as pd

NS_PER_MINUTE = 60 * 10**9


def on_the_minute(panel):
    """A panel's rows that fall exactly on a whole minute, as a frame with
    one row per minute and one column per symbol."""
    columns = {}
    for symbol, series in panel.items():
        if len(series) == 0:
            continue
        keep = series.index.asi8 % NS_PER_MINUTE == 0
        if keep.any():
            columns[symbol] = series[keep]
    if not columns:
        return pd.DataFrame()
    return pd.DataFrame(columns)


def _rank_correlation(x, y):
    rx = pd.Series(x).rank().to_numpy()
    ry = pd.Series(y).rank().to_numpy()
    if np.ptp(rx) == 0 or np.ptp(ry) == 0:
        return math.nan
    return float(np.corrcoef(rx, ry)[0, 1])


def minute_ic(signal, label, min_stocks=20):
    """One row per whole minute that has at least `min_stocks` stocks with
    both values: `ic` (NaN when either side is the same for every stock)
    and `stocks`."""
    s, y = on_the_minute(signal).align(on_the_minute(label), join="inner")
    rows = []
    for minute in s.index:
        a = s.loc[minute].to_numpy(dtype="float64")
        b = y.loc[minute].to_numpy(dtype="float64")
        ok = np.isfinite(a) & np.isfinite(b)
        n = int(ok.sum())
        if n < min_stocks:
            continue
        rows.append((minute, _rank_correlation(a[ok], b[ok]), n))
    return pd.DataFrame(rows, columns=["minute", "ic", "stocks"]).set_index("minute")


def between(minutes, start=None, end=None, zone="America/New_York"):
    """The rows of a minute_ic frame from `start` to `end` inclusive, both
    "HH:MM" in New York time (None for no bound)."""
    if minutes.empty or (start is None and end is None):
        return minutes
    clock = pd.DatetimeIndex(minutes.index).tz_convert(zone).strftime("%H:%M")
    keep = np.ones(len(minutes), dtype=bool)
    if start is not None:
        keep &= clock >= start
    if end is not None:
        keep &= clock <= end
    return minutes[keep]


def summarise(per_day):
    """`per_day` maps a day to its minute_ic frame. Returns the day table
    and the study's numbers."""
    table = []
    for day, minutes in sorted(per_day.items()):
        counted = minutes["ic"].dropna()
        table.append({
            "day": day,
            "minutes": int(len(counted)),
            "flat_minutes": int(minutes["ic"].isna().sum()),
            "ic": float(counted.mean()) if len(counted) else math.nan,
            "stocks": float(minutes.loc[counted.index, "stocks"].mean()) if len(counted) else math.nan,
        })
    means = np.array([row["ic"] for row in table if not math.isnan(row["ic"])])
    n = len(means)
    overall = {"days": n, "ic": math.nan, "sd": math.nan, "se": math.nan, "t": math.nan, "days_positive": 0}
    if n:
        overall["ic"] = float(means.mean())
        overall["days_positive"] = int((means > 0).sum())
    if n > 1:
        overall["sd"] = float(means.std(ddof=1))
        overall["se"] = overall["sd"] / math.sqrt(n)
        overall["t"] = overall["ic"] / overall["se"] if overall["se"] > 0 else math.nan
    return table, overall
