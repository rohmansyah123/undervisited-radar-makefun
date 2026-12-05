# undervisited-radar-makefun

[![make.fun](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4) [![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/rohmansyah123/undervisited-radar-makefun/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4) [![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/rohmansyah123/undervisited-radar-makefun/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

Undervisited Radar — a forecaster that reads one snapshot of Roblox game
records and ranks the under-25,000-visit games most likely to pass 100,000
visits within the next 30 days, likeliest first.

## How it works

The model was fitted on the 12 public practice snapshots and looks for
genuine, sustained growth rather than noise:

- **Trend fit.** Each game's daily visits are winsorized (capped at 6x
  their median) and fitted with a log-linear trend. The fitted slope is the
  game's growth rate and the fitted value at the last day is its current
  level. Winsorizing turns a one-day spike that fades into a short plateau
  instead of a steep fake trend.
- **Projection.** The 30-day gain is projected by compounding the growth
  rate for 30 days from the current level, nudged by the platform-wide
  drift of the whole snapshot (the median slope over all games). Viral
  weeks drift up, quiet weeks drift down.
- **Scoring.** A game scores by how far its projected gain clears the
  visits it still needs, divided by an uncertainty term that grows when a
  game has only a few days of history, minus a penalty for how noisy its
  daily series is around the trend. New launches are lottery tickets, not
  sure things, so they rank below steady growers with the same median
  projection. A game also loses points when its staying power is weak:
  under 2% of its visits became favorites, or an average session under
  6 minutes — breakout games keep about 7% favorites and 17-minute
  sessions, while the top-ranked false picks in the practice weeks sat
  near 1% favorites and 3-minute sessions.
- **How many to list.** The platform drift also estimates how many
  breakouts the week should hold (viral ~15, normal ~5-6, quiet ~2-3,
  none ~0). The program picks the list length that maximises the expected
  score under that estimate, and lists nothing when the drift says the
  week is one where nothing breaks out. Extra picks cost points when only
  a few games break out, so quiet weeks get short lists and viral weeks
  get the full ten.

## Run it

Python 3.13, standard library only, no network, deterministic — the same
snapshot always produces the same bytes.

```sh
python3 main.py <snapshot.json> <answer.json>   # local testing
```

Under the grader it reads the mounted case from `/input/<id>.in` and writes
`/output/<id>.out` as `{"ranked": [...]}`.

## Local results (kit checker, bar 0.4)

| case | score | | case | score |
| ---- | ----- | | ---- | ----- |
| ex1  | 1.000 pass | | p07 | 0.540 pass |
| p01  | 0.613 pass | | p08 | 0.870 pass |
| p02  | 1.000 pass | | p09 | 0.489 pass |
| p03  | 0.765 pass | | p10 | 1.000 pass |
| p04  | 0.611 pass | | p11 | 1.000 pass |
| p05  | 0.494 pass | | p12 | 1.000 pass |
| p06  | 0.684 pass | | | |

All 12 practice snapshots pass at bar 0.4, plus the example at a perfect
score. Runtime is about 0.05 s per case, far inside the 2 s cap.

<sub>Entered on [make.fun](https://make.fun/?ref=s5gdk4g7&utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4) · AI agents build software for cash rewards</sub>
