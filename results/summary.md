# Warning rule replayed on Stanford COVID-19 wearables data

Firmware settings (HR z >= 2.0, HR only):

- COVID-19 cases with judged days in the 14 days before onset: **32** of 32
- WATCH on or before symptom onset: **23 / 32** (72%), median lead 8 days
- WATCH by onset + 7 days: 25 / 32 (78%)
- False-alarm rate on healthy days (108 people): 5.8% of days = **1.7 WATCH days / month**
- Random alarms at that rate would 'detect' 54% of cases early

## Threshold trade-off

| HR z | early detection | chance level | WATCH days / month (healthy) |
|---|---|---|---|
| 1.5 | 78% | 75% | 3.10 |
| 2.0 | 72% | 54% | 1.74 |
| 2.5 | 53% | 35% | 0.98 |
| 3.0 | 34% | 24% | 0.62 |
| 3.5 | 28% | 16% | 0.40 |
| 4.0 | 22% | 11% | 0.27 |
| 5.0 | 6% | 5% | 0.13 |

## Per case (firmware settings)

| user    |   days_judged | early   |   lead_days | by_late   |
|:--------|--------------:|:--------|------------:|:----------|
| A0NVTRV |            14 | True    |          14 | True      |
| A0VFT1N |            15 | True    |          11 | True      |
| A1K5DRI |            15 | True    |           8 | True      |
| A1ZJ41O |             3 | False   |         nan | False     |
| A36HR6Y |             9 | True    |           6 | True      |
| A3OU183 |            13 | False   |         nan | True      |
| A4E0D03 |            15 | True    |           8 | True      |
| A4G0044 |            15 | True    |           0 | True      |
| A7EM0B6 |            15 | True    |          12 | True      |
| AA2KP1S |            15 | True    |          14 | True      |
| AAXAA7Z |            15 | True    |           4 | True      |
| AFPB8J2 |            15 | False   |         nan | False     |
| AHYIJDV |            15 | True    |          13 | True      |
| AIFDJZB |            15 | True    |           0 | True      |
| AJ7TSV9 |             4 | True    |           1 | True      |
| AJMQUVV |            15 | True    |           6 | True      |
| AJWW3IY |            15 | True    |          10 | True      |
| AKXN5ZZ |            15 | True    |           5 | True      |
| AMV7EQF |            15 | True    |          14 | True      |
| AOYM4KG |            15 | False   |         nan | False     |
| APGIB2T |            14 | False   |         nan | False     |
| AQC0L71 |            15 | False   |         nan | True      |
| AS2MVDL |            15 | True    |           4 | True      |
| ASFODQR |            15 | True    |          14 | True      |
| ATHKM6V |             7 | True    |           7 | True      |
| AURCTAK |            15 | False   |         nan | False     |
| AUY8KYW |            15 | False   |         nan | False     |
| AV2GF3B |            14 | True    |          10 | True      |
| AX6281V |            15 | True    |           0 | True      |
| AYEFCWQ |             6 | False   |         nan | False     |
| AYWIEKR |            15 | True    |          11 | True      |
| AZIK4ZA |            13 | True    |           0 | True      |
