# Find-Lagna

Quick Sri Lankan lagna (ascendant) calculator - 14 methods, full step logs, bilingual (සිංහල / English).

🌐 Live: https://lagna.ishanoshada.com/

## Methods

`t` = local time in minutes · `d` = days since the Sun entered its sign · `doy` = day of year.
"Exact / Miss" = exact-sign % / miss-by->15-min % shown in the app; hold-out % in parentheses.

### Baseline
| ID | Method | Memorise | Formula | Exact / Miss |
|----|--------|----------|---------|--------------|
| Page | Sun-sign baseline | 12 dates + rules | `x = t − 6.15 + 4d`, lagna = Sun + ⌊x/2h⌋ | 90.8 / 1.6 (91.1) |

### Fast — minimal memory
| ID | Method | Memorise | Formula | Exact / Miss |
|----|--------|----------|---------|--------------|
| S2 | One-constant | ×4 and 8.48 | `x = t + 4·date + 8.48`, lagna = ⌊x/2h⌋ + month (Mesha = 0) | 92.6 / 0.7 (92.6) |
| S3 | Date-shift | ×4, +12, +4 | `x = t + 4·(date + 12)`, lagna = ⌊x/2h⌋ + month + 4 | 92.6 / 0.7 (92.6) |
| E3 | Two-dial decimal | ÷30, 4.4 | `lagna = ⌊month + date/30 + hours/2 + 4.4⌋ mod 12` | 92.6 / 0.7 (92.6) |
| E3t | Two-dial tenth-hour | ÷30, 4.4, tenths table | `lagna = ⌊month + date/30 + tenths/2 + 4.4⌋ mod 12` | 92.5 / 0.8 (92.4) |

### Fast but coarse
| ID | Method | Memorise | Formula | Exact / Miss |
|----|--------|----------|---------|--------------|
| S2b | Whole-hour round-up | ×4, +4, round up | `x = t + 4·date`, lagna = ⌈hour(x)/2⌉ + month + 4 | 88.3 / 2.7 (88.9) |
| H2 | Hour-only | ×4, +4, hour only | `x = round-hour(t) + 4·date`, lagna = ⌈hour(x)/2⌉ + month + 4 | 83.0 / 7.3 (84.0) |

### Tables & units
| ID | Method | Memorise | Formula | Exact / Miss |
|----|--------|----------|---------|--------------|
| B | Month-code units | 5, 12 | `N = 15·h + min/4`, lagna = month + 5 + ⌊(N + date + 12)/30⌋ (wrap 12) | 92.6 / 0.7 (92.6) |
| C | Month → start-sign | 12 digits | `lagna = start(month) + ⌊(t + 4·date + 0.48)/2h⌋` | 92.6 / 0.7 |
| D15 | Month-offset (15-min) | 12 numbers | `lagna = ⌊(t + 4·date + offset(month))/2h⌋ mod 12` | 92.1 / 1.0 |
| D10 | Month-offset (10-min) | 12 numbers | same as D15, 10-min table | 92.3 / 0.8 |
| D5  | Month-offset (5-min)  | 12 numbers | same as D15, 5-min table  | 92.6 / 0.7 |
| D1  | Month-offset (1-min)  | 12 numbers | same as D15, 1-min table  | 92.8 / 0.7 |

### Day-of-year
| ID | Method | Memorise | Formula | Exact / Miss |
|----|--------|----------|---------|--------------|
| A | Day-of-year linear | 3.94, 10.52 | `lagna = ⌊(t + 3.94·doy + 10.52)/2h⌋ mod 12` | 92.8 / 0.6 |

## Notes

- **Old Sri Lanka time rule** (1996–2006) is auto-applied per date; toggle to disable.
- **Remainder near a sign boundary** → the app flags "verify" and you should confirm with a panchanga.
- **Sign numbering**: fast methods (S2, S3, E3, E3t, S2b, H2) use *Mesha = 0*; the UI also shows +1 numbering.
- **Docs popups**: every method has a built-in "📖 Docs" dialog with the full step list and memorise table.
- **Language**: Sinhala/English switch persisted in `localStorage` (`lg`).

## Stack

Single `index.html` — no build, no dependencies. Deploy on Vercel.

## Local run

```bash
python3 -m http.server 8000
# open http://localhost:8000
```