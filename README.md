# Undervisited Radar

A program that reads one snapshot of Roblox game records and writes a ranked
shortlist of the games under 25,000 total visits most likely to pass 100,000
visits within the following 30 days.

## How it works

`main.py` (Python 3, standard library only) scores every eligible game with a
small gradient-boosted tree ensemble (80 trees, depth 3) fitted on the 12
public practice snapshots. Each game is described by 16 features:

- recent level and momentum: log mean of the last 3 and 7 daily visits,
  log-linear growth slope of the 14 daily counts, first-half vs second-half
  growth, last-day vs 7-day level, and a 3-day change;
- quality signals: favorites share of total visits and average session length;
- context: log age, log total visits, spike ratio, daily volatility, number of
  zero days, and log ratio of current level to the daily visits still needed
  to reach 100,000;
- platform drift: the snapshot's median daily-visit slope and the share of
  games still growing, computed over all games.

The week type shows in the platform drift: viral weeks drift up, quiet weeks
are flat, and weeks where nothing broke out drift down. The program uses that
to decide the expected number of breakouts — its own count estimate (the sum
of the top 20 predicted probabilities) clamped to the ranges the rules give
for the week type (quiet 2-4, normal 4-8, viral 11-18, nothing 0). It then
picks the list length that maximizes the expected score under the competition's
ranking formula, and outputs an empty list when the week looks like a
no-breakout week.

## Files

- `main.py` — the whole program: features, the fitted trees, ranking, output.
- `LICENSE` — MIT.

## Running

The grader runs `python3 main.py` with the snapshot mounted at
`/input/<id>.in`; the program writes `{"ranked": [...]}` to
`/output/<id>.out`. For a local check, pass the paths explicitly:

    python3 main.py <snapshot.in> <answer.out>

Output is deterministic: the same input always yields the same bytes.
