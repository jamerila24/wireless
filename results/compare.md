# Improved rules and the paper's detector, scored against chance

Alarm episodes; early = an episode starts in the 14 days before symptom onset (or on it);
chance = random episode starts at the same healthy-day rate; p = chance of doing at least as well at random.
Skip = first 7 high-HR days in a row kept out of the baseline. HR + steps drop alarms only on ALERT (HR high and daily steps >= 1 SD below normal).
Paper CuSum: 223 alarm starts from Supplementary Table 25; 12 fell on days without a judged resting-HR value here and are not counted.

| rule                 |   z | early       | chance   | lift   |     p | by onset+7   | median lead   |   false alarms / month |
|:---------------------|----:|:------------|:---------|:-------|------:|:-------------|:--------------|-----------------------:|
| firmware v1 (α=0.2)  | 1.5 | 25/32 (78%) | 70%      | +8%    | 0.188 | 84%          | 10 d          |                   2.69 |
| firmware v1 (α=0.2)  | 2   | 23/32 (72%) | 52%      | +20%   | 0.014 | 78%          | 8 d           |                   1.64 |
| firmware v1 (α=0.2)  | 2.5 | 17/32 (53%) | 35%      | +18%   | 0.025 | 66%          | 8 d           |                   0.97 |
| firmware v1 (α=0.2)  | 3   | 11/32 (34%) | 24%      | +11%   | 0.112 | 44%          | 8 d           |                   0.61 |
| 2 days in a row      | 1.5 | 6/32 (19%)  | 15%      | +4%    | 0.36  | 44%          | 4 d           |                   0.37 |
| 2 days in a row      | 2   | 3/32 (9%)   | 5%       | +5%    | 0.177 | 16%          | 3 d           |                   0.1  |
| 2 days in a row      | 2.5 | 0/32 (0%)   | 0%       | -0%    | 1     | 6%           |               |                   0.01 |
| 2 days in a row      | 3   | 0/32 (0%)   | 0%       | -0%    | 1     | 6%           |               |                   0.01 |
| skip high days       | 1.5 | 28/32 (88%) | 83%      | +4%    | 0.337 | 88%          | 11 d          |                   4.07 |
| skip high days       | 2   | 23/32 (72%) | 64%      | +8%    | 0.207 | 78%          | 8 d           |                   2.28 |
| skip high days       | 2.5 | 18/32 (56%) | 43%      | +13%   | 0.088 | 66%          | 8 d           |                   1.27 |
| skip high days       | 3   | 13/32 (41%) | 29%      | +12%   | 0.096 | 50%          | 8 d           |                   0.76 |
| 2 days + skip        | 1.5 | 17/32 (53%) | 49%      | +4%    | 0.382 | 81%          | 9 d           |                   1.51 |
| 2 days + skip        | 2   | 9/32 (28%)  | 25%      | +3%    | 0.411 | 66%          | 6 d           |                   0.65 |
| 2 days + skip        | 2.5 | 4/32 (12%)  | 12%      | +0%    | 0.576 | 38%          | 6 d           |                   0.3  |
| 2 days + skip        | 3   | 2/32 (6%)   | 6%       | +1%    | 0.547 | 22%          | 6 d           |                   0.13 |
| HR + steps drop      | 1.5 | 13/32 (41%) | 41%      | +0%    | 0.563 | 69%          | 8 d           |                   1.17 |
| HR + steps drop      | 2   | 8/32 (25%)  | 24%      | +1%    | 0.517 | 59%          | 6 d           |                   0.62 |
| HR + steps drop      | 2.5 | 7/32 (22%)  | 14%      | +8%    | 0.144 | 47%          | 6 d           |                   0.33 |
| HR + steps drop      | 3   | 4/32 (12%)  | 9%       | +4%    | 0.316 | 28%          | 6 d           |                   0.21 |
| α=0.05               | 1.5 | 26/32 (81%) | 59%      | +23%   | 0.005 | 88%          | 6 d           |                   1.99 |
| α=0.05               | 2   | 19/32 (59%) | 40%      | +19%   | 0.021 | 66%          | 6 d           |                   1.16 |
| α=0.05               | 2.5 | 14/32 (44%) | 26%      | +18%   | 0.02  | 53%          | 6 d           |                   0.67 |
| α=0.05               | 3   | 10/32 (31%) | 18%      | +13%   | 0.045 | 41%          | 6 d           |                   0.44 |
| firmware v2 (α=0.1)  | 1.5 | 25/32 (78%) | 62%      | +16%   | 0.038 | 84%          | 8 d           |                   2.2  |
| firmware v2 (α=0.1)  | 2   | 23/32 (72%) | 45%      | +27%   | 0.002 | 75%          | 6 d           |                   1.35 |
| firmware v2 (α=0.1)  | 2.5 | 15/32 (47%) | 28%      | +19%   | 0.016 | 56%          | 7 d           |                   0.73 |
| firmware v2 (α=0.1)  | 3   | 10/32 (31%) | 19%      | +12%   | 0.068 | 41%          | 6 d           |                   0.48 |
| paper CuSum (hourly) |     | 16/32 (50%) | 27%      | +23%   | 0.004 | 66%          | 6 d           |                   0.71 |

## Per case at z = 2 (early = True)

| user    |   firmware v1 (α=0.2) |   2 days in a row |   skip high days |   2 days + skip |   HR + steps drop |   α=0.05 |   firmware v2 (α=0.1) |   paper CuSum (hourly) |
|:--------|----------------------:|------------------:|-----------------:|----------------:|------------------:|---------:|----------------------:|-----------------------:|
| A0NVTRV |                     1 |                 0 |                1 |               0 |                 0 |        0 |                     1 |                      1 |
| A0VFT1N |                     1 |                 1 |                1 |               1 |                 1 |        0 |                     1 |                      1 |
| A1K5DRI |                     1 |                 0 |                1 |               0 |                 0 |        1 |                     1 |                      0 |
| A1ZJ41O |                     0 |                 0 |                0 |               0 |                 0 |        0 |                     0 |                      0 |
| A36HR6Y |                     1 |                 0 |                1 |               1 |                 0 |        1 |                     1 |                      0 |
| A3OU183 |                     0 |                 0 |                0 |               1 |                 1 |        0 |                     0 |                      0 |
| A4E0D03 |                     1 |                 0 |                1 |               0 |                 0 |        1 |                     1 |                      0 |
| A4G0044 |                     1 |                 0 |                1 |               0 |                 0 |        1 |                     1 |                      1 |
| A7EM0B6 |                     1 |                 0 |                1 |               0 |                 0 |        1 |                     1 |                      0 |
| AA2KP1S |                     1 |                 0 |                1 |               0 |                 0 |        0 |                     1 |                      1 |
| AAXAA7Z |                     1 |                 0 |                1 |               1 |                 0 |        1 |                     1 |                      1 |
| AFPB8J2 |                     0 |                 0 |                0 |               0 |                 0 |        0 |                     0 |                      0 |
| AHYIJDV |                     1 |                 0 |                1 |               0 |                 1 |        0 |                     1 |                      0 |
| AIFDJZB |                     1 |                 0 |                1 |               0 |                 0 |        1 |                     1 |                      1 |
| AJ7TSV9 |                     1 |                 0 |                1 |               0 |                 0 |        1 |                     1 |                      0 |
| AJMQUVV |                     1 |                 0 |                1 |               0 |                 0 |        1 |                     1 |                      0 |
| AJWW3IY |                     1 |                 1 |                1 |               1 |                 1 |        1 |                     1 |                      1 |
| AKXN5ZZ |                     1 |                 0 |                1 |               0 |                 0 |        1 |                     1 |                      1 |
| AMV7EQF |                     1 |                 0 |                1 |               0 |                 0 |        0 |                     0 |                      1 |
| AOYM4KG |                     0 |                 0 |                0 |               0 |                 0 |        1 |                     1 |                      1 |
| APGIB2T |                     0 |                 0 |                0 |               0 |                 0 |        0 |                     0 |                      1 |
| AQC0L71 |                     0 |                 0 |                0 |               0 |                 0 |        0 |                     0 |                      0 |
| AS2MVDL |                     1 |                 1 |                1 |               1 |                 0 |        1 |                     1 |                      1 |
| ASFODQR |                     1 |                 0 |                1 |               1 |                 1 |        1 |                     1 |                      1 |
| ATHKM6V |                     1 |                 0 |                1 |               1 |                 1 |        1 |                     1 |                      0 |
| AURCTAK |                     0 |                 0 |                0 |               0 |                 0 |        0 |                     0 |                      0 |
| AUY8KYW |                     0 |                 0 |                0 |               0 |                 0 |        0 |                     0 |                      1 |
| AV2GF3B |                     1 |                 0 |                1 |               0 |                 1 |        1 |                     1 |                      0 |
| AX6281V |                     1 |                 0 |                1 |               0 |                 1 |        1 |                     1 |                      1 |
| AYEFCWQ |                     0 |                 0 |                0 |               0 |                 0 |        0 |                     0 |                      0 |
| AYWIEKR |                     1 |                 0 |                1 |               1 |                 0 |        1 |                     1 |                      1 |
| AZIK4ZA |                     1 |                 0 |                1 |               0 |                 0 |        1 |                     1 |                      0 |
