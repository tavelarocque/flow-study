# Order flow and the next minute

A small study of whether recent order flow ranks NASDAQ stocks by their
next-minute return, on eight days of 200 stocks each from NASDAQ
TotalView-ITCH. Every feature is written in
[Hitherto](https://github.com/tavelarocque/hitherto), a language whose
compiler refuses a feature that reads the future, installed from PyPI
(`hitherto==0.13.0`).

Status: harness built and checked; plan decided (PLAN.md); features not yet written; no results.

## Layout

```
PLAN.md                 the plan, written before any result
features/study.hto      the study's program (features and label)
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
.venv/bin/python run.py features/study.hto
```

The data is not in this repository. `FLOW_STUDY_PANELS` points at the
folder of exported days (written by hitherto's `scripts/export_panel.py`);
by default it is the hitherto checkout next to this one.
