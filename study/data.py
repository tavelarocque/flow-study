"""The eight exported days of 200 NASDAQ stocks.

Each day is a folder written by hitherto's scripts/export_panel.py:
mid.parquet and flow.parquet (columns symbol, ts, value), index.parquet
(columns ts, value) and panel.json. The data comes from NASDAQ
TotalView-ITCH and is not in this repository. FLOW_STUDY_PANELS says
where the folders are; without it, the hitherto checkout next to this
one is used."""

import json
import os

import pandas as pd

PANELS = os.environ.get(
    "FLOW_STUDY_PANELS",
    os.path.join(os.path.dirname(__file__), "..", "..", "hitherto", "demo", "data", "panels"),
)
FILES = ("mid.parquet", "flow.parquet", "index.parquet", "panel.json")


def days(panels_dir=PANELS):
    """Every day with all four files, in date order."""
    if not os.path.isdir(panels_dir):
        return []
    return sorted(
        day for day in os.listdir(panels_dir)
        if all(os.path.exists(os.path.join(panels_dir, day, f)) for f in FILES)
    )


def _index(values):
    index = pd.DatetimeIndex(values)
    return index.as_unit("ns") if hasattr(index, "as_unit") else index


def read_panel(path):
    """A panel: a dict from symbol to a Series of floats indexed by UTC
    timestamps, in symbol order."""
    frame = pd.read_parquet(path)
    return {
        str(symbol): pd.Series(rows["value"].to_numpy(dtype="float64"), index=_index(rows["ts"]))
        for symbol, rows in frame.groupby("symbol", sort=True)
    }


def read_stream(path):
    frame = pd.read_parquet(path)
    return pd.Series(frame["value"].to_numpy(dtype="float64"), index=_index(frame["ts"]))


def load_day(day, panels_dir=PANELS):
    """{"mid", "flow", "index", "about"} for one day. A stock with a trade
    and no usable quote is in `flow` and missing from `mid`."""
    folder = os.path.join(panels_dir, day)
    with open(os.path.join(folder, "panel.json"), encoding="utf-8") as f:
        about = json.load(f)
    return {
        "mid": read_panel(os.path.join(folder, "mid.parquet")),
        "flow": read_panel(os.path.join(folder, "flow.parquet")),
        "index": read_stream(os.path.join(folder, "index.parquet")),
        "about": about,
    }
