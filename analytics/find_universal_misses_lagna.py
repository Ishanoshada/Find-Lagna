#!/usr/bin/env python3
"""
find_universal_misses.py

Runs all 15 forward lagna methods from the "Find-Lagna" index.html (Page, B, C,
D15, D10, D5, D1, A, S2, S3, E3, E3t, S2b, H2, F2) against the real Colombo
sidereal ascendant -- the exact RAMC/GMST/Lahiri formula the page's own qAsc()
uses -- across a configurable year range, and finds birth date-times where
EVERY single method gives the wrong lagna sign at once.

Every formula below is transcribed directly from the page's run() function,
method by method -- nothing is re-derived or approximated differently.

Usage:
    python3 find_universal_misses.py                      # defaults: 1926-2026, 5 examples
    python3 find_universal_misses.py --y1 2000 --y2 2020 --n 10
    python3 find_universal_misses.py --step 5              # finer time resolution (slower)
    python3 find_universal_misses.py --all-signs            # print ALL distinct (true,wrong) sign pairs found
"""
import argparse
import numpy as np
from datetime import date

SG = ["Mesha","Vrushabha","Mithuna","Kataka","Simha","Kanya","Thula",
      "Vruschika","Dhanu","Makara","Kumbha","Meena"]
ST = [(4,14),(5,15),(6,15),(7,17),(8,17),(9,17),(10,18),(11,17),(12,16),(1,14),(2,13),(3,14)]
S0 = [5,6,7,8,9,10,11,0,1,2,3,4]
TB = {15:[645,780,885,1005,1125,1245,1365,45,165,285,405,525],
      10:[650,770,880,1010,1120,1250,1370,50,170,290,410,530],
      5: [650,775,885,1005,1125,1245,1365,50,170,285,410,530],
      1: [650,774,886,1008,1124,1246,1366,46,168,286,408,528]}

LAT, LON = 6.9271, 79.8612   # Colombo


# ---------------------------------------------------------------- utilities
def mod(a, n):
    return np.mod(a, n)


def jd_ut0(y, m, d):
    """Julian Day at 0h UT for arrays/scalars y,m,d (Meeus' formula)."""
    y = np.asarray(y, dtype=np.float64).copy()
    mth = np.asarray(m, dtype=np.float64).copy()
    early = mth <= 2
    y = np.where(early, y - 1, y)
    mth = np.where(early, mth + 12, mth)
    A = np.floor(y / 100)
    B = 2 - A + np.floor(A / 4)
    return np.floor(365.25 * (y + 4716)) + np.floor(30.6001 * (mth + 1)) + d + B - 1524.5


def ayan(T):
    return 23.8571 + 1.397 * T


def true_lagna_sign(Y, M, D, t_unwrapped):
    """
    Real sidereal (Lahiri) ascendant sign for Colombo, from t_unwrapped = minutes
    of UTC+5:30-equivalent local mean time (i.e. the SAME normalised clock all
    15 quick methods use internally -- after the old-time subtraction, before
    the Page-only '+1440 if <375' wrap). Identical formula to the page's qAsc().
    """
    jd = jd_ut0(Y, M, D) + (t_unwrapped - 330) / 1440.0
    T = (jd - 2451545.0) / 36525.0
    gm = np.mod(280.46061837 + 360.98564736629 * (jd - 2451545.0) + 0.000387933 * T * T, 360)
    th = np.radians(np.mod(gm + LON, 360))
    ep = np.radians(23.439291 - 0.0130042 * T)
    lat = np.radians(LAT)
    a = np.degrees(np.arctan2(np.cos(th), -(np.sin(th) * np.cos(ep) + np.tan(lat) * np.sin(ep))))
    sidereal = np.mod(np.mod(a, 360) - ayan(T), 360)
    return sidereal, np.floor(sidereal / 30).astype(int)


def sun_sign_and_g_batch(ordinals):
    """Mirror of the page's sunInfo(): for every day, scan the 12 Sun-entry
    dates x {this year, last year} and keep the smallest non-negative gap."""
    n = len(ordinals)
    best_g = np.full(n, 1e9)
    best_i = np.zeros(n, dtype=int)
    years = np.array([date.fromordinal(int(o)).year for o in ordinals])
    for i, (sm, sd) in enumerate(ST):
        for yoff in (0, -1):
            yy = years + yoff
            e = np.array([date(int(Y), sm, sd).toordinal() for Y in yy])
            g = ordinals - e
            better = (g >= 0) & (g < best_g)
            best_g = np.where(better, g, best_g)
            best_i = np.where(better, i, best_i)
    return best_i, best_g


# ---------------------------------------------------------------- the 15 methods
def all_methods(Y, M, DT, doy, sun_i, sun_g, t):
    """
    Y, M, DT, doy, sun_i, sun_g, t are all same-shaped numpy arrays (already
    resolved for the old-time day-shift -- see build_grid()). Returns a dict
    {method_id: predicted_sign_array}, transcribed one-to-one from run().
    """
    preds = {}

    # Page (baseline): uses its own local wrap tt = t (+1440 if t<375), plus the Sun-entry table/g
    tt = np.where(t < 375, t + 1440, t)
    sh = sun_g * 4
    x = tt - 375 + sh
    k = np.floor(x / 120)
    preds['Page'] = mod(sun_i + mod(k, 12), 12).astype(int)

    # B: month-code units method
    h = np.floor(t / 60)
    mm = mod(t, 60)
    N = 15 * h + np.round(mm / 4)
    Tt = N + DT + 12
    k = np.floor(Tt / 30)
    code = mod(M + 4, 12) + 1
    preds['B'] = mod(code + k - 1, 12).astype(int)

    # C: month start-sign table
    s = np.array(S0)[(M.astype(int) - 1)]
    x = t + 4 * DT + 48
    k = np.floor(x / 120)
    preds['C'] = mod(s + k, 12).astype(int)

    # D15, D10, D5, D1: month-offset tables
    for st in (15, 10, 5, 1):
        o_ = np.array(TB[st])[(M.astype(int) - 1)]
        x = t + 4 * DT + o_
        k = np.floor(x / 120)
        preds[f'D{st}'] = mod(k, 12).astype(int)

    # A: day-of-year linear
    a_ = np.round(3.94 * doy)
    x = t + a_ + 652
    k = np.floor(x / 120)
    preds['A'] = mod(k, 12).astype(int)

    # S2: one-constant method
    X = t + 4 * DT + 528
    k = np.floor(X / 120)
    preds['S2'] = mod(k + M, 12).astype(int)

    # S3: date-shift method
    X = t + 4 * (DT + 12)
    k = np.floor(X / 120)
    preds['S3'] = mod(k + M + 4, 12).astype(int)

    # E3: two-dial decimal method
    P = M + DT / 30
    hr = t / 60
    v = P + hr / 2 + 4.4
    k = np.floor(v)
    preds['E3'] = mod(k, 12).astype(int)

    # E3t: two-dial tenth-hour method
    th_ = np.round(t / 6) / 10
    v = M + DT / 30 + th_ / 2 + 4.4
    k = np.floor(v)
    preds['E3t'] = mod(k, 12).astype(int)

    # S2b: whole-hour round-up method
    X = t + 4 * DT
    hx = np.floor(X / 60)
    k = np.floor((hx + 1) / 2)
    preds['S2b'] = mod(k + M + 4, 12).astype(int)

    # H2: hour-only method
    rh = np.round(t / 60) * 60
    X = rh + 4 * DT
    hx = np.floor(X / 60)
    k = np.floor((hx + 1) / 2)
    preds['H2'] = mod(k + M + 4, 12).astype(int)

    # F2: date-threshold method (the one added via the patch script)
    tr = np.round(t / 10) * 10
    flag = np.where(DT >= 9, 60, 0) + np.where(DT >= 24, 60, 0)
    X = tr + flag + 50
    k = np.floor(X / 120)
    preds['F2'] = mod(k + M + 4, 12).astype(int)

    return preds


METHOD_IDS = ['Page', 'B', 'C', 'D15', 'D10', 'D5', 'D1', 'A',
              'S2', 'S3', 'E3', 'E3t', 'S2b', 'H2', 'F2']


# ---------------------------------------------------------------- grid builder
def build_grid(y1, y2, step_minutes, old_time_rule=True):
    """Builds every (day, time-of-day) sample in [y1,y2], handling the old
    Sri Lanka time rule (and its rare day-shift) exactly as run() does."""
    d0 = date(y1, 1, 1).toordinal()
    d1 = date(y2, 12, 31).toordinal()
    ords = np.arange(d0, d1 + 1)
    n_days = len(ords)
    dts = [date.fromordinal(int(o)) for o in ords]
    Y0 = np.array([d.year for d in dts])
    M0 = np.array([d.month for d in dts])
    D0 = np.array([d.day for d in dts])

    if old_time_rule:
        o1, o2 = date(1996, 5, 25).toordinal(), date(1996, 10, 25).toordinal()
        o3, o4 = date(1996, 10, 26).toordinal(), date(2006, 4, 14).toordinal()
        off = np.where((ords >= o1) & (ords <= o2), 6.5,
                        np.where((ords >= o3) & (ords <= o4), 6.0, 5.5))
    else:
        off = np.full(n_days, 5.5)
    adj_day = np.round((off - 5.5) * 60)   # 0 / 30 / 60 minutes

    sun_i_cur, sun_g_cur = sun_sign_and_g_batch(ords)
    sun_i_prev, sun_g_prev = sun_sign_and_g_batch(ords - 1)
    doy_cur = np.array([(d - date(d.year, 1, 1)).days + 1 for d in dts])
    dts_prev = [date.fromordinal(int(o - 1)) for o in ords]
    doy_prev = np.array([(d - date(d.year, 1, 1)).days + 1 for d in dts_prev])
    Y_prev = np.array([d.year for d in dts_prev])
    M_prev = np.array([d.month for d in dts_prev])
    D_prev = np.array([d.day for d in dts_prev])

    times = np.arange(0, 1440, step_minutes)
    n_t = len(times)

    t0 = times[None, :]
    adj = adj_day[:, None]
    t = t0 - adj
    neg = t < 0
    t = np.where(neg, t + 1440, t)

    def pick(cur, prev):
        return np.broadcast_to(np.where(neg, prev[:, None], cur[:, None]), (n_days, n_t))

    Y = pick(Y0, Y_prev).astype(float)
    M = pick(M0, M_prev).astype(float)
    DT = pick(D0, D_prev).astype(float)
    doy = pick(doy_cur, doy_prev).astype(float)
    sun_i = pick(sun_i_cur, sun_i_prev)
    sun_g = pick(sun_g_cur, sun_g_prev).astype(float)

    return dict(ords=ords, times=times, t=t, Y=Y, M=M, DT=DT, doy=doy,
                sun_i=sun_i, sun_g=sun_g)


# ---------------------------------------------------------------- the search
def find_universal_misses(y1=1926, y2=2026, step_minutes=15):
    """Returns (grid, preds, sidereal, truth, all_wrong_mask)."""
    g = build_grid(y1, y2, step_minutes)
    preds = all_methods(g['Y'], g['M'], g['DT'], g['doy'], g['sun_i'], g['sun_g'], g['t'])
    sidereal, truth = true_lagna_sign(g['Y'], g['M'], g['DT'], g['t'])

    all_wrong = np.ones(truth.shape, dtype=bool)
    for pid in METHOD_IDS:
        all_wrong &= (preds[pid] != truth)

    return g, preds, sidereal, truth, all_wrong


def pick_examples(g, preds, sidereal, truth, all_wrong, n=5, seed=11, diverse_pairs=True):
    """Pick n examples, by default spreading across distinct (true, wrong) sign pairs."""
    idx = np.argwhere(all_wrong)
    rng = np.random.default_rng(seed)
    order = rng.permutation(len(idx))
    chosen, seen_pairs = [], set()
    for p in order:
        di, ti = idx[p]
        wrong_sign = int(preds['Page'][di, ti])   # all 15 agree in a universal miss; Page stands for "the wrong sign"
        true_sign = int(truth[di, ti])
        pair = (true_sign, wrong_sign)
        if diverse_pairs and pair in seen_pairs:
            continue
        seen_pairs.add(pair)
        d = date.fromordinal(int(g['ords'][di]))
        tmin = int(g['times'][ti])
        sid = float(sidereal[di, ti])
        deg_in_sign = sid - true_sign * 30
        dist_min = min(deg_in_sign, 30 - deg_in_sign) * 4   # 1 degree of RAMC-ish arc =~ 4 minutes of time here
        row = dict(date=d, hh=tmin // 60, mi=tmin % 60,
                   true_sign=SG[true_sign], wrong_sign=SG[wrong_sign],
                   dist_min=dist_min,
                   per_method={mid: SG[int(preds[mid][di, ti])] for mid in METHOD_IDS})
        chosen.append(row)
        if len(chosen) >= n:
            break
    return chosen


def print_table(rows):
    print(f"{'#':<3}{'Birth date & time (Colombo)':<30}{'Real lagna':<14}{'Every method says':<20}{'Distance from the real cusp'}")
    for i, r in enumerate(rows, 1):
        dt = f"{r['date'].isoformat()}, {r['hh']:02d}:{r['mi']:02d}"
        print(f"{i:<3}{dt:<30}{r['true_sign']:<14}{r['wrong_sign']:<20}{r['dist_min']:.1f} min")
    print()
    for i, r in enumerate(rows, 1):
        print(f"#{i} per-method check: " + ", ".join(f"{m}={v}" for m, v in r['per_method'].items()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--y1', type=int, default=1926)
    ap.add_argument('--y2', type=int, default=2026)
    ap.add_argument('--step', type=int, default=15, help="minutes between samples (smaller = slower, finer)")
    ap.add_argument('--n', type=int, default=5, help="how many examples to print")
    ap.add_argument('--seed', type=int, default=11)
    ap.add_argument('--all-signs', action='store_true', help="don't dedupe by (true,wrong) sign pair")
    args = ap.parse_args()

    print(f"Scanning {args.y1}-{args.y2} every {args.step} min against all {len(METHOD_IDS)} methods...")
    g, preds, sidereal, truth, all_wrong = find_universal_misses(args.y1, args.y2, args.step)
    total = all_wrong.size
    hits = int(all_wrong.sum())
    print(f"{hits:,} / {total:,} moments ({100*hits/total:.2f}%) fool every single method at once.\n")

    rows = pick_examples(g, preds, sidereal, truth, all_wrong, n=args.n, seed=args.seed,
                          diverse_pairs=not args.all_signs)
    print_table(rows)


if __name__ == "__main__":
    main()