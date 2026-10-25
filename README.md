# covid-replay: does a wearable early-warning rule work on real data?

521168S-3012 Wireless Measurements Project, Self-Study (10 ECTS). Own topic, no hardware.

The course example says heart rate was higher than usual the day *before* COVID symptoms. This project writes
the warning logic for an ESP8266 (Wemos D1 mini) MIoT wearable as plain C++ (`firmware/`): learn the wearer's
resting heart rate, and warn when a day is clearly above it (z ≥ 2). Instead of building the device, the logic is
tested on public smartwatch data. The project then improves the rule, compares it with the published detector,
and updates the embedded logic.

**Data:** Stanford COVID-19 wearables dataset (Mishra et al., *Nature Biomedical Engineering* 4, 1208–1220,
2020, doi:10.1038/s41551-020-00640-6). Fitbit per-minute heart rate and steps from 118 people: 32 with COVID-19,
about 15 with other illnesses, the rest healthy. Dates are shifted per person for privacy. Symptom and diagnosis
dates come from the paper's Supplementary Data 1, Table 3. The paper's own online (CuSum) alarms come from
Table 25 of the same file.

## Layout

| Path | What |
|---|---|
| `firmware/baseline.h`, `firmware/config.h` | the embedded decision logic and its constants (no Arduino dependencies) |
| `tests/test_baseline.cpp` | host unit tests for the embedded logic |
| `daily.py` | raw Fitbit minutes → one resting-HR value and step total per day, plus illness labels |
| `replay.cpp` | feeds the daily values through `baseline.h`, exactly as the device would close a day |
| `evaluate.py` | characterises the original rule (v1): per-day WATCH rate, onset plot, threshold trade-off |
| `compare.py` | rule variants and the paper's CuSum, scored per alarm episode against chance |
| `results/` | `summary.md`, `onset.png`, `tradeoff.png` (v1); `compare.md`, `compare.csv`, `compare.png` |
| `report/build_report.py` | builds the final report (DOCX + PDF) from the course template and `results/` |

## Run

```sh
uv venv .venv && uv pip install --python .venv/bin/python pandas openpyxl matplotlib tabulate
curl -L -o data/raw/COVID-19-Wearables.zip https://storage.googleapis.com/gbsc-gcp-project-ipop_public/COVID-19/COVID-19-Wearables.zip
(cd data/raw && unzip -q COVID-19-Wearables.zip)
mkdir -p data/raw/supp && curl -L -o data/raw/supp/MOESM3.xlsx \
  "https://static-content.springer.com/esm/art%3A10.1038%2Fs41551-020-00640-6/MediaObjects/41551_2020_640_MOESM3_ESM.xlsx"

g++ -std=c++17 -Wall -Wextra -I firmware tests/test_baseline.cpp -o data/t && data/t    # firmware unit tests
.venv/bin/python daily.py                                   # -> data/daily.csv, data/labels.csv (~1 min)
g++ -O2 -std=c++17 -DEWMA_ALPHA=0.2f -I firmware replay.cpp -o replay   # v1 = original firmware setting
./replay < data/daily.csv > data/levels.csv
.venv/bin/python evaluate.py                                # -> results/summary.md, onset.png, tradeoff.png
.venv/bin/python compare.py                                 # -> results/compare.* (rebuilds the replay per variant)
```

## Method

| Step | ESP8266 wearable design | Here |
|---|---|---|
| Resting sample | 30 s window, accelerometer SD < 0.05 g (`acceptSample`) | a minute with 0 steps in it and in the 12 before (paper's definition) |
| Day value | mean of accepted samples, ≥ 12 needed | same, using `baseline.h` |
| Baseline + rule | `baseline.h`, `config.h` | **the same files, compiled in** |
| Skin temperature | MAX30205 (intended) | not in the dataset. HR only, or daily steps in its slot (`replay --steps`) |

Scoring:
- **Early detection**: an alarm on or before symptom onset (up to 14 days before).
- **False alarms**: alarms on "healthy" days, which excludes 21 days before to 28 days after any reported illness date.
- **Chance level**: how many cases random alarms at the false-alarm rate would "detect" in the same window, and
  `p`, the probability of random alarms doing at least as well. Without this the early-detection number is misleading.

`evaluate.py` counts alarm *days* (as the earlier first results did). `compare.py` counts alarm *episodes* (a new
warning), which is what a user notices and what the paper reports.

## Results

**Original rule (v1, z ≥ 2):** 23 of 32 cases (72%) get a WATCH on or before onset, but random alarms would score
54%. There are 1.7 WATCH days per month on healthy days. The clear signal comes **on the day of onset and the
day after** (28% and 24% of cases in WATCH vs 5.8% on healthy days), not the day before (`results/onset.png`).

**Improvements (step 1, `results/compare.md`):**

| rule (z = 2) | early | chance | lift | p | new alarms / month |
|---|---|---|---|---|---|
| firmware v1 (α = 0.2) | 72% | 52% | +20% | 0.014 | 1.64 |
| 2 days in a row | 9% | 5% | +5% | 0.18 | 0.10 |
| keep 7 high days out of baseline | 72% | 64% | +8% | 0.21 | 2.28 |
| HR + steps drop (ALERT only) | 25% | 24% | +1% | 0.52 | 0.62 |
| **firmware v2 (α = 0.1)** | **72%** | **45%** | **+27%** | **0.002** | **1.35** |
| paper CuSum (hourly, step 2) | 50% | 27% | +23% | 0.004 | 0.71 |

- Requiring 2 high days in a row fails because the pre-onset rise is mostly a single-day spike.
- Daily step drops add nothing before onset. Steps are only slightly lower before symptoms (median −0.4 SD)
  and drop clearly from day 3 after (−1.5 SD), so requiring both signals mostly removes true early alarms.
- A slower baseline (EWMA α 0.2 → 0.1, memory ~10 → ~20 days) keeps the same detection with fewer false alarms
  at every threshold. It is as good as the paper's hourly CuSum in lift, though CuSum has fewer false alarms.

**Embedded logic (step 3):** `EWMA_ALPHA` is now 0.1 in `config.h`. The tested-and-rejected options
(`HR_CONFIRM_DAYS`, `FLAGGED_SKIP_DAYS`) stay in `baseline.h` with defaults that turn them off, so the comparison
stays reproducible. `STATE_VERSION` went to 2 because the stored baseline gained a field. All host tests pass.

## Known limits

- shortcut: timestamps look like UTC (this participant's sleep falls at 08–15), so "days" are UTC days. Each day still holds one
  full night. Upgrade if per-person time zones turn up.
- COVID onset = the reported symptom date closest to the first diagnosis. A few participants report several
  illness episodes.
- 32 cases is small. v2 was chosen from about 30 settings on the same cases, so its edge over v1 is optimistic.
  It is consistent at every threshold, though.
- The paper's alarms are scored only on days that have a resting-HR value here (12 of 223 alarms fall elsewhere).
  Their healthy-day rate comes out at 0.71 alarms / 30 days, close to the paper's own 0.62 (Supplementary Table 29).
