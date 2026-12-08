# Find-Lagna

Quick Sri Lankan lagna (ascendant) calculator — all methods, one page.

🌐 Live: https://lagna.ishanoshada.com/

## Methods

| # | Method | Memorise | Formula |
|---|--------|----------|---------|
| A | Sun-sign baseline | 12 dates + rules | `x = t − 6.15 + 4d`, lagna = Sun + ⌊x/2h⌋ |
| B | Month-code units | 5, 12 | `lagna = month + 5 + ⌊(N + date + 12)/30⌋` |
| C | Month → start-sign | 12 digits | `lagna = start(month) + ⌊(t + 4·date + 0.48)/2h⌋` |
| D | Month-offset tables (15/10/5/1 min) | 12 numbers | `lagna = ⌊(t + 4·date + offset(month))/2h⌋ mod 12` |
| E | Day-of-year linear | 3.94, 10.52 | `lagna = ⌊(t + 3.94·doy + 10.52)/2h⌋ mod 12` |

- **t** = local time (minutes), **d** = days since sun entered sign, **doy** = day of year
- Old Sri Lanka time rule (1996–2006) auto-applied
- Remainder near a sign boundary → verify with a panchanga

## Stack

Single `index.html` — no build, no dependencies. Deploy on Vercel.

## Local run

```bash
python3 -m http.server 8000
# open http://localhost:8000
```

