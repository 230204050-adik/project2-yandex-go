# Yandex Go Kazakhstan: rush-hour matching bottleneck

**Author:** Adilet Sattar · DA Project 2, Task 2

**Problem:** at weekday rush hours Yandex Go passengers in Almaty and Astana wait longer, pay surge prices and more orders fail.
**Bottleneck:** matching. The number of free drivers per order near the pickup point falls from about 1.4 at midday to about 0.8 at 08:00 and 18:00.

| # | H0 | Test | Result |
|---|----|------|--------|
| 1 | Mean pickup wait is the same at rush hours and other hours | Welch t-test | 3.88 vs 2.68 min, p < 0.001 → **H0 rejected** |
| 2 | Share of failed orders is the same at rush hours and other hours | chi-square | 9.7% vs 6.2%, p < 0.001 → **H0 rejected** |
| 3 | Mean pickup wait is the same in Almaty and Astana | Welch t-test | 3.03 vs 3.12 min, p = 0.125 → H0 not rejected |

**Advice:** move idle drivers into high-demand districts before the peaks, pay driver bonuses for rush hours, and A/B test the bonuses by district.

## Files
| File | What it is |
|------|------------|
| `memo.pdf` | 1-page memo: problem → bottleneck → H1 → H0 → result → advice |
| `data_note.pdf` | Sources with links, how the data was generated, cleaning steps, bias check |
| `data_raw.csv` | Raw export: 6,090 rows, with duplicates, mixed formats and errors |
| `data_clean.csv` | Clean data: 6,000 orders × 22 columns |
| `data_dictionary.csv` | For every column: meaning, type, unit, allowed range, missing-value code |
| `analysis.ipynb` | Cleaning, sanity check against public figures, hypothesis tests, charts |
| `simulate_data.py` | Generator of `data_raw.csv` (seed 42, reproducible) |

The data is **simulated** and anchored on public figures: about 3-minute average pickup, a 1,134 KZT average trip, ~720 KZT for 2–4 km, and the 9–11 Oct 2026 outage. See `data_note.pdf`. To reproduce: `python simulate_data.py`, then run `analysis.ipynb`.
