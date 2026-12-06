#!/usr/bin/env python3
"""Undervisited Radar: rank Roblox games likeliest to pass 100k visits in 30 days.
Log-linear trend on winsorized daily visits, projected 30 days and z-scored
against the visits still needed; list length chosen to maximise the expected
score. Python 3.13, stdlib only, deterministic."""
import glob, json, math, os, sys
EMAX = 25000
TGT = 100000
AHEAD = 30
CAP = 6.0
CAPM = 4.0
WREC = 0.8
SHR = 1.0
GCAP = 0.10
GLO = -0.05
DRW = 0.5
S0 = 0.5
S1 = 0.5
NW = 2.0
ABST = -0.015
QFV = 0.02
QSS = 6.0
QPEN = 0.8
BANDS = ((-0.015, 0.0), (0.0, 2.5), (0.015, 5.5), (float("inf"), 15.0))

def loglin(v):
    n = len(v)
    if n == 0:
        return 0.0, 0.0
    if n == 1:
        return 0.0, float(v[0])
    xs = list(range(n))
    ys = [math.log(x) for x in v]
    xm = sum(xs) / n
    ym = sum(ys) / n
    d = sum((x - xm) ** 2 for x in xs)
    if d == 0:
        return 0.0, math.exp(ym)
    s = sum((x - xm) * (y - ym) for x, y in zip(xs, ys)) / d
    return s, math.exp(ym + s * (n - 1 - xm))

def med(v):
    s = sorted(v)
    n = len(s)
    if n == 0:
        return 0.0
    m = n // 2
    return s[m] if n % 2 else 0.5 * (s[m - 1] + s[m])

def phi(z):
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))

def feats(g, cm):
    nz = [float(v) for v in g.get("daily_visits") or [] if v > 0]
    n = len(nz)
    if n == 0:
        return None
    m = med(nz)
    cap = cm * m if m > 0 else float("inf")
    w = [min(v, cap) for v in nz]
    sa, la = loglin(w)
    if n > 2:
        ll = math.log(la) if la > 0 else 0.0
        r = [math.log(v) - (ll + sa * (i - (n - 1))) for i, v in enumerate(w)]
        mr = sum(r) / n
        ns = math.sqrt(sum((x - mr) ** 2 for x in r) / n)
    else:
        ns = 0.0
    return {"n": n, "sr": sa, "lr": la, "sa": sa, "la": la, "ns": ns,
            "sp": (nz[-1] / m) if m > 0 else 99.0}

def drift(gs):
    ss = []
    for g in gs:
        nz = [float(v) for v in g.get("daily_visits") or [] if v > 0]
        if len(nz) < 2:
            continue
        m = med(nz)
        cap = CAPM * m if m > 0 else float("inf")
        s, _ = loglin([min(v, cap) for v in nz])
        ss.append(s)
    return med(ss) if ss else 0.0

def zscore(g, f, d):
    vs = g["visits"]
    if f["n"] <= 2:
        sl = 0.0
        lv = f["lr"]
    else:
        sl = WREC * f["sr"] + (1.0 - WREC) * f["sa"]
        lv = f["lr"]
    if f["sp"] > 99.0 and f["n"] >= 5:
        sl = min(sl, 0.0)
        lv = min(lv, f["la"])
    ge = SHR * sl + DRW * d
    ge = max(GLO, min(ge, GCAP))
    fac = 0.0
    lv2 = 1.0
    for _ in range(AHEAD):
        lv2 *= 1.0 + ge
        fac += lv2
    gain = lv * fac
    need = TGT - vs
    if gain <= 0 or need <= 0:
        return -99.0
    sg = S0 + S1 / math.sqrt(f["n"])
    z = (math.log(gain) - math.log(need)) / sg
    z -= NW * f["ns"]
    if vs > 0 and g.get("favorites", 0) / vs < QFV:
        z -= QPEN
    ss = g.get("avg_session_min") or 0.0
    if 0 < ss < QSS:
        z -= QPEN
    return z

def expbr(d):
    if d < ABST:
        return 0.0
    for b, v in BANDS:
        if d < b:
            return v
    return 15.0

def expscore(pr, k, t):
    if k == 0:
        return 1.0 if t < 0.5 else 0.0
    m = max(k, int(round(t)))
    den = sum(1.0 / math.log2(i + 2) for i in range(m))
    if den == 0:
        return 0.0
    return sum((1.0 / math.log2(i + 2)) * pr[i] for i in range(k)) / den

def rank(snap):
    gs = snap.get("games") or []
    d = drift(gs)
    sc = []
    for g in gs:
        try:
            vs = int(g["visits"])
        except (KeyError, TypeError, ValueError):
            continue
        if vs >= EMAX:
            continue
        f = feats(g, CAP)
        if f is None:
            continue
        sc.append((zscore(g, f, d), str(g["id"])))
    sc.sort(key=lambda t: (-t[0], t[1]))
    pr = [phi(z) for z, _ in sc]
    th = expbr(d)
    bk = 0
    be = expscore(pr, 0, th)
    for k in range(1, min(10, len(sc)) + 1):
        e = expscore(pr, k, th)
        if e > be:
            be, bk = e, k
    return [gid for _, gid in sc[:bk]]

def main(a):
    if len(a) >= 3:
        pairs = [(a[1], a[2])]
    else:
        pairs = []
        for p in sorted(glob.glob("/input/*.in")):
            st = os.path.splitext(os.path.basename(p))[0]
            pairs.append((p, os.path.join("/output", st + ".out")))
    for ip, op in pairs:
        with open(ip, "r", encoding="utf-8") as fh:
            snap = json.load(fh)
        rk = rank(snap)
        os.makedirs(os.path.dirname(op) or ".", exist_ok=True)
        with open(op, "w", encoding="utf-8") as fh:
            fh.write(json.dumps({"ranked": rk}) + "\n")
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv))
