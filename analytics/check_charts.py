#!/usr/bin/env python3
"""check_quick.py - test the quick reverse methods (M1..M10) against data_charts.json.

WHAT CHANGED FROM THE PREVIOUS VERSION
--------------------------------------
1.  Cache: 4 samples per day (0, 6, 12, 18 h) instead of 1 (noon only).
    One noon sample can't see every lagna that rises on the true date, so it
    silently excluded the truth for ~2/3 of samples.

2.  Search: collect the WHOLE candidate set (numpy full scan), not the first
    backward hit.  The previous version returned the newest match — i.e. the
    right decade, wrong month, which is why `month` scored 22-44 %.

3.  Nakshatra is a filter (not just a helper): for (date, hour) to be a
    candidate it must satisfy BOTH
       - moon-nakshatra at that moment == chart's nakshatra
       - method-planets' houses at that moment == chart's houses
    This is what gives |C| ≈ 1 for M6, ≈ 11 for M5 — matching the README.

4.  Scoring now reports the four README-comparable quantities:
       avg|C|  = mean candidate-set size            (README: 1.0-11.0)
       in_set  = truth-date ∈ candidate set          (README: 97.3-99.6 %)
       pair    = (truth-date, truth-lagna) ∈ set
       unique  = hit rate when |C| == 1

Run:
    python check_quick.py                      # full report
    python check_quick.py --sort in_set|unique|pair
    python check_quick.py --fails M5 --limit 20
    python check_quick.py --show 1
"""
import argparse, json, math, time
from datetime import date, timedelta
import numpy as np
from generate_charts import positions, true_asc, SG

PL    = ["sun","moon","mars","mercury","jupiter","venus","saturn","rahu","ketu"]
DIAL  = {p: 2 for p in PL}
CHANDRA = 3
SHORT = {"mercury":"merc","jupiter":"jup","venus":"ven","saturn":"sat"}

# ---- CHANGED: 4 samples per day instead of 1 (more = more lagnas caught) ----
TIME_HOURS = (0, 6, 12, 18)

CACHE = {}                       # holds numpy arrays once built


def pos_of(P, name):
    if name == "ketu": return (P["rahu"] + 180) % 360
    return P[SHORT.get(name, name)]


def wilson(k, n, z=1.96):
    if n == 0: return 0.0, 0.0
    p = k / n; d = 1 + z*z/n
    c = (p + z*z/(2*n)) / d
    h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / d
    return 100*(c-h), 100*(c+h)


def to_chart(s):
    return {
        "houses":     dict(zip(PL, s["houses"])),
        "nak_idx":    s["nakshatra"] - 1,
        "true_date":  date(*map(int, s["date"].split("-"))),
        "true_lagna": s["lagna_sign"],
        "deg_in":     s["deg_in_sign"],
    }


# ---- CHANGED: multi-sample cache, numpy arrays, nakshatra stored ----
def build_cache(min_year, ref_year):
    global CACHE
    if CACHE.get("range") == (min_year, ref_year):
        return
    print(f"  building cache {min_year}-{ref_year} "
          f"({len(TIME_HOURS)} samples/day) ...", end="", flush=True)
    t0 = time.perf_counter()
    dates, hours, lags, houses_list, naks = [], [], [], [], []
    d = date(min_year, 1, 1)
    end = date(ref_year, 12, 31)
    while d <= end:
        O = d.toordinal()
        for h in TIME_HOURS:
            P = positions(O, h * 60)
            asc = float(true_asc(O, h * 60))
            lag = int(asc // 30)
            houses = [int(((pos_of(P, p) // 30) - lag) % 12) + 1 for p in PL]
            nak = int(float(P["moon"]) // (360 / 27))
            dates.append(d); hours.append(h); lags.append(lag)
            houses_list.append(houses); naks.append(nak)
        d += timedelta(days=1)

    CACHE["dates"]    = dates
    CACHE["ordinals"] = np.array([dd.toordinal() for dd in dates])
    CACHE["years"]    = np.array([dd.year for dd in dates])
    CACHE["lags"]     = np.array(lags)
    CACHE["houses"]   = np.array(houses_list, dtype=np.int8)
    CACHE["naks"]     = np.array(naks)
    CACHE["range"]    = (min_year, ref_year)
    print(f" {len(dates)} entries in {time.perf_counter()-t0:.1f}s", flush=True)


# ---- CHANGED: candidate SET, not a single backward hit ----
def find_candidates(chart, planets, min_year):
    target = np.array([chart["houses"][p] for p in planets])
    pi     = np.array([PL.index(p) for p in planets])
    sub    = CACHE["houses"][:, pi]
    mask = (np.all(sub == target, axis=1) &
            (CACHE["years"] >= min_year) &
            (CACHE["naks"] == chart["nak_idx"]))
    hit = np.where(mask)[0]
    return {(int(CACHE["ordinals"][i]), int(CACHE["lags"][i])) for i in hit}


METHODS = [
    ("M4",  "Guru + Senasuru",               "4+3", 7, 99.6, ["jupiter","saturn"]),
    ("M6",  "Guru + Senasuru + Rahu + Kuja", "8+3", 9, 99.2, ["jupiter","saturn","rahu","mars"]),
    ("M7",  "Senasuru + Rahu + Kuja",        "6+3", 8, 99.2, ["saturn","rahu","mars"]),
    ("M8",  "Rahu + Kuja (dial 2)",          "4+3", 7, 99.2, ["rahu","mars"]),
    ("M1",  "Guru + Senasuru + Rahu",        "6+3", 8, 99.0, ["jupiter","saturn","rahu"]),
    ("M2",  "Senasuru + Rahu",               "4+3", 7, 98.8, ["saturn","rahu"]),
    ("M3",  "Guru + Rahu",                   "4+3", 7, 98.8, ["jupiter","rahu"]),
    ("M5",  "Rahu only (fastest)",           "2+3", 6, 98.8, ["rahu"]),
    ("M9",  "Fast-3 (rounded)",              "6r+3",6, 97.3, ["jupiter","saturn","rahu"]),
    ("M10", "Fast-4 (rounded)",              "8r+3",6, 97.3, ["jupiter","saturn","rahu","mars"]),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data", nargs="?", default="data_charts.json")
    ap.add_argument("--sort", choices=["in_set","unique","pair"], default="in_set")
    ap.add_argument("--fails", metavar="ID")
    ap.add_argument("--limit", type=int, default=15)
    ap.add_argument("--show", type=int, metavar="ID")
    ap.add_argument("--min-year", type=int, default=None)
    ap.add_argument("--ref-year", type=int, default=None)
    a = ap.parse_args()

    D = json.load(open(a.data, encoding="utf-8"))
    S = D["samples"]; N = len(S)
    meta = D.get("meta", {})
    a.min_year = a.min_year or meta.get("years", [1975, 2024])[0]
    a.ref_year = a.ref_year or meta.get("years", [1975, 2024])[1] + 1

    print(f"{a.data}: {N} samples, "
          f"{meta.get('years',['?','?'])[0]}-{meta.get('years',['?','?'])[1]}, "
          f"seed {meta.get('seed','?')}\n"
          f"  range {a.min_year}-{a.ref_year}   sort={a.sort}\n")

    build_cache(a.min_year, a.ref_year)

    charts = [to_chart(s) for s in S]

    R = {}
    for mid, name, mem, steps, claim, planets in METHODS:
        print(f"  running {mid} ({name}) ...", end="", flush=True)
        t0 = time.perf_counter()
        sizes = []
        in_set = pair_hit = unique_cnt = unique_hit = 0
        for chart in charts:
            cands = find_candidates(chart, planets, a.min_year)
            sizes.append(len(cands))
            if any(c[0] == chart["true_date"].toordinal() for c in cands):
                in_set += 1
            if (chart["true_date"].toordinal(), chart["true_lagna"]) in cands:
                pair_hit += 1
            if len(cands) == 1:
                unique_cnt += 1
                if cands == {(chart["true_date"].toordinal(), chart["true_lagna"])}:
                    unique_hit += 1
        dt = time.perf_counter() - t0
        R[mid] = dict(name=name, mem=mem, steps=steps, claim=claim,
                      avg_size     = sum(sizes)/N,
                      in_set_pct   = 100*in_set/N,
                      pair_pct     = 100*pair_hit/N,
                      unique_frac  = 100*unique_cnt/N,
                      unique_hit_pct = (100*unique_hit/unique_cnt
                                        if unique_cnt else 0.0))
        print(f" |C| {R[mid]['avg_size']:5.1f}  in_set {R[mid]['in_set_pct']:5.1f}%  "
              f"pair {R[mid]['pair_pct']:5.1f}%  unique {R[mid]['unique_hit_pct']:5.1f}%  "
              f"{dt:.1f}s", flush=True)

    order = {"in_set": lambda r: -r["in_set_pct"],
             "unique": lambda r: -r["unique_hit_pct"],
             "pair":   lambda r: -r["pair_pct"]}[a.sort]
    order = sorted(R, key=lambda k: order(R[k]))

    print(f"\n{'id':4s}{'method':36s}{'dial':6s}{'steps':>5s}{'claim':>8s}"
          f"{'avg|C|':>7s}{'in_set':>8s}{'95% CI':>14s}{'pair':>7s}{'unique':>8s}")
    print("-" * 110)
    for k in order:
        r = R[k]
        lo, hi = wilson(round(r["in_set_pct"]*N/100), N)
        print(f"{k:4s}{r['name']:36s}{r['mem']:6s}{r['steps']:>5d}{r['claim']:>7.1f}%"
              f"{r['avg_size']:>7.1f}{r['in_set_pct']:>7.1f}%{lo:>7.1f}-{hi:<5.1f}"
              f"{r['pair_pct']:>6.1f}%{r['unique_hit_pct']:>7.1f}%")

    print("\nLegend:  avg|C| = mean candidate-set size (README: 1.0-11.0)")
    print("         in_set = truth-date in candidate set (README: 97.3-99.6 %)")
    print("         pair   = (truth-date, truth-lagna) both in candidate set")
    print("         unique = hit rate when |C|=1")

    if a.fails:
        if a.fails not in R:
            print(f"\nunknown method {a.fails}"); return
        mid, name, mem, steps, claim, planets = next(
            x for x in METHODS if x[0] == a.fails)
        print(f"\nFAILS of {a.fails}: first {a.limit}")
        shown = 0
        for s, chart in zip(S, charts):
            cands = find_candidates(chart, planets, a.min_year)
            if not any(c[0] == chart["true_date"].toordinal() for c in cands):
                dts = sorted({date.fromordinal(c[0]).isoformat() for c in cands})
                print(f"  id {s['id']:>4} {s['date']} {s['clock']}  "
                      f"true {SG[chart['true_lagna']]:10s}  |C|={len(cands)}  "
                      f"first candidates: {dts[:5]}")
                shown += 1
                if shown >= a.limit:
                    break


if __name__ == "__main__":
    main()