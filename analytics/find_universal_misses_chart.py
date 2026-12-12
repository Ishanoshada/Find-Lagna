#!/usr/bin/env python3
"""
find_universal_misses_chart.py

The reverse-method counterpart to find_universal_misses.py.

For a real birth moment, builds the TRUE chart (lagna via the quick Page method,
the other 8 grahas' houses + Moon nakshatra via the real ephemeris -- exactly the
convention the page's own rvVerify1() checks against), feeds that chart into all
10 reverse methods (M1-M10, transcribed from index.html's RV engine), and checks
whether each method's #1-ranked answer lands within +-1 day of the true date.
Finds birth moments where EVERY method's top pick misses.

Verified against the page's own output: given the page's default example chart
(Ravi9 Chandra9 Kuja6 Budha9 Guru6 Sikuru8 Senasuru1 Rahu11 Ketu5, nakshatra
Jyeshtha, 1945-2030), this script reproduces the exact same top date, lagna,
time window, score and candidate-cluster count for all 10 methods.

Usage:
    python3 find_universal_misses_chart.py                    # defaults: 1945-2030, 2000 samples, 5 examples
    python3 find_universal_misses_chart.py --samples 20000     # search harder (slower)
    python3 find_universal_misses_chart.py --y1 1970 --y2 2010
"""
import argparse
import math
import random
from datetime import date

# ================================================================ core ephemeris
SG = ["Mesha","Vrushabha","Mithuna","Kataka","Simha","Kanya","Thula",
      "Vruschika","Dhanu","Makara","Kumbha","Meena"]
ST = [(4,14),(5,15),(6,15),(7,17),(8,17),(9,17),(10,18),(11,17),(12,16),(1,14),(2,13),(3,14)]
GR = ["Ravi","Chandra","Kuja","Budha","Guru","Sikuru","Senasuru","Rahu","Ketu"]
NK = ["Ashwini","Bharani","Krittika","Rohini","Mrigashira","Ardra","Punarvasu","Pushya","Ashlesha","Magha",
      "P.Phalguni","U.Phalguni","Hasta","Chitra","Swati","Vishakha","Anuradha","Jyeshtha","Mula",
      "P.Ashadha","U.Ashadha","Shravana","Dhanishta","Shatabhisha","P.Bhadrapada","U.Bhadrapada","Revati"]

EL = {
 'mercury': ((0.38709927,0.00000037),(0.20563593,0.00001906),(7.00497902,-0.00594749),(252.25032350,149472.67411175),(77.45779628,0.16047689),(48.33076593,-0.12534081)),
 'venus':   ((0.72333566,0.00000390),(0.00677672,-0.00004107),(3.39467605,-0.00078890),(181.97909950,58517.81538729),(131.60246718,0.00268329),(76.67984255,-0.27769418)),
 'earth':   ((1.00000261,0.00000562),(0.01671123,-0.00004392),(-0.00001531,-0.01294668),(100.46457166,35999.37244981),(102.93768193,0.32327364),(0.0,0.0)),
 'mars':    ((1.52371034,0.00001847),(0.09339410,0.00007882),(1.84969142,-0.00813131),(-4.55343205,19140.30268499),(-23.94362959,0.44441088),(49.55953891,-0.29257343)),
 'jupiter': ((5.20288700,-0.00011607),(0.04838624,-0.00013253),(1.30439695,-0.00183714),(34.39644051,3034.74612775),(14.72847983,0.21252668),(100.47390909,0.20469106)),
 'saturn':  ((9.53667594,-0.00125060),(0.05386179,-0.00050991),(2.48599187,0.00193609),(49.95424423,1222.49362201),(92.59887831,-0.41897216),(113.66242448,-0.28867794)),
}

def n360(x): return x % 360
def n180(x): return ((x+180) % 360 + 360) % 360 - 180
def mod(a,n): return (a % n + n) % n

def helio_xy(planet, T):
    a0,ar = EL[planet][0]; e0,er = EL[planet][1]; I0,Ir = EL[planet][2]
    L0,Lr = EL[planet][3]; w0,wr0 = EL[planet][4]; O0,Or = EL[planet][5]
    a=a0+ar*T; e=e0+er*T; I=I0+Ir*T; L=L0+Lr*T; wbar=w0+wr0*T; Om=O0+Or*T; w=wbar-Om
    M = n180(L-wbar)
    es = math.degrees(e)
    E = M+es*math.sin(math.radians(M))
    for _ in range(8):
        dE = (M-(E-es*math.sin(math.radians(E))))/(1-e*math.cos(math.radians(E)))
        E += dE
        if abs(dE) < 1e-6: break
    xp = a*(math.cos(math.radians(E))-e)
    yp = a*math.sqrt(1-e*e)*math.sin(math.radians(E))
    wr,Omr,Ir_ = math.radians(w),math.radians(Om),math.radians(I)
    x = (math.cos(wr)*math.cos(Omr)-math.sin(wr)*math.sin(Omr)*math.cos(Ir_))*xp + (-math.sin(wr)*math.cos(Omr)-math.cos(wr)*math.sin(Omr)*math.cos(Ir_))*yp
    y = (math.cos(wr)*math.sin(Omr)+math.sin(wr)*math.cos(Omr)*math.cos(Ir_))*xp + (-math.sin(wr)*math.sin(Omr)+math.cos(wr)*math.cos(Omr)*math.cos(Ir_))*yp
    return x,y

def geo_lon(planet, T, ex, ey):
    xp,yp = helio_xy(planet,T)
    return n360(math.degrees(math.atan2(yp-ey, xp-ex)))

def moon_lon(T):
    D=297.8501921+445267.1114034*T; M=357.5291092+35999.0502909*T
    Mp=134.9633964+477198.8675055*T; F=93.2720950+483202.0175233*T; Lp=218.3164477+481267.88123421*T
    r=math.radians
    s = (6.289*math.sin(r(Mp))+1.274*math.sin(r(2*D-Mp))+0.6583*math.sin(r(2*D))
         +0.2136*math.sin(r(2*Mp))-0.1851*math.sin(r(M))-0.1143*math.sin(r(2*F)))
    return n360(Lp+s)

def node_lon(T): return n360(125.04452-1934.136261*T+0.0020708*T*T)
def ayan(T): return 23.8571+1.397*T

def jd_ut0(y,m,d):
    yy,mm=y,m
    if mm<=2: yy-=1; mm+=12
    A=math.floor(yy/100); B=2-A+math.floor(A/4)
    return math.floor(365.25*(yy+4716))+math.floor(30.6001*(mm+1))+d+B-1524.5

def eph(y,m,d,tc):
    """[None, Moon, Mars, Mercury, Jupiter, Venus, Saturn, Rahu, Ketu] sidereal longitudes."""
    T = (jd_ut0(y,m,d)+(tc-330)/1440-2451545)/36525
    a = ayan(T)
    ex,ey = helio_xy('earth',T)
    s = lambda l: n360(l-a)
    r_ = s(node_lon(T))
    return [None, s(moon_lon(T)), s(geo_lon('mars',T,ex,ey)), s(geo_lon('mercury',T,ex,ey)),
            s(geo_lon('jupiter',T,ex,ey)), s(geo_lon('venus',T,ex,ey)), s(geo_lon('saturn',T,ex,ey)),
            r_, n360(r_+180)]

def depth(lon, s, w): return w/2 - abs(n180(lon-(s*w+w/2)))

def sl_off(y,m,d):
    o = date(y,m,d).toordinal()
    if date(1996,5,25).toordinal()<=o<=date(1996,10,25).toordinal(): return 6.5
    if date(1996,10,26).toordinal()<=o<=date(2006,4,14).toordinal(): return 6.0
    return 5.5

def sun_info(day_ord):
    Y = date.fromordinal(day_ord).year
    best = None
    for i,(sm,sd) in enumerate(ST):
        for yy in (Y, Y-1):
            s = date(yy,sm,sd).toordinal()
            if s <= day_ord:
                g = day_ord - s
                if best is None or g < best[1]:
                    best = (i, g, sm, sd)
    return best


# ================================================================ RV reverse engine (M1-M10)
RV_DIAL = {2:(332,191.42), 4:(11.7,30.35), 6:(25.7,12.22), 7:(101.4,-19.34)}
RV_N0, RV_NYR, RV_NPD = 14.75, 9.95, 27/27.3217
RV_TOL = {2:2, 4:1, 6:1, 7:0}
RV_M = {'M1':[4,6,7], 'M2':[6,7], 'M3':[4,7], 'M4':[4,6], 'M5':[7],
        'M6':[4,6,7,2], 'M7':[6,7,2], 'M8':[7,2], 'M9':[4,6,7], 'M10':[4,6,7,2]}
RV_Q = {'M9', 'M10'}
RV_DIALQ = {2:(332,191.4), 4:(11,30.3), 6:(26,12.2), 7:(101,-19.4)}

def day_of_year(ordv):
    d = date.fromordinal(ordv)
    return (d - date(d.year,1,1)).days + 1

def rv_t(ordv):
    d = date.fromordinal(ordv)
    return d.year + (day_of_year(ordv)-0.5)/365.25

def rv_sign(g, t, dial):
    c,r = dial[g]
    return math.floor(mod(c+r*(t-2000),360)/30)

def rv_band(g, t, want, tol, dial):
    return abs(mod(rv_sign(g,t,dial)-want+6+12,12)-6) <= tol[g]

def rv_nak_p(ordv):
    y = date.fromordinal(ordv).year
    return mod(RV_N0 + RV_NYR*(y-2000) + RV_NPD*(day_of_year(ordv)-1), 27)

def rv_moon_ok(ordv, nak, tn):
    return abs(mod(rv_nak_p(ordv)-(nak+0.5)+13.5,27)-13.5) <= tn

def rv_moon_signs(nak):
    return sorted(set([math.floor(nak*12/27), math.floor(((nak+1)*12-1)/27)]))

def rv_moon_sign_ok(ordv, want):
    return abs(mod(rv_nak_p(ordv)*360/27-(want*30+15)+540,360)-180) <= 28.4


def rv_solve(h, nak, gs, y1, y2, tol_in, tn, dial):
    tol = tol_in or RV_TOL
    hs = h[0]
    used = [g for g in gs if h[g] is not None]
    s_set = list(range(12)) if nak is None else sorted(set(mod(s-(h[1]-hs),12) for s in rv_moon_signs(nak)))
    per, days = [], []
    for i in s_set:
        years_fit = {g: [] for g in used}
        ok_years = []
        for Y in range(y1, y2+1):
            sm, sd = ST[i]
            st = date(Y,sm,sd).toordinal()
            all_fit = True
            for g in used:
                want = mod(i+h[g]-hs,12)
                if rv_band(g, rv_t(st), want, tol, dial) or rv_band(g, rv_t(st+30), want, tol, dial):
                    years_fit[g].append(Y)
                else:
                    all_fit = False
            if not all_fit: continue
            ok_years.append(Y)
            for k in range(0,31):
                o = st+k
                if nak is not None:
                    if not rv_moon_ok(o, nak, tn or 1): continue
                else:
                    if h[1] is not None and not rv_moon_sign_ok(o, mod(i+h[1]-hs,12)): continue
                if all(rv_band(g, rv_t(o), mod(i+h[g]-hs,12), tol, dial) for g in used):
                    days.append((o,i))
        per.append({'i':i,'years':years_fit,'ok':ok_years})
    days.sort()
    cl = []
    for o,i in days:
        if cl and cl[-1]['i']==i and o-cl[-1]['b']<=1: cl[-1]['b']=o
        else: cl.append({'a':o,'b':o,'i':i})
    return {'sunSigns':s_set, 'per':per, 'cl':cl}


def rv_run(h, nak, gs, y1, y2, dial):
    r = rv_solve(h, nak, gs, y1, y2, None, 1, dial)
    loose = False
    if not r['cl'] and 7 in gs:
        tol2 = dict(RV_TOL); tol2[7]=1
        r = rv_solve(h, nak, gs, y1, y2, tol2, 1, dial)
        loose = True
    r['loose'] = loose
    return r


def rv_time(i, hs, day_ord, off):
    Y = date.fromordinal(day_ord).year
    sm, sd = ST[i]
    st = date(Y,sm,sd).toordinal()
    if st > day_ord: st = date(Y-1,sm,sd).toordinal()
    g = day_ord - st
    shift = 4*g
    k = mod(1-hs,12)
    w = []
    for kk in (k, k+12):
        t0 = max(375+120*kk-shift, 375)
        t1 = min(375+120*kk+120-shift, 1815)
        if t1 > t0: w.append((t0+off, t1+off))
    return {'g':g, 'shift':shift, 'k':k, 'w':w, 'lag': mod(i-(hs-1),12)}


def rv_verify1(i, h, nak, day_ord):
    tm = rv_time(i, h[0], day_ord, 0)
    if not tm['w']: return None
    Y,M,D = date.fromordinal(day_ord).timetuple()[:3]
    off = round((sl_off(Y,M,D)-5.5)*60)
    tm = rv_time(i, h[0], day_ord, off)
    tc = ((tm['w'][0][0]+tm['w'][0][1])/2 - off) % 1440
    L = eph(Y,M,D,tc)
    ok, n, mg = 0, 0, 0.0
    for g in range(1,9):
        if h[g] is not None:
            n += 1
            dp = depth(L[g], mod(tm['lag']+h[g]-1,12), 30)
            if dp >= (-1.2 if g==1 else -0.6): ok += 1
            mg += max(-3, min(dp,3))
    if nak is not None:
        n += 1
        if depth(L[1], nak, 360/27) >= -1.2: ok += 1
    de = 0 if nak is None else abs(mod(rv_nak_p(day_ord)-(nak+0.5)+13.5,27)-13.5)
    return {'ok':ok,'n':n,'mg':mg,'de':de,'tm':tm,'win':tm['w'][0],'off':off,'day':day_ord}


def rv_verify(c, h, nak):
    best = None
    for o in range(c['a'], c['b']+1):
        v = rv_verify1(c['i'], h, nak, o)
        if v and (best is None or v['ok']>best['ok'] or (v['ok']==best['ok'] and
                   (v['de']<best['de']-1e-9 or (abs(v['de']-best['de'])<1e-9 and v['mg']>best['mg'])))):
            best = v
    return best or {'ok':0,'n':0,'tm':rv_time(c['i'],h[0],c['a'],0),'win':None,'day':c['a']}


def rv_rank(cl, h, nak, cap):
    rows = []
    for c in cl[:cap]:
        v = rv_verify(c, h, nak)
        rows.append({'c': {'a':v['day'],'b':v['day'],'i':c['i']}, 'v':v})
    rows.sort(key=lambda r: (-(r['v']['ok']/r['v']['n'] if r['v']['n'] else 0),
                              r['v'].get('de') or 0, -(r['v'].get('mg') or 0), r['c']['a']))
    return rows


def run_method(method_id, h, nak, y1, y2):
    gs = RV_M[method_id]
    dial = RV_DIALQ if method_id in RV_Q else RV_DIAL
    r = rv_run(h, nak, gs, y1, y2, dial)
    ranked = rv_rank(r['cl'], h, nak, 60)
    if nak is not None and (not ranked or (ranked[0]['v']['n'] and ranked[0]['v']['ok']/ranked[0]['v']['n']<1)):
        r2 = rv_run(h, None, gs, y1, y2, dial)
        ranked2 = rv_rank(r2['cl'], h, None, 150)
        score = lambda rk: (rk[0]['v']['ok']/rk[0]['v']['n']) if rk and rk[0]['v']['n'] else -1
        if score(ranked2) > score(ranked):
            r, ranked = r2, ranked2
    return r, ranked


# ================================================================ build a TRUE chart from a real birth moment
def true_chart(Y, M, D, hh, mi, old_time_rule=True):
    """Lagna via the quick (Page) method; the other 8 grahas' houses and the Moon's
    nakshatra via the real ephemeris -- the exact convention rvVerify1() checks against."""
    t = hh*60+mi
    day_ord = date(Y,M,D).toordinal()
    if old_time_rule:
        adj = round((sl_off(Y,M,D)-5.5)*60)
        t -= adj
    if t < 0:
        t += 1440; day_ord -= 1
    Yd,Md,Dd = date.fromordinal(day_ord).timetuple()[:3]
    bi, g, sm, sd = sun_info(day_ord)
    shift = g*4
    tt = t+1440 if t<375 else t
    x = tt-375+shift
    k = math.floor(x/120)
    lagna = mod(bi+mod(k,12),12)

    L = eph(Yd,Md,Dd,t)
    h = [None]*9
    h[0] = mod(bi-lagna,12)+1
    for gi in range(1,9):
        sign_g = math.floor(L[gi]/30)
        h[gi] = mod(sign_g-lagna,12)+1
    nak = math.floor(L[1]/(360/27))
    return {'Y':Y,'M':M,'D':D,'hh':hh,'mi':mi,'h':h,'nak':nak,'lagna':lagna}


# ================================================================ the search
def find_universal_misses(y1=1945, y2=2030, n_samples=2000, seed=1, tol_days=1):
    random.seed(seed)
    misses = []
    for _ in range(n_samples):
        Y = random.randint(y1+1, y2-1)
        M = random.randint(1,12)
        D = random.randint(1,28)
        hh = random.randint(0,23)
        mi = random.randint(0,59)
        c = true_chart(Y,M,D,hh,mi)
        true_ord = date(c['Y'],c['M'],c['D']).toordinal()
        per_method = {}
        any_hit = False
        for mid in RV_M:
            r, ranked = run_method(mid, c['h'], c['nak'], y1, y2)
            if ranked:
                top = ranked[0]
                hit = abs(top['c']['a']-true_ord) <= tol_days
                per_method[mid] = (date.fromordinal(top['c']['a']), top['v']['tm']['lag'],
                                    top['v']['ok'], top['v']['n'], top['c']['a']-true_ord)
                any_hit = any_hit or hit
            else:
                per_method[mid] = None
        if not any_hit:
            misses.append((c, per_method))
    return misses


def print_table(misses, n=5):
    rows = misses[:n]
    print(f"{'#':<3}{'True birth date & time':<26}{'True lagna':<12}{'Every method agrees on':<26}{'Off by'}")
    for i, (c, pm) in enumerate(rows, 1):
        dt = f"{c['Y']}-{c['M']:02d}-{c['D']:02d}, {c['hh']:02d}:{c['mi']:02d}"
        tops = set((v[0], v[1]) for v in pm.values() if v)
        if len(tops) == 1:
            d_, lg_ = next(iter(tops))
            offs = set(v[4] for v in pm.values() if v)
            off_txt = f"{next(iter(offs))} day(s)" if len(offs) == 1 else "varies"
            agree_txt = f"{d_.isoformat()} {SG[lg_]}"
        else:
            agree_txt = "(methods disagree with each other too)"
            off_txt = "-"
        print(f"{i:<3}{dt:<26}{SG[c['lagna']]:<12}{agree_txt:<26}{off_txt}")
    print()
    for i, (c, pm) in enumerate(rows, 1):
        houses = "  ".join(f"{GR[g]}={c['h'][g]}" for g in range(9))
        print(f"#{i} chart used -> {houses}   Chandra nekatha={NK[c['nak']]} (#{c['nak']+1})")
    print()
    for i, (c, pm) in enumerate(rows, 1):
        print(f"#{i} per-method top pick:")
        for mid in RV_M:
            v = pm[mid]
            if v:
                d_, lg_, ok_, n_, off_ = v
                print(f"   {mid:4s} -> {d_.isoformat()}  {SG[lg_]:10s} {ok_}/{n_}  (off by {off_:+d} day(s))")
            else:
                print(f"   {mid:4s} -> no candidates found")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--y1', type=int, default=1945)
    ap.add_argument('--y2', type=int, default=2030)
    ap.add_argument('--samples', type=int, default=2000, help="how many random real birth moments to test")
    ap.add_argument('--n', type=int, default=5, help="how many miss examples to print")
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--tol-days', type=int, default=1, help="a method 'hits' if its top pick is within this many days of the truth")
    args = ap.parse_args()

    print(f"Testing {args.samples} random real birth moments ({args.y1}-{args.y2}) against all 10 reverse methods (M1-M10)...")
    misses = find_universal_misses(args.y1, args.y2, args.samples, args.seed, args.tol_days)
    print(f"{len(misses)} / {args.samples} moments ({100*len(misses)/args.samples:.2f}%) fool every method's top pick at once.\n")
    if misses:
        print_table(misses, args.n)
    else:
        print("None found in this sample -- try --samples 10000 or a different --seed.")


if __name__ == "__main__":
    main()