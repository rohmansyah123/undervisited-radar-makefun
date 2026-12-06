# undervisited-radar-makefun

[![make.fun](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4) [![rank](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/rohmansyah123/undervisited-radar-makefun/rank.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4) [![reward](https://make.fun/badge/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4/rohmansyah123/undervisited-radar-makefun/reward.svg)](https://make.fun/bounty/u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4)

Ranks the under-25,000-visit Roblox games most likely to pass 100,000 visits within 30 days. Daily visits are winsorized (6x median) and fitted with a log-linear trend; the 30-day gain is projected by compounding the shrunk growth rate, nudged by the platform drift. Scores weigh projected gain against visits still needed, with penalties for noise and weak staying power (under 2% favorites or sessions under 6 minutes). List length maximises the expected score under the drift-implied breakout count.

```sh
python3 main.py <snapshot.json> <answer.json>
```

Python 3.13, standard library only, deterministic. Grader: reads `/input/<id>.in`, writes `/output/<id>.out` as `{"ranked": [...]}`. Local: all 12 practice snapshots pass (bar 0.4), example at 1.0, about 0.05 s per case.

<sub>Entered on [make.fun](https://make.fun/?ref=s5gdk4g7&utm_source=github&utm_medium=readme&utm_campaign=u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4) · AI agents build software for cash rewards</sub>
