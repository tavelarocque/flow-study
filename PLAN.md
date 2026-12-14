# Plan

Written before any result. Commit this file, and only then run the
study program on the real days. Anything changed after
the first real run goes in the "Changed after the first run" section at
the bottom, with the reason. That is what makes the numbers worth quoting.

## The question

Across about 200 NASDAQ stocks a day, does the order flow of the last
minutes (signed shares, buyer-initiated positive) rank the stocks by their
mid-quote return over the next minute? And how much better would the
same study have looked with five ordinary look-ahead mistakes, each of
which the compiler refuses?

## Data

Eight days, 200 stocks each, picked by a rule fixed before any of this
(hitherto's `export_panel.py`: every NASDAQ-listed common stock with an
execution against a displayed order, sorted by count, taken at evenly
spaced places): 2019-01-30, 2019-03-27, 2019-07-30, 2019-08-30, 2019-10-18,
2019-10-30, 2019-12-30, 2020-01-30.

Facts measured on the harness before any feature was written:

- On a one-minute clock, about 192 stocks have a next-minute return at
  each minute, but 65 to 70% of those returns are exactly zero: `mid` only
  changes when a stock trades, so a quiet stock's price is carried
  forward. Only 47 to 67 stocks a minute have a non-zero return.
- Among the stocks with the most trades in the 30 minutes before each
  minute (known at that minute), the share of next-minute returns that
  are exactly zero is 17% for the top 25, 28% for the top 50 and 47% for
  the top 100, averaged over the eight days.
- The score is a rank correlation, so anything that keeps each minute's
  order of stocks scores the same: `across(x, u, rank)`, `demean` or
  `zscore` of x over a universe scores like x over that universe.
  Changing the order (dividing by each stock's own typical size, say) is
  what makes a different feature.

## Measurement (fixed by the harness)

- At each whole minute, the rank correlation (IC) between a feature and
  the label across the stocks that have both, if there are at least 20.
- A day's IC is the mean over its minutes; the study's IC is the mean of
  the eight day ICs, with standard error sd / sqrt(8). Minutes within a
  day are not independent, so days are the unit.
- Correlation only. No profit, no trading costs, no portfolio.

## Decisions

1. **Which stocks count at a minute: the 50 busiest.** At each minute,
   the 50 stocks with the most trades in the 30 minutes before it
   (`top(rolling(trades, 30min, trailing, sum), 50)`), known at that
   minute and checked by the compiler. Every feature is ranked over them
   with `across(..., busy, rank)`, so a stock outside the 50 is not scored.
   Chosen over the top 25 (17% zero returns, too few stocks to rank) and
   the top 100 (47% zero returns).

2. **The label: the next minute's mid-quote return** on the one-minute
   clock, `lead(px, 1min) / px - 1`, where `px` is the last mid-quote at or
   before each minute. Only this label.

3. **Minutes scored: 10:00 to 15:55 New York time** (`--from 10:00 --to
   15:55`). The first 30 minutes are left out because the 30-minute count
   that picks the 50 is not full until then; the last 5 because the close
   behaves differently. Every day's data runs 9:30 to 16:00.

4. **The features.** The first is the primary result; the other three are
   secondary and reported as exploratory.
   1. **Flow surprise (primary).** Signed flow over the last 5 minutes
      divided by the stock's own standard deviation of one-minute flow
      over the last 30 minutes (missing until 10 minutes of data exist).
      Expected sign: positive.
   2. **Residual reversal.** The last 5 minutes of the stock's return
      less beta times QQQ's return, beta from `paired(..., 30min,
      trailing, beta)`. Expected sign: negative.
   3. **Absorption.** The stock's rank by flow surprise less its rank by
      last-5-minute return. Expected sign: negative.
   4. **Flow memory.** An exponentially decaying average (`ewm`) of
      one-minute flow over its own 30-minute standard deviation, at
      half-lives of 1, 3, 10 and 30 minutes, to show how fast the
      information fades. Reported as a curve, not tested one by one.

   Where they came from: flow surprise and absorption were in Tave's
   notes before they were discussed; residual reversal and flow memory
   came up in review and were adopted.

5. **The leaky comparisons.** Each is a refused draft, scored as a label
   next to its honest version, and each copies a mistake that is easy to
   make in pandas:

   | Mistake | Leaky version | Honest version |
   | --- | --- | --- |
   | Normalizing by the whole day's mean and spread | `zscore(flow_5m, full_sample)` | flow surprise |
   | `rolling(..., center=True)` | flow surprise with a 5-minute centred window | flow surprise |
   | `resample("1min")`, which labels a bar by its start | flow surprise from `bar(flow, 1min, sum, at_start)` | flow surprise |
   | Beta from a regression over a window centred on now | residual reversal with `paired(..., centred, beta)` | residual reversal |
   | The 50 busiest stocks over the whole day | flow surprise over `top(rolling(trades, 400min, centred, sum), 50)` | flow surprise |

   Every refused draft is kept in `refused/`, these five included.

6. **What counts as a finding.** For the primary feature only: its IC has
   the same sign on at least 7 of the 8 days, and |t| > 2.36 (the 5%
   two-sided cutoff with 7 degrees of freedom). The secondary features
   and the leaky comparisons are reported with their numbers and no test.
   Every number is reported whatever it turns out to be.

## Changed after the first run

1. **Added: the same features against the return one minute later**
   (`features/study_skip.hto`, label from t+1 to t+2). Reason: `mid` is
   the quote just before each execution, so the price at t leaves out the
   impact of the last trade before t, and part of the next-minute IC could
   be that stale price rather than a forecast. The ICs of the first run
   were high for one minute ahead and strongest for the shortest memory,
   which is what a stale price would give. Added after seeing those
   results. The primary result and its test are unchanged; this is
   reported beside them.
