
# 🔱 Find-Lagna V4

A quick Sri Lankan Lagna (Ascendant) calculator featuring **14 forward calculation methods** and **10 reverse-engineering methods** to crack a chart back to its birth date and time. Complete with step-by-step logs, smart error correction, and bilingual (සිංහල / English) support.

🌐 **Live:** [https://lagna.ishanoshada.com/](https://lagna.ishanoshada.com/)

---

## 🧭 Part 1: Forward Calculation (Date → Lagna)

`t` = local time in minutes · `d` = days since the Sun entered its sign · `doy` = day of year.
*"Exact / Miss" = exact-sign % / miss-by >15-min % shown in the app; hold-out % in parentheses.*

### Baseline
| ID | Method | Memorise | Formula | Exact / Miss |
|----|--------|----------|---------|--------------|
| Page | Sun-sign baseline | 12 dates + rules | `x = t − 6.15 + 4d`, lagna = Sun + ⌊x/2h⌋ | 90.8 / 1.6 (91.1) |

### Fast — Minimal Memory
| ID | Method | Memorise | Formula | Exact / Miss |
|----|--------|----------|---------|--------------|
| S2 | One-constant | ×4 and 8.48 | `x = t + 4·date + 8.48`, lagna = ⌊x/2h⌋ + month (Mesha = 0) | 92.6 / 0.7 (92.6) |
| S3 | Date-shift | ×4, +12, +4 | `x = t + 4·(date + 12)`, lagna = ⌊x/2h⌋ + month + 4 | 92.6 / 0.7 (92.6) |
| E3 | Two-dial decimal | ÷30, 4.4 | `lagna = ⌊month + date/30 + hours/2 + 4.4⌋ mod 12` | 92.6 / 0.7 (92.6) |
| E3t | Two-dial tenth-hour | ÷30, 4.4, tenths table | `lagna = ⌊month + date/30 + tenths/2 + 4.4⌋ mod 12` | 92.5 / 0.8 (92.4) |

### Fast but Coarse
| ID | Method | Memorise | Formula | Exact / Miss |
|----|--------|----------|---------|--------------|
| S2b | Whole-hour round-up | ×4, +4, round up | `x = t + 4·date`, lagna = ⌈hour(x)/2⌉ + month + 4 | 88.3 / 2.7 (88.9) |
| H2 | Hour-only | ×4, +4, hour only | `x = round-hour(t) + 4·date`, lagna = ⌈hour(x)/2⌉ + month + 4 | 83.0 / 7.3 (84.0) |

### Tables & Units
| ID | Method | Memorise | Formula | Exact / Miss |
|----|--------|----------|---------|--------------|
| B | Month-code units | 5, 12 | `N = 15·h + min/4`, lagna = month + 5 + ⌊(N + date + 12)/30⌋ (wrap 12) | 92.6 / 0.7 (92.6) |
| C | Month → start-sign | 12 digits | `lagna = start(month) + ⌊(t + 4·date + 0.48)/2h⌋` | 92.6 / 0.7 |
| D15 | Month-offset (15-min) | 12 numbers | `lagna = ⌊(t + 4·date + offset(month))/2h⌋ mod 12` | 92.1 / 1.0 |
| D10 | Month-offset (10-min) | 12 numbers | same as D15, 10-min table | 92.3 / 0.8 |
| D5  | Month-offset (5-min)  | 12 numbers | same as D15, 5-min table  | 92.6 / 0.7 |
| D1  | Month-offset (1-min)  | 12 numbers | same as D15, 1-min table  | 92.8 / 0.7 |

### Day-of-Year
| ID | Method | Memorise | Formula | Exact / Miss |
|----|--------|----------|---------|--------------|
| A | Day-of-year linear | 3.94, 10.52 | `lagna = ⌊(t + 3.94·doy + 10.52)/2h⌋ mod 12` | 92.8 / 0.6 |

---

## 🕵️ Part 2: Reverse Engineering (Chart → Date & Lagna)

**"Cracking" a chart without brute force.** Enter the planetary houses and Moon Nakshatra to calculate the exact birth date, lagna, and a 2-hour time window.

### ✨ New in Reverse Engineering:
*   **Mars Dials Added:** Methods M6–M8 and M10 now use Mars to drastically narrow down the candidate dates.
*   **Round-Number Dials (M9, M10):** Simplified degrees (e.g., 332°, 191.4°) make mental calculation even faster.
*   **Compact Steps:** The app merges steps (e.g., Step 1 & 2 combined) for the "Quick" methods to speed up your mental math.
*   **Smart Nakshatra Check:** If your entered Nakshatra doesn't match the Moon house, the app automatically detects it, tells you which Nakshatras *actually* fit, and solves the date without it!

### Reverse Methods
| ID | Method | Planets Used (Dials) | Accuracy (Hold-out) | Avg Dates Left |
|----|--------|----------------------|---------------------|----------------|
| M1 | Jupiter + Saturn + Rahu | 3 slow planets | 99.0% | 2.2 |
| M2 | Saturn + Rahu | 2 slow planets | 98.8% | 3.4 |
| M3 | Jupiter + Rahu | 2 slow planets | 98.8% | 3.5 |
| M4 | Jupiter + Saturn (No Rahu) | 2 slow planets | 99.6% | 8.2 |
| M5 | Rahu only (Fastest) | 1 slow planet | 98.8% | 11.0 |
| **M6** | **Jupiter + Saturn + Rahu + Mars** | **4 dials (fewest dates)** | **99.2%** | **1.0** |
| **M7** | **Saturn + Rahu + Mars** | **3 dials** | **99.2%** | **1.4** |
| **M8** | **Rahu + Mars** | **2 dials (sharper than M5)** | **99.2%** | **3.4** |
| **M9** | **Quick-3 (Round numbers)** | **Rahu + Saturn + Jupiter** | **97.3%** | **6.6** |
| **M10** | **Quick-4 (Round numbers)** | **Rahu + Saturn + Jupiter + Mars** | **97.3%** | **3.1** |

---

## ⚠️ Important Notes

- **Old Sri Lanka Time Rule (1996–2006):** The app automatically applies the -1h or -30m historical time adjustment based on the date. You can toggle this off.
- **Boundary Verification:** If your calculated remainder is near a sign boundary (within ~15-25 mins), the app will flag "verify". You should confirm the exact Lagna with a traditional Panchanga.
- **Sign Numbering:** Forward methods (S2, S3, E3, etc.) use *Mesha = 0* for calculations; the UI handles the +1 numbering for display.
- **Reverse Limits:** The reverse-engineering dials are fitted for dates between **1945 and 2030** using Colombo time. 

---

## 🛠️ Tech Stack & Local Development

- **Stack:** Single `index.html` file — no build process, no dependencies. Pure Vanilla JS.
- **Deploy:** Ready for Vercel, Netlify, or GitHub Pages.

**Run locally:**
```bash
python3 -m http.server 8000
# Open http://localhost:8000 in your browser
```
