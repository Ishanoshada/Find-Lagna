#!/usr/bin/env python3
"""
check_methods.py - SCRIPT 2 of 2.  Reads data.json (from make_data.py) and tests EVERY method of the
Lagna page (same arithmetic as index.html) against the real lagna: accuracy, fails, how the fails look.

Usage:
    python check_methods.py                      -> uses data.json
    python check_methods.py big.json --sort acc  -> sort by accuracy (steps | acc | miss)
    python check_methods.py --fails S2 --limit 20   -> list the samples where S2 failed
    python check_methods.py --ignore-old-time    -> do NOT apply the old Sri Lanka time rule

Columns:  measured exact % (with 95% CI) vs the number claimed on the page, miss>15 = true lagna is more
than 15 min outside the predicted sign, flagged = the method's own "verify" rule fired,
caught = share of fails that were flagged, silent = fails that were NOT flagged (the dangerous ones).
"""
import argparse, json, math
from collections import Counter
from datetime import date, timedelta

SG = ["Mesha", "Vrushabha", "Mithuna", "Kataka", "Simha", "Kanya", "Thula", "Vruschika", "Dhanu", "Makara", "Kumbha", "Meena"]
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
ST = [(4, 14), (5, 15), (6, 15), (7, 17), (8, 17), (9, 17), (10, 18), (11, 17), (12, 16), (1, 14), (2, 13), (3, 14)]
TB = {15: [645, 780, 885, 1005, 1125, 1245, 1365, 45, 165, 285, 405, 525],
      10: [650, 770, 880, 1010, 1120, 1250, 1370, 50, 170, 290, 410, 530],
      5: [650, 775, 885, 1005, 1125, 1245, 1365, 50, 170, 285, 410, 530],
      1: [650, 774, 886, 1008, 1124, 1246, 1366, 46, 168, 286, 408, 528]}
S0 = [5, 6, 7, 8, 9, 10, 11, 0, 1, 2, 3, 4]
jr = lambda x: math.floor(x + 0.5)                       # JavaScript Math.round


def sl_off(d):                                           # the page's old-time rule (by date)
    if date(1996, 5, 25) <= d <= date(1996, 10, 25): return 6.5
    if date(1996, 10, 26) <= d <= date(2006, 4, 14): return 6.0
    return 5.5


def sun_info(d):                                         # Sun sign (index) and days since it entered
    best = None
    for i, (sm, sd) in enumerate(ST):
        for yy in (d.year, d.year - 1):
            s = date(yy, sm, sd)
            if s <= d:
                g = (d - s).days
                if best is None or g < best[1]:
                    best = (i, g)
    return best


# ---------------------------------------------------------------- the methods: f(t, day) -> (sign, remainder_min, verify_flag)
# t = clock minutes after the old-time rule, day = date (already moved back a day if t went below 0)
def m_page(t, day):
    tt = t + 1440 if t < 375 else t
    i, g = sun_info(day)
    x = tt - 375 + 4 * g
    k = x // 120
    rem = x - k * 120
    return (i + k % 12) % 12, rem, rem < 25 or rem > 95


def m_B(t, day):
    N = 15 * (t // 60) + jr((t % 60) / 4)
    T = N + day.day + 12
    k, r = T // 30, T % 30
    code = (day.month + 4) % 12 + 1
    return (code + k - 1) % 12, r * 4, r < 5 or r > 25


def m_C(t, day):
    x = t + 4 * day.day + 48
    return (S0[day.month - 1] + x // 120) % 12, x % 120, None


def m_D(st):
    def f(t, day):
        x = t + 4 * day.day + TB[st][day.month - 1]
        return (x // 120) % 12, x % 120, None
    return f


def m_A(t, day):
    doy = day.timetuple().tm_yday
    x = t + jr(3.94 * doy) + 652
    return (x // 120) % 12, x % 120, None


def m_S2(t, day):
    X = t + 4 * day.day + 528
    return (X // 120 + day.month) % 12, X % 120, None


def m_S3(t, day):
    X = t + 4 * (day.day + 12)
    return (X // 120 + day.month + 4) % 12, X % 120, None


def m_E3(t, day):
    v = day.month + day.day / 30 + (t / 60) / 2 + 4.4
    k = math.floor(v)
    return k % 12, (v - k) * 120, None


def m_E3t(t, day):
    th = jr(t / 6) / 10
    v = day.month + day.day / 30 + th / 2 + 4.4
    k = math.floor(v)
    return k % 12, (v - k) * 120, None


def m_S2b(t, day):
    X = t + 4 * day.day
    k = (X // 60 + 1) // 2
    return (k + day.month + 4) % 12, (X + 60) % 120, None


def m_H2(t, day):
    X = jr(t / 60) * 60 + 4 * day.day
    k = (X // 60 + 1) // 2
    return (k + day.month + 4) % 12, (X + 60) % 120, None


def m_F2(t, day):
    tr = jr(t / 10) * 10
    flag = (60 if day.day >= 9 else 0) + (60 if day.day >= 24 else 0)
    X = tr + flag + 50
    return (X // 120 + day.month + 4) % 12, X % 120, None


# id, name, steps, claimed exact % (from the page), function, verify band (min) when the method has no own flag
METHODS = [
    ("Page", "Sun-sign (baseline)", 6, 90.8, m_page, 25),
    ("B", "Month-code units", 5, 92.6, m_B, 20),
    ("C", "Month start-sign table", 4, 92.6, m_C, 20),
    ("D15", "Month-offset table 15m", 4, 92.1, m_D(15), 20),
    ("D10", "Month-offset table 10m", 4, 92.3, m_D(10), 20),
    ("D5", "Month-offset table 5m", 4, 92.6, m_D(5), 20),
    ("D1", "Month-offset table 1m", 4, 92.8, m_D(1), 20),
    ("A", "Day-of-year linear", 5, 92.8, m_A, 20),
    ("S2", "One-constant (8.48)", 2, 92.6, m_S2, 20),
    ("S3", "Date-shift", 3, 92.6, m_S3, 20),
    ("E3", "Two-dial decimal", 3, 92.6, m_E3, 20),
    ("E3t", "Two-dial tenth-hour", 3, 92.5, m_E3t, 20),
    ("S2b", "Whole-hour round-up", 2, 88.3, m_S2b, 30),
    ("H2", "Hour-only", 2, 83.0, m_H2, 45),
    ("F2", "Date-threshold", 2, 86.3, m_F2, 35),
]


def wilson(k, n, z=1.96):
    if n == 0: return 0.0, 0.0
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return 100 * (c - h), 100 * (c + h)


def miss_min(pred, lam):                                  # minutes the true ascendant lies outside the predicted sign
    c = (lam - (30 * pred + 15) + 180) % 360 - 180
    return max(abs(c) - 15, 0) * 4


def prepare(s, use_old):                                  # same pre-processing as the page (Step 0)
    y, mo, d = map(int, s["date"].split("-"))
    hh, mi = map(int, s["clock"].split(":"))
    t, day = hh * 60 + mi, date(y, mo, d)
    if use_old:
        t -= round((sl_off(day) - 5.5) * 60)
    if t < 0:
        t += 1440
        day -= timedelta(days=1)
    return t, day


def main():
    ap = argparse.ArgumentParser(description="Test every Lagna method against data.json")
    ap.add_argument("data", nargs="?", default="data.json")
    ap.add_argument("--sort", choices=["steps", "acc", "miss"], default="steps")
    ap.add_argument("--fails", metavar="ID", help="list the failing samples of one method (e.g. S2)")
    ap.add_argument("--limit", type=int, default=15)
    ap.add_argument("--ignore-old-time", action="store_true", help="do not apply the old Sri Lanka time rule")
    a = ap.parse_args()

    D = json.load(open(a.data, encoding="utf-8"))
    S, N = D["samples"], len(D["samples"])
    use_old = not a.ignore_old_time
    pre = [prepare(s, use_old) for s in S]
    truth = [s["lagna"] for s in S]
    print(f"{a.data}: {N} samples, {D['meta']['years'][0]}-{D['meta']['years'][1]}, seed {D['meta']['seed']}, "
          f"old-time rule {'ON' if use_old else 'OFF'}   (95% CI at 92% accuracy is about +-{1.96 * math.sqrt(.92 * .08 / N) * 100:.1f})\n")

    R = {}
    for mid, name, steps, claim, fn, band in METHODS:
        pred, rem, warn = [], [], []
        for (t, day) in pre:
            p, r, w = fn(t, day)
            pred.append(p); rem.append(r)
            warn.append(w if w is not None else (r < band or r > 120 - band))
        ok = [p == tr for p, tr in zip(pred, truth)]
        fails = [i for i in range(N) if not ok[i]]
        flagged_fails = sum(1 for i in fails if warn[i])
        R[mid] = dict(name=name, steps=steps, claim=claim, pred=pred, warn=warn, ok=ok, fails=fails,
                      acc=100 * sum(ok) / N, ci=wilson(sum(ok), N),
                      miss15=100 * sum(1 for i in range(N) if miss_min(pred[i], S[i]["asc_deg"]) > 15) / N,
                      flagged=100 * sum(warn) / N,
                      caught=100 * flagged_fails / len(fails) if fails else 100.0,
                      silent=100 * (len(fails) - flagged_fails) / N)

    keyf = {"steps": lambda r: (r["steps"], -r["acc"]), "acc": lambda r: -r["acc"], "miss": lambda r: r["miss15"]}[a.sort]
    order = sorted(R, key=lambda k: keyf(R[k]))

    print(f"{'id':5s}{'method':26s}{'steps':>5s}{'claimed':>9s}{'measured':>9s}{'95% CI':>14s}{'delta':>7s}{'miss>15':>9s}{'flagged':>9s}{'caught':>8s}{'silent':>8s}")
    print("-" * 109)
    for k in order:
        r = R[k]
        print(f"{k:5s}{r['name']:26s}{r['steps']:>5d}{r['claim']:>8.1f}%{r['acc']:>8.1f}%{r['ci'][0]:>8.1f}-{r['ci'][1]:<5.1f}{r['acc'] - r['claim']:>+7.1f}"
              f"{r['miss15']:>8.1f}%{r['flagged']:>8.0f}%{r['caught']:>7.0f}%{r['silent']:>7.1f}%")

    print(f"\nHOW THE FAILS LOOK  (hit = right sign, lost = wrong sign; off+1 = one sign too late, off-1 = one sign too early; N = {N})")
    print(f"{'id':5s}{'hit':>7s}{'hit %':>8s}{'lost':>7s}{'lost %':>8s}{'off+1':>7s}{'off-1':>7s}{'other':>7s}   worst months (fail rate)")
    print("-" * 95)
    tot_hit = tot_lost = 0
    for k in order:
        r = R[k]
        lost = len(r["fails"]); hit = N - lost
        tot_hit += hit; tot_lost += lost
        dif = Counter(((r['pred'][i] - truth[i]) % 12) for i in r["fails"])
        mc, mf = Counter(), Counter()
        for i, s in enumerate(S):
            mo = int(s["date"][5:7]); mc[mo] += 1
            if not r["ok"][i]: mf[mo] += 1
        worst = sorted(((mf[m] / mc[m], m) for m in mc if mc[m] >= 20), reverse=True)[:3]
        print(f"{k:5s}{hit:>7d}{100 * hit / N:>7.1f}%{lost:>7d}{100 * lost / N:>7.1f}%{dif[1]:>7d}{dif[11]:>7d}{lost - dif[1] - dif[11]:>7d}   "
              + ", ".join(f"{MON[m - 1]} {100 * f:.0f}%" for f, m in worst))
    allN = N * len(R)
    print("-" * 95)
    print(f"{'ALL':5s}{tot_hit:>7d}{100 * tot_hit / allN:>7.1f}%{tot_lost:>7d}{100 * tot_lost / allN:>7.1f}%   "
          f"(all {len(R)} methods together: {allN} answers)")

    allok = sum(1 for i in range(N) if len({R[k]['pred'][i] for k in R}) == 1)
    good = sum(1 for i in range(N) if len({R[k]['pred'][i] for k in R}) == 1 and R['Page']['ok'][i])
    print(f"\nAll {len(R)} methods agree on {100 * allok / N:.1f}% of samples; when they all agree the answer is right {100 * good / max(allok, 1):.1f}% of the time.")
    best = max(R, key=lambda k: R[k]['acc'])
    cand = [k for k in R if R[k]['acc'] >= 90]
    print(f"Most accurate here: {best} ({R[best]['acc']:.1f}%).  Fewest steps with 90%+: "
          + (min(cand, key=lambda k: (R[k]['steps'], -R[k]['acc'])) if cand else "none"))

    if a.fails:
        if a.fails not in R:
            print(f"\nunknown method {a.fails}; choose from: {', '.join(R)}"); return
        r = R[a.fails]
        print(f"\nFAILS of {a.fails} ({r['name']}): first {min(a.limit, len(r['fails']))} of {len(r['fails'])}")
        print(f"{'id':>5s}  {'date':10s} {'clock':5s}  {'true lagna (deg in)':24s} {'answered':10s} flagged")
        for i in r["fails"][:a.limit]:
            s = S[i]
            print(f"{s['id']:>5d}  {s['date']} {s['clock']}  {SG[s['lagna']] + ' (' + format(s['deg_in_sign'], '.1f') + ')':24s} {SG[r['pred'][i]]:10s} {'yes' if r['warn'][i] else 'NO'}")


if __name__ == "__main__":
    main()