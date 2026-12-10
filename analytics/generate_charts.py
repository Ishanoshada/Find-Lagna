#!/usr/bin/env python3
"""generate_charts.py - single-file generator of random Colombo birth charts.

Inlines lagna_crack.py + fatal_eph.py + chart-gen.py.  Picks `how_much`
random Colombo birth moments (date + clock time), computes the sidereal
(Lahiri) lagna, the whole-sign house of every graha and the Moon nakshatra,
then saves everything to data_charts.json.

Usage:
    python generate_charts.py                        # 1000 samples, seed 42
    python generate_charts.py 5000 --seed 7
    python generate_charts.py 1000 --years 1975 2024 --out data_charts.json

Output: data_charts.json = {"meta": ..., "samples": [ one chart per row ]}
All clock times are Colombo local (UTC+5:30, fixed — the page's "normalised" time).
For a Swiss Ephemeris cross-check of the lagna, see make_data.py.
"""
import argparse
import json
import random
from datetime import date

import numpy as np

# --- place + names -----------------------------------------------------------
LAT, LON = 6.9271, 79.8612                       # Colombo
SG = ["Mesha", "Vrushabha", "Mithuna", "Kataka", "Simha", "Kanya",
      "Thula", "Vruschika", "Dhanu", "Makara", "Kumbha", "Meena"]
SIGNS_SI = ["මේෂ", "වෘෂභ", "මිථුන", "කටක", "සිංහ", "කන්‍යා",
            "තුලා", "වෘශ්චික", "ධනු", "මකර", "කුම්භ", "මීන"]
NK = ["අස්විද", "බරණී", "කැටපත", "රෙහෙණ", "මුවසිරස", "අදාල", "පුනාවැස", "පුෂ",
      "අස්ලිස", "මා", "පුව", "උත්‍ර", "හත", "සිත", "සා", "විසා", "අනුරාධා", "ජ්‍යෙෂ්ඨා",
      "මුල", "පූරාෂාඪ", "උත්‍රාෂාඪ", "ශ්‍රවණ", "ධනිෂ්ඨා", "සතභිස", "පුවපුටුප",
      "උත්‍රපුටුප", "රේවතී"]
GR    = ["රවි", "චන්ද්‍ර", "කුජ", "බුධ", "ගුරු", "සිකුරු", "සෙනසුරු", "රාහු", "කේතු"]
GR_EN = ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "rahu", "ketu"]

# --- sidereal ascendant (Lahiri) --------------------------------------------
def true_asc(O, T):
    """Sidereal ascendant in degrees (0..360).  O = toordinal(), T = Colombo clock minutes."""
    O, T = np.asarray(O, float), np.asarray(T, float)
    d = O + 1721424.5 + (T - 330) / 1440 - 2451545.0
    c = d / 36525
    gmst = 280.46061837 + 360.98564736629 * d + 0.000387933 * c * c
    ramc = np.radians((gmst + LON) % 360)
    eps, phi = np.radians(23.4392911 - 0.0130042 * c), np.radians(LAT)
    asc = np.degrees(np.arctan2(np.cos(ramc),
                                -(np.sin(ramc) * np.cos(eps) + np.tan(phi) * np.sin(eps)))) % 360
    return (asc - (23.8571 + 1.397 * c)) % 360

# --- planetary positions (Standish elements + simple Moon) ------------------
EL = {
    "mercury": [(0.38709927,0.00000037),(0.20563593,0.00001906),(7.00497902,-0.00594749),(252.25032350,149472.67411175),(77.45779628,0.16047689),(48.33076593,-0.12534081)],
    "venus":   [(0.72333566,0.00000390),(0.00677672,-0.00004107),(3.39467605,-0.00078890),(181.97909950,58517.81538729),(131.60246718,0.00268329),(76.67984255,-0.27769418)],
    "earth":   [(1.00000261,0.00000562),(0.01671123,-0.00004392),(-0.00001531,-0.01294668),(100.46457166,35999.37244981),(102.93768193,0.32327364),(0,0)],
    "mars":    [(1.52371034,0.00001847),(0.09339410,0.00007882),(1.84969142,-0.00813131),(-4.55343205,19140.30268499),(-23.94362959,0.44441088),(49.55953891,-0.29257343)],
    "jupiter": [(5.20288700,-0.00011607),(0.04838624,-0.00013253),(1.30439695,-0.00183714),(34.39644051,3034.74612775),(14.72847983,0.21252668),(100.47390909,0.20469106)],
    "saturn":  [(9.53667594,-0.00125060),(0.05386179,-0.00050991),(2.48599187,0.00193609),(49.95424423,1222.49362201),(92.59887831,-0.41897216),(113.66242448,-0.28867794)],
}
def n360(x): return np.mod(x, 360.0)
def n180(x): return np.mod(x + 180, 360.0) - 180
AY0 = 23.8571

def helio(p, T):
    (a0,ar),(e0,er),(I0,Ir),(L0,Lr),(w0,wr),(O0,Or) = EL[p]
    a, e, I = a0+ar*T, e0+er*T, np.radians(I0+Ir*T)
    wbar, Om = w0+wr*T, np.radians(O0+Or*T)
    M = np.radians(n180(L0+Lr*T-wbar)); E = M + e*np.sin(M)
    for _ in range(8): E = E + (M-(E-e*np.sin(E)))/(1-e*np.cos(E))
    xp, yp = a*(np.cos(E)-e), a*np.sqrt(1-e*e)*np.sin(E); w = np.radians(wbar)-Om
    cw, sw, cO, sO, cI = np.cos(w), np.sin(w), np.cos(Om), np.sin(Om), np.cos(I)
    return ((cw*cO-sw*sO*cI)*xp + (-sw*cO-cw*sO*cI)*yp,
            (cw*sO+sw*cO*cI)*xp + (-sw*sO+cw*cO*cI)*yp)

def moon(T):
    r = np.pi/180
    D  = 297.8501921 + 445267.1114034*T
    M  = 357.5291092 + 35999.0502909*T
    Mp = 134.9633964 + 477198.8675055*T
    F  = 93.2720950 + 483202.0175233*T
    Lp = 218.3164477 + 481267.88123421*T
    return n360(Lp + 6.289*np.sin(Mp*r) + 1.274*np.sin((2*D-Mp)*r)
                + 0.6583*np.sin(2*D*r) + 0.2136*np.sin(2*Mp*r)
                - 0.1851*np.sin(M*r) - 0.1143*np.sin(2*F*r))

def positions(O, mins=720, fix=True):
    """Sidereal (Lahiri) longitudes.  O = toordinal(), mins = Colombo clock minutes."""
    T = (np.asarray(O, float) + 1721424.5 + (mins-330)/1440 - 2451545)/36525
    ay = AY0 + 1.397*T
    ex, ey = helio("earth", T)
    a_pl = AY0 if fix else ay                    # Standish planets are J2000-frame
    def g(p):
        px, py = helio(p, T)
        return n360(np.degrees(np.arctan2(py-ey, px-ex)) - a_pl)
    return dict(
        sun  = n360(np.degrees(np.arctan2(-ey, -ex)) - a_pl),
        moon = n360(moon(T) - ay),
        mars = g("mars"), merc = g("mercury"), jup = g("jupiter"),
        ven  = g("venus"), sat = g("saturn"),
        rahu = n360(125.04452 - 1934.136261*T + 0.0020708*T*T - ay),
    )

# --- one full chart ----------------------------------------------------------
def chart(d, mins):
    o = d.toordinal()
    P = positions(o, mins)
    asc = float(true_asc(o, mins))
    lag = int(asc // 30)
    lon = [float(P["sun"]), float(P["moon"]), float(P["mars"]), float(P["merc"]),
           float(P["jup"]), float(P["ven"]), float(P["sat"]),
           float(P["rahu"]), float((P["rahu"] + 180) % 360)]
    houses = [int(x // 30 - lag) % 12 + 1 for x in lon]
    edge   = min(min(x % 30, 30 - x % 30) for x in lon[:8])          # closest graha to a sign edge
    nk     = int(float(P["moon"]) // (360/27))
    nedge  = min(float(P["moon"]) % (360/27), 360/27 - float(P["moon"]) % (360/27))
    return dict(date=d, mins=mins, asc=asc, lag=lag, asc_in=asc % 30,
                lon=lon, houses=houses, nak=nk, edge=edge, nedge=nedge)

# --- main --------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="Generate random Colombo charts -> data_charts.json")
    ap.add_argument("how_much", nargs="?", type=int, default=1000,
                    help="number of samples (default 1000)")
    ap.add_argument("--seed",  type=int, default=42, help="random seed (same seed = same data)")
    ap.add_argument("--years", type=int, nargs=2, default=[1975, 2024], metavar=("FROM", "TO"))
    ap.add_argument("--out",   default="data_charts.json")
    a = ap.parse_args()
    if a.how_much < 1:
        ap.error("how_much must be at least 1")

    rng = random.Random(a.seed)
    first = date(a.years[0], 1, 1).toordinal()
    last  = date(a.years[1], 12, 31).toordinal()

    samples = []
    for i in range(1, a.how_much + 1):
        d = date.fromordinal(rng.randint(first, last))
        m = rng.randrange(1440)                       # clock minute 00:00-23:59
        c = chart(d, m)
        samples.append({
            "id":             i,
            "date":           d.isoformat(),
            "clock":          f"{m//60:02d}:{m%60:02d}",
            "mins":           m,
            "lagna_sign":     c["lag"],
            "lagna_name":     SG[c["lag"]],
            "lagna_name_si":  SIGNS_SI[c["lag"]],
            "asc_deg":        round(c["asc"], 5),
            "deg_in_sign":    round(c["asc_in"], 4),
            "houses":         c["houses"],
            "planets": [
                {"name":    GR_EN[k],
                 "name_si": GR[k],
                 "lon":     round(c["lon"][k], 5),
                 "sign":    int(c["lon"][k] // 30),
                 "house":   c["houses"][k]}
                for k in range(9)
            ],
            "nakshatra":      c["nak"] + 1,
            "nakshatra_name": NK[c["nak"]],
            "edge_min_deg":   round(c["edge"], 4),    # closest graha to a sign boundary
            "nak_edge_deg":   round(c["nedge"], 4),   # Moon distance to a nakshatra boundary
        })

    meta = {
        "how_much": a.how_much,
        "seed":     a.seed,
        "place":    "Colombo",
        "lat": LAT, "lon": LON,
        "years":    a.years,
        "engine":   "built-in (lagna_crack + fatal_eph, Lahiri)",
        "ayanamsa": "Lahiri (Chitrapaksha)",
        "timezone": "UTC+5:30 (fixed, page-normalised clock)",
        "signs":    "0 = Mesha ... 11 = Meena",
        "note":     "clock = Colombo clock reading; all sidereal longitudes use Lahiri.",
    }
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump({"meta": meta, "samples": samples}, f, ensure_ascii=False, indent=2)

    cnt = [0] * 12
    for s in samples:
        cnt[s["lagna_sign"]] += 1
    print(f"wrote {a.out}: {a.how_much} samples, {a.years[0]}-{a.years[1]}, seed {a.seed}")
    print("lagna spread: " + "  ".join(f"{SG[i]} {cnt[i]}" for i in range(12)))
    s0 = samples[0]
    print(f"example: {s0['date']} {s0['clock']} -> {s0['lagna_name']} "
          f"({s0['deg_in_sign']} deg in, nakshatra {s0['nakshatra_name']})")


if __name__ == "__main__":
    main()