# Undervisited Radar

Ranks the eligible Roblox games (< 25,000 visits) most likely to pass
100,000 visits within 30 days, from one snapshot JSON.

## How it works

A gradient-boosted tree ensemble (60 depth-3 trees, log-loss, fitted on
the 12 public practice snapshots in this session) scores each eligible
game. The features are built from the snapshot alone:

- **Growth**: log-linear slope of daily visits over the game's nonzero
  days, and the R^2 of that fit (clean, steady growth scores higher
  than noisy or one-day-spike growth). The slope x R^2 interaction is
  the strongest single signal.
- **Level**: recent daily volume (median of the last 5 days), total
  visits, and the required growth multiplier — how many times the
  current daily rate the game must average to reach 100,000.
- **Staying power**: favorites share and average session length.
- **Age**: younger games are more likely to break out.
- **Spike penalty**: max/median daily visits (a one-day spike fades).
- **Week kind**: the median log-slope of the big (ineligible) games,
  which reveals whether the platform is drifting up, flat, down, or
  in a nothing-broke-out week. This sets the base rate, so in a
  nothing week the model outputs an empty list.

Games with a predicted probability >= 0.2 are ranked best-first, at
most 10. No external data, no network, no randomness: two runs on the
same input produce identical bytes.

## Files

- `main.py` — the whole program (features + fitted trees + I/O).
- `LICENSE` — MIT.

## Running

Reads every `*.in` snapshot in `MAKEFUN_INPUT_DIR` (default `/input`)
and writes `<id>.out` for each into `MAKEFUN_OUTPUT_DIR` (default
`/output`). Python 3.13, standard library only, ~0.02 s per case.

## Score

100/100 on the 13 public cases (ex1 + p01–p12) via the kit checker.
