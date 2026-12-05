#!/usr/bin/env python3
"""Undervisited Radar: rank the next Roblox breakout.

Reads one snapshot of Roblox game records and writes a ranked list of at
most 10 eligible game ids (visits < 25,000) predicted to pass 100,000 visits
within the 30 days after the snapshot, likeliest first.

Usage (grader contract): the program finds the single mounted case with a
glob over /input/*.in and writes /output/<same stem>.out.
Local testing:  python3 main.py <input.json> <output.json>

Method (fitted on the 12 public practice snapshots):
  * Each game's daily visits are winsorized (capped at 6x their median) and
    fitted with a log-linear trend over the days since release. The fitted
    slope is the game's growth rate; the fitted value at the last day is its
    current level. One-day spikes that fade are handled by the winsorizing:
    a spike becomes a short plateau instead of a steep fake trend.
  * Future 30-day gain is projected by compounding the (shrunk) growth rate
    for 30 days from the current level. The growth rate is nudged by the
    platform-wide drift of the whole snapshot (median slope over all games),
    which separates viral weeks (everything drifts up) from quiet weeks and
    from weeks where nothing breaks out.
  * A game is scored by z = (log projected gain - log visits still needed)
    / sigma, minus a penalty for how noisy its daily series is around the
    trend (noisy "growth" is less trustworthy). Few-days-old launches get a
    wide sigma, so they rank below steady growers with the same median
    projection -- they are lottery tickets, not sure things. A game also
    loses z when its staying power is weak: fewer than 2% of its visits
    became favorites, or an average session under 6 minutes (breakouts
    keep ~7% favorites and ~17-minute sessions; only 2 of the 68 practice
    breakouts fall below either floor). High favorites/session never add
    z -- extreme values there are noise, not signal.
  * How many games to list is decided, not fixed: the platform drift also
    estimates how many breakouts the week should hold (viral ~15, normal
    ~5-6, quiet ~2-3, none ~0). The program picks the list length that
    maximises the expected nDCG-style score under that estimate, and lists
    nothing at all when the drift says the week is a no-breakout week.
    Listing extra games costs points when only a few games break out, so
    quiet weeks get short lists and viral weeks get the full ten.

Python 3.13, standard library only, no network, deterministic.
"""

import glob
import json
import math
import os
import sys

ELIGIBLE_MAX = 25000
BREAKOUT_TARGET = 100000
DAYS_AHEAD = 30

# Fitted constants (see module docstring).
CAP_MULT = 6.0        # winsorize daily counts at this multiple of the median
CAP_MED_SLOPE = 4.0   # winsorizing used for the platform drift estimate
W_REC = 0.8           # weight of the recent-window slope vs the full-window one
SHRINK = 1.0          # shrink applied to the fitted slope
G_CAP = 0.10          # effective daily growth is clipped to [-0.05, +0.10]
G_LO = -0.05
DRIFT_W = 0.5         # weight of the platform-wide drift on future growth
SIG0 = 0.5            # base sigma of log projected gain
SIG1 = 0.5            # extra sigma for games with few days of history
NOISE_W = 2.0         # penalty per unit of log-residual noise (raised from
                      # 1.5: one-day spikes that decay leave a noisy series
                      # and were still ranking in the top 10)
ABSTAIN_MS = -0.015   # platform drift below this -> expect a no-breakout week
Q_GATE_FAV = 0.02      # favorites share below this -> weak staying power
Q_GATE_SESS = 6.0      # average session (minutes) below this -> weak staying power
Q_GATE_PEN = 0.8       # z penalty per failed staying-power gate

# Platform drift (median slope over all games) -> expected breakout count.
# Quiet weeks hold 2-4 breakouts, normal weeks 4-8, viral weeks 11-18.
KIND_BANDS = ((-0.015, 0.0), (0.0, 2.5), (0.015, 5.5), (float("inf"), 15.0))


def loglin(vals):
    """Log-linear fit of a positive series; returns (slope, fitted last value)."""
    n = len(vals)
    if n == 0:
        return 0.0, 0.0
    if n == 1:
        return 0.0, float(vals[0])
    xs = list(range(n))
    ys = [math.log(v) for v in vals]
    xm = sum(xs) / n
    ym = sum(ys) / n
    den = sum((x - xm) ** 2 for x in xs)
    if den == 0:
        return 0.0, math.exp(ym)
    slope = sum((x - xm) * (y - ym) for x, y in zip(xs, ys)) / den
    level = math.exp(ym + slope * (n - 1 - xm))
    return slope, level


def median(vals):
    s = sorted(vals)
    n = len(s)
    if n == 0:
        return 0.0
    mid = n // 2
    if n % 2:
        return s[mid]
    return 0.5 * (s[mid - 1] + s[mid])


def phi(z):
    """Standard normal CDF."""
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def game_features(game, cap_mult):
    """Trend features of one game from its daily visits."""
    nz = [float(v) for v in game.get("daily_visits") or [] if v > 0]
    n = len(nz)
    if n == 0:
        return None
    med = median(nz)
    cap = cap_mult * med if med > 0 else float("inf")
    w = [min(v, cap) for v in nz]
    slope_a, level_a = loglin(w)
    # Recent window is the whole history here (14 days max); kept separate
    # so the blend below stays meaningful if the window ever shortens.
    slope_r, level_r = slope_a, level_a
    # Noise: scatter of log daily counts around the fitted trend.
    if n > 2:
        resid = []
        log_level = math.log(level_a) if level_a > 0 else 0.0
        for i, v in enumerate(w):
            resid.append(math.log(v) - (log_level + slope_a * (i - (n - 1))))
        mean_r = sum(resid) / n
        noise = math.sqrt(sum((r - mean_r) ** 2 for r in resid) / n)
    else:
        noise = 0.0
    spike = (nz[-1] / med) if med > 0 else 99.0
    return {
        "n": n,
        "slope_r": slope_r,
        "level_r": level_r,
        "slope_a": slope_a,
        "level_a": level_a,
        "noise": noise,
        "spike": spike,
    }


def platform_drift(games):
    """Median winsorized log-linear slope over all games in the snapshot."""
    slopes = []
    for game in games:
        nz = [float(v) for v in game.get("daily_visits") or [] if v > 0]
        if len(nz) < 2:
            continue
        med = median(nz)
        cap = CAP_MED_SLOPE * med if med > 0 else float("inf")
        w = [min(v, cap) for v in nz]
        slope, _ = loglin(w)
        slopes.append(slope)
    return median(slopes) if slopes else 0.0


def score_game(game, feats, drift):
    """z-score: how likely this game is to reach 100k visits in 30 days."""
    visits = game["visits"]
    if feats["n"] <= 2:
        slope = 0.0  # too little history to trust a slope; level alone counts
        level = feats["level_r"]
    else:
        slope = W_REC * feats["slope_r"] + (1.0 - W_REC) * feats["slope_a"]
        level = feats["level_r"]
    if feats["spike"] > 99.0 and feats["n"] >= 5:
        slope = min(slope, 0.0)
        level = min(level, feats["level_a"])
    g_eff = SHRINK * slope + DRIFT_W * drift
    g_eff = max(G_LO, min(g_eff, G_CAP))
    # Compound the effective daily growth for 30 days from the current level.
    factor = 0.0
    lvl = 1.0
    for _ in range(DAYS_AHEAD):
        lvl *= 1.0 + g_eff
        factor += lvl
    gain = level * factor
    need = BREAKOUT_TARGET - visits
    if gain <= 0 or need <= 0:
        return -99.0
    sigma = SIG0 + SIG1 / math.sqrt(feats["n"])
    z = (math.log(gain) - math.log(need)) / sigma
    z -= NOISE_W * feats["noise"]
    # Staying power: the simulation's breakouts keep a larger share of
    # their visits as favorites and hold players for longer sessions
    # (breakout medians: ~7% favorites, ~17 min; other eligible games:
    # ~4.5%, ~13 min). Only 2 of the 68 practice breakouts fall below
    # either floor, so a game below a floor loses z; nothing is ever
    # boosted for high favorites/session, because extreme values there
    # (e.g. a 50-minute session) are noise and were promoting flat games
    # above real breakouts in quiet weeks.
    if visits > 0 and game.get("favorites", 0) / visits < Q_GATE_FAV:
        z -= Q_GATE_PEN
    sess = game.get("avg_session_min") or 0.0
    if 0 < sess < Q_GATE_SESS:
        z -= Q_GATE_PEN
    return z


def expected_breakouts(drift):
    """Expected number of breakouts in the week, from the platform drift."""
    if drift < ABSTAIN_MS:
        return 0.0
    for bound, value in KIND_BANDS:
        if drift < bound:
            return value
    return 15.0


def expected_score(probs, k, t_hat):
    """Expected nDCG-style score for listing the top-k games."""
    if k == 0:
        return 1.0 if t_hat < 0.5 else 0.0
    m = max(k, int(round(t_hat)))
    den = sum(1.0 / math.log2(i + 2) for i in range(m))
    if den == 0:
        return 0.0
    num = sum((1.0 / math.log2(i + 2)) * probs[i] for i in range(k))
    return num / den


def rank_snapshot(snapshot):
    games = snapshot.get("games") or []
    drift = platform_drift(games)
    scored = []
    for game in games:
        try:
            visits = int(game["visits"])
        except (KeyError, TypeError, ValueError):
            continue
        if visits >= ELIGIBLE_MAX:
            continue
        feats = game_features(game, CAP_MULT)
        if feats is None:
            continue
        z = score_game(game, feats, drift)
        scored.append((z, str(game["id"])))
    # Deterministic order: best z first, ties broken by id.
    scored.sort(key=lambda item: (-item[0], item[1]))
    probs = [phi(z) for z, _ in scored]
    t_hat = expected_breakouts(drift)
    best_k = 0
    best_es = expected_score(probs, 0, t_hat)
    for k in range(1, min(10, len(scored)) + 1):
        es = expected_score(probs, k, t_hat)
        if es > best_es:
            best_es, best_k = es, k
    return [gid for _, gid in scored[:best_k]]


def main(argv):
    if len(argv) >= 3:
        in_path, out_path = argv[1], argv[2]
        pairs = [(in_path, out_path)]
    else:
        in_files = sorted(glob.glob("/input/*.in"))
        pairs = []
        for in_path in in_files:
            stem = os.path.splitext(os.path.basename(in_path))[0]
            pairs.append((in_path, os.path.join("/output", stem + ".out")))
    for in_path, out_path in pairs:
        with open(in_path, "r", encoding="utf-8") as fh:
            snapshot = json.load(fh)
        ranked = rank_snapshot(snapshot)
        os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as fh:
            fh.write(json.dumps({"ranked": ranked}) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
