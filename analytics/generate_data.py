#!/usr/bin/env python3
"""
make_data.py - SCRIPT 1 of 2.  Creates data.json: random birth moments in Colombo with the REAL lagna.

The real lagna comes from the Swiss Ephemeris (package "pyswisseph"), the reference engine used by
professional astrology software: sidereal ascendant, Lahiri ayanamsa, Colombo 6.93 N 79.85 E.

    pip install pyswisseph

Usage:
    python make_data.py 1000                       -> data.json with 1000 samples
    python make_data.py 100000 --seed 7 --out big.json
    python make_data.py 5000 --years 1975 2024
    python make_data.py 1000 --engine builtin      (no package: own formula, same result to 0.005 deg)

Every run also cross-checks the Swiss Ephemeris answer against the built-in formula and prints the result.
Sri Lanka's real clock offset is used for each date (+5:30 normally, +6:30 from 1996-05-25 and +6:00 from
1996-10-26 until 2006-04-14), so the data also tests the "old Sri Lanka time rule" of the methods.
"""
import argparse, json, math, random, sys
from datetime import date, datetime, timedelta

LAT, LON = 6.93, 79.85                      # Colombo (fixed)
SIGNS = ["මේෂ", "වෘෂභ", "මිථුන", "කටක", "සිංහ", "කන්‍යා", "තුලා", "වෘශ්චික", "ධනු", "මකර", "කුම්භ", "මීන"]
EPOCH = datetime(1970, 1, 1)


def sl_offset(d):
    """Real Sri Lanka clock offset from UTC (hours) on date d."""
    if date(1996, 5, 25) <= d <= date(1996, 10, 25):
        return 6.5
    if date(1996, 10, 26) <= d <= date(2006, 4, 14):
        return 6.0
    return 5.5


def builtin_ascendant(utc):
    """Own formula (sidereal time + obliquity + Lahiri). Only used as a cross-check or with --engine builtin."""
    jd = (utc - EPOCH).total_seconds() / 86400.0 + 2440587.5
    T = jd - 2451545.0
    lst = math.radians((280.46061837 + 360.98564736629 * T + LON) % 360)
    eps = math.radians(23.4393 - 3.563e-7 * T)
    phi = math.radians(LAT)
    asc = math.degrees(math.atan2(math.cos(lst), -(math.sin(lst) * math.cos(eps) + math.tan(phi) * math.sin(eps)))) % 360
    return (asc - (23.853 + 0.013969 * T / 365.25)) % 360


def load_swisseph():
    try:
        import swisseph as swe
    except ImportError:
        sys.exit("The real engine is missing.  Install it with:   pip install pyswisseph\n"
                 "(or run with  --engine builtin  to use the built-in formula)")
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    return swe


def swiss_ascendant(swe, utc):
    """Sidereal (Lahiri) ascendant in degrees from the Swiss Ephemeris, plus the ayanamsa used."""
    jd = swe.julday(utc.year, utc.month, utc.day, utc.hour + utc.minute / 60.0 + utc.second / 3600.0)
    _cusps, ascmc = swe.houses_ex(jd, LAT, LON, b"P", swe.FLG_SIDEREAL)
    return ascmc[0] % 360, swe.get_ayanamsa_ut(jd)


def main():
    ap = argparse.ArgumentParser(description="Create data.json: random Colombo moments + real lagna")
    ap.add_argument("how_much", nargs="?", type=int, default=1000000, help="number of samples (default 1000)")
    ap.add_argument("--seed", type=int, default=42, help="random seed (same seed = same data)")
    ap.add_argument("--years", type=int, nargs=2, default=[1975, 2024], metavar=("FROM", "TO"))
    ap.add_argument("--out", default="data.json")
    ap.add_argument("--engine", choices=["swisseph", "builtin"], default="swisseph")
    a = ap.parse_args()
    if a.how_much < 1:
        ap.error("how_much must be at least 1")

    swe = load_swisseph() if a.engine == "swisseph" else None
    rng = random.Random(a.seed)
    first, last = date(a.years[0], 1, 1).toordinal(), date(a.years[1], 12, 31).toordinal()
    rows, worst, flips = [], 0.0, 0
    for i in range(1, a.how_much + 1):
        d = date.fromordinal(rng.randint(first, last))
        minute = rng.randrange(1440)                                       # clock reading, 00:00-23:59
        off = sl_offset(d)
        utc = datetime(d.year, d.month, d.day) + timedelta(minutes=minute) - timedelta(hours=off)
        own = builtin_ascendant(utc)
        if swe:
            lam, ayan = swiss_ascendant(swe, utc)
            diff = abs((lam - own + 180) % 360 - 180)
            worst = max(worst, diff)
            flips += int(lam // 30) != int(own // 30)
        else:
            lam, ayan = own, 23.853 + 0.013969 * ((utc - EPOCH).total_seconds() / 86400 + 2440587.5 - 2451545) / 365.25
        sign = int(lam // 30)
        rows.append({"id": i, "date": d.isoformat(), "clock": f"{minute // 60:02d}:{minute % 60:02d}",
                     "offset": off, "utc": utc.strftime("%Y-%m-%dT%H:%M"),
                     "asc_deg": round(lam, 5), "lagna": sign, "lagna_name": SIGNS[sign],
                     "deg_in_sign": round(lam % 30, 4), "ayanamsa": round(ayan, 5)})

    engine = (f"Swiss Ephemeris (pyswisseph {getattr(swe, 'version', '?')}), SIDM_LAHIRI, houses_ex"
              if swe else "built-in formula (sidereal time + obliquity + Lahiri)")
    meta = {"how_much": a.how_much, "seed": a.seed, "place": "Colombo", "lat": LAT, "lon": LON,
            "years": a.years, "engine": engine, "ayanamsa": "Lahiri (Chitrapaksha)",
            "lagna_index": "0 = Mesha ... 11 = Meena",
            "note": "clock = what a clock showed in Sri Lanka that day; offset = real UTC offset (hours)"}
    with open(a.out, "w", encoding="utf-8") as f:
        f.write('{"meta":' + json.dumps(meta, ensure_ascii=False) + ',\n"samples":[\n')
        f.write(",\n".join(json.dumps(r, ensure_ascii=False) for r in rows))
        f.write("\n]}\n")

    cnt = [0] * 12
    for r in rows:
        cnt[r["lagna"]] += 1
    print(f"wrote {a.out}: {a.how_much} samples, {a.years[0]}-{a.years[1]}, seed {a.seed}")
    print(f"engine: {engine}")
    print("lagna spread: " + "  ".join(f"{SIGNS[i]} {cnt[i]}" for i in range(12)))
    if swe:
        print(f"cross-check vs built-in formula: max difference {worst:.4f} deg ({worst * 4:.2f} min), "
              f"lagna sign differs in {flips} of {a.how_much} ({100 * flips / a.how_much:.3f}%)")
    r0 = rows[0]
    print(f"example: {r0['date']} {r0['clock']} (clock) -> {r0['lagna_name']} ({r0['deg_in_sign']} deg in)")


if __name__ == "__main__":
    main()