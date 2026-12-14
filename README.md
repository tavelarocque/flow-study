# Order flow and the next minute

A small study of whether recent order flow ranks NASDAQ stocks by their
next-minute return, on eight days of 200 stocks each from NASDAQ
TotalView-ITCH. Every feature is written in
[Hitherto](https://github.com/tavelarocque/hitherto), a language whose
compiler refuses a feature that reads the future, installed from PyPI
(`hitherto==0.13.0`).

Status: done. The plan was committed before any result (`b497950`); one check was added after the first run and is marked as such.

## Results

Eight days, the 50 stocks with the most trades in the previous 30 minutes,
minutes 10:00 to 15:55 New York time. IC is the rank correlation across
those stocks at each minute, averaged over each day and then over the
eight days; the standard error is from the eight day means.

| Feature | Expected | IC, next minute | t | Days > 0 | IC, minute after next | t |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Flow surprise (primary) | + | +0.047 | +8.2 | 8/8 | +0.010 | +2.6 |
| Residual reversal | − | −0.047 | −6.4 | 0/8 | −0.013 | −2.6 |
| Absorption | − | +0.084 | +20.8 | 8/8 | +0.023 | +5.6 |
| Flow memory, half-life 1 min | + | +0.087 | +12.6 | 8/8 | +0.016 | +3.6 |
| Flow memory, 3 min | + | +0.058 | +9.6 | 8/8 | +0.014 | +3.1 |
| Flow memory, 10 min | + | +0.033 | +7.1 | 8/8 | +0.012 | +2.9 |
| Flow memory, 30 min | + | +0.022 | +4.7 | 8/8 | +0.011 | +2.5 |

- **The primary result meets the test fixed in PLAN.md**: the same sign on
  8 of 8 days and |t| above 2.36.
- **Most of it is in the first minute.** Against the return from t+1 to
  t+2, flow surprise falls from +0.047 to +0.010 (7 of 8 days). The price
  at t is the quote just before the last trade, so it misses that trade's
  impact, and some of the first minute is that stale price coming in. This
  data cannot separate that from a real forecast that fades within a
  minute. The check was added after the first run (PLAN.md).
- **Absorption had the wrong sign.** It is the flow rank less the return
  rank, and both point the same way (flow forecasts up, a past rise
  forecasts down), so it adds the two signals. Nothing here supports the
  idea that buying which has not moved the price forecasts a fall.
- **Flow memory fades with the half-life**, from +0.087 at one minute to
  +0.022 at thirty.

### Five refused look-aheads

Each was written as a feature and refused by the compiler (kept in
`refused/`, listed in `refused/LOG.md`), then declared a `label`, which the
compiler allows to read the future, so it could be scored.

| Mistake | Compiler | IC | Honest IC |
| --- | --- | ---: | ---: |
| Flow bars stamped with their start, pandas' `resample("1min")` default | +1min | +0.196 | +0.047 |
| A 5-minute window centred on now, `rolling(center=True)` | +2min | +0.168 | +0.047 |
| The 50 busiest stocks over the whole day | +200min | +0.050 | +0.047 |
| Normalizing by the whole day's mean and spread | whole sample | +0.037 | +0.047 |
| Beta from a window centred on now | +15min | −0.046 | −0.047 |

The two leaks that put part of the next minute inside the feature made
it look 3.6 and 4.2 times as strong. The other three were refused for the
same reason, that they cannot be computed live, but did not flatter the
result on these days.

### What this does not show

- That any of it makes money. These are correlations; no trading costs
  were estimated, and crossing the spread every minute is not free.
- Anything beyond eight days and these stocks. Minutes within a day are
  not independent, so the eight days are the sample.
- That flow surprise beats a simpler signal. It was not compared with
  one.

## Layout

```
PLAN.md                 the plan, written before any result
features/study.hto      the study's program (features and label)
features/study_skip.hto the same against the return from t+1 to t+2
features/drafts/        the five look-ahead drafts the compiler refused
features/leaky.hto      those five, as labels, next to their honest versions
run.py                  compiles a program and scores every output against its label
study/data.py           loads one exported day
study/evaluate.py       the score: rank correlation across stocks at each minute
refused/                every draft the compiler refused, with its message (LOG.md lists them)
results/                one JSON file per program run
checks/                 checks of the harness on invented and real data
```

## Running

```
python3.13 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python checks/check_evaluate.py
.venv/bin/python checks/check_run.py
.venv/bin/python run.py features/study.hto --from 10:00 --to 15:55
.venv/bin/python run.py features/study_skip.hto --from 10:00 --to 15:55
.venv/bin/python run.py features/leaky.hto --label fwd --from 10:00 --to 15:55
```

The data is not in this repository. `FLOW_STUDY_PANELS` points at the
folder of exported days (written by hitherto's `scripts/export_panel.py`);
by default it is the hitherto checkout next to this one.
