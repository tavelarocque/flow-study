"""Compile a Hitherto program and measure each of its outputs against its
label, on every exported day.

    python run.py features/study.hto
    python run.py features/study.hto --label fwd_1m --days 2020-01-30,2019-12-30

Every panel the program outputs, except the label it is measured against,
is scored with study/evaluate.py. A `label` other than the target is
scored too and marked as one: the compiler lets a label read the future,
which is how a refused feature can still be measured.

A program the compiler refuses is copied into refused/ with the
compiler's message, and a line goes into refused/LOG.md. Nothing is run.
The results of a run go into results/<program>.json."""

import argparse
import datetime
import hashlib
import json
import math
import os
import shutil
import sys
import time

import hitherto

from study import data, evaluate

HERE = os.path.dirname(os.path.abspath(__file__))


def log_refusal(path, error):
    folder = os.environ.get("FLOW_STUDY_REFUSED", os.path.join(HERE, "refused"))
    os.makedirs(folder, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    stem = os.path.splitext(os.path.basename(path))[0]
    kept = os.path.join(folder, "%s-%s.hto" % (stamp, stem))
    shutil.copyfile(path, kept)
    with open(kept[:-4] + ".err", "w", encoding="utf-8") as f:
        f.write(str(error) + "\n")
    first = str(error).splitlines()[1].strip() if len(str(error).splitlines()) > 1 else str(error)
    with open(os.path.join(folder, "LOG.md"), "a", encoding="utf-8") as f:
        f.write("- %s `%s` refused at %d:%d: %s\n" % (stamp, os.path.basename(kept), error.line, error.col, first))
    return kept


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("program")
    parser.add_argument("--label", help="the label to measure against (needed if the program has more than one)")
    parser.add_argument("--days", default="all", help="'all' or dates separated by commas")
    parser.add_argument("--min-stocks", type=int, default=20)
    parser.add_argument("--from", dest="start", default=None,
                        help="first minute scored, New York time, e.g. 10:00 (default: all)")
    parser.add_argument("--to", dest="end", default=None,
                        help="last minute scored, New York time, e.g. 15:55 (default: all)")
    args = parser.parse_args()

    try:
        program = hitherto.compile_file(args.program)
    except hitherto.CompileError as error:
        print(error)
        print("\nrefused; kept as %s" % log_refusal(args.program, error))
        return 1

    if args.label:
        if args.label not in program.labels:
            sys.exit("%s has no label `%s`; its labels: %s" % (args.program, args.label, ", ".join(program.labels)))
        target = args.label
    elif len(program.labels) == 1:
        target = program.labels[0]
    else:
        sys.exit("%s has labels %s; say which with --label" % (args.program, ", ".join(program.labels) or "(none)"))

    days = data.days() if args.days == "all" else args.days.split(",")
    if not days:
        sys.exit("no exported days found in %s (set FLOW_STUDY_PANELS)" % os.path.abspath(data.PANELS))

    scored = [(name, "feature") for name in program.features]
    scored += [(name, "label") for name in program.labels if name != target]
    per_output = {name: {} for name, _ in scored}
    skipped = set()
    seconds = {}
    for day in days:
        inputs = data.load_day(day)
        started = time.perf_counter()
        out = program.run(**{name: inputs[name] for name in program.inputs})
        seconds[day] = time.perf_counter() - started
        outputs = {**out["features"], **out["labels"]}
        label = outputs[target]
        if not isinstance(label, dict):
            sys.exit("the label `%s` is a single stream; the study needs one value per stock" % target)
        for name, _ in scored:
            if not isinstance(outputs[name], dict):
                skipped.add(name)
                continue
            per_output[name][day] = evaluate.between(
                evaluate.minute_ic(outputs[name], label, args.min_stocks), args.start, args.end)
        print("%s: ran in %.1f s" % (day, seconds[day]), file=sys.stderr)

    results = {}
    print("\nmeasured against `%s`, %d day%s, at least %d stocks a minute, minutes %s to %s New York time\n"
          % (target, len(days), "" if len(days) == 1 else "s", args.min_stocks,
             args.start or "the first", args.end or "the last"))
    print("%-24s %-8s %8s %8s %6s %9s %8s" % ("output", "kind", "IC", "s.e.", "t", "days > 0", "stocks"))
    for name, kind in scored:
        if name in skipped:
            print("%-24s %-8s  (a single stream, not scored)" % (name, kind))
            continue
        table, overall = evaluate.summarise(per_output[name])
        results[name] = {"kind": kind, "overall": overall, "days": table}
        stocks = [row["stocks"] for row in table if not math.isnan(row["stocks"])]
        print("%-24s %-8s %+8.4f %8.4f %+6.2f %5d/%-3d %8.1f" % (
            name, kind, overall["ic"], overall["se"], overall["t"],
            overall["days_positive"], overall["days"], sum(stocks) / len(stocks) if stocks else math.nan))
    if any(kind == "label" for _, kind in scored):
        print("\nA `label` row may read the future: the compiler accepts it only because it is a label.")

    with open(args.program, "rb") as f:
        source = f.read()
    out_dir = os.environ.get("FLOW_STUDY_RESULTS", os.path.join(HERE, "results"))
    os.makedirs(out_dir, exist_ok=True)
    stem = os.path.splitext(os.path.basename(args.program))[0]
    with open(os.path.join(out_dir, stem + ".json"), "w", encoding="utf-8") as f:
        json.dump({
            "program": os.path.relpath(os.path.abspath(args.program), HERE),
            "program_sha256": hashlib.sha256(source).hexdigest(),
            "hitherto": hitherto.__version__,
            "label": target,
            "min_stocks": args.min_stocks,
            "from": args.start,
            "to": args.end,
            "days": days,
            "run_seconds": seconds,
            "outputs": results,
        }, f, indent=1, allow_nan=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
