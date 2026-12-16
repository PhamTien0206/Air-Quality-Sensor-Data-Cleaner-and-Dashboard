# Manual Validation

The following checks use `tests/data/sample_AirQualityUCI.csv`, a synthetic
five-record fixture created by the group in the UCI format. It is not a subset
of the real measurements. Two additional empty lines are present in the file.
The expected results are computed manually and compared with automated tests.

## 1. Mean CO concentration

The five raw CO(GT) readings are 2.5, 2.0, -200, 1.5 and 1.0.
The sentinel -200 is excluded as missing.

- Valid count: 4
- Mean: (2.5 + 2.0 + 1.5 + 1.0) / 4 = **1.75**

Tests: `test_manual_mean_co`, `test_monthly_summary_manual_mean`.

## 2. NMHC completeness

The five NMHC(GT) readings are 140, -200, -200, -200 and -200.

- Missing count: 4; valid count: 1.
- Completeness: (1 / 5) × 100 = **20%**.

Test: `test_missing_summary_before_after`.

## 3. Daily CO summaries

| Date | Valid CO values | Manual mean |
|---|---|---:|
| 2004-03-10 | 2.5, 2.0 | (2.5 + 2.0) / 2 = 2.25 |
| 2004-03-11 | 1.5, 1.0 | (1.5 + 1.0) / 2 = 1.25 |

Both results are checked against the exported daily CSV in
`test_daily_summary_manual_mean`. The hourly profile groups observations by
hour of day, not by individual date-hour; hour 20 contains only a missing CO
reading and is exported as a blank cell (`test_hourly_summary_missing_group`).

## 4. Invalid relative humidity

The RH readings are 48.5, 47, 54, 60 and 150. Relative humidity must be within
0–100%. The last value, 150, is outside that range.

- Invalid count: 1; valid count after cleaning: 4.
- Completeness: (4 / 5) × 100 = **80%**.
- The cleaned RH cell is blank and its `RH_flag` is 1 in the exported CSV.
- The original value of 150 remains in `Dataset.raw`.

Tests: `test_rh_out_of_range_flagged`, `test_clean_csv_missing_and_invalid_flags`.

## 5. Overall before/after completeness

There are 5 records × 13 measurement columns = 65 measurement cells.
The raw sentinel count is 1 (CO) + 4 (NMHC) + 1 (NO2) = 6.
One additional cell (RH = 150) is invalid. There are no blank measurement cells.

| Metric | Manual result |
|---|---:|
| Total measurement cells | 65 |
| Missing before cleaning | 6 |
| Additional invalid values | 1 |
| Missing after cleaning | 6 + 1 = 7 |
| Valid after cleaning | 65 - 7 = 58 |
| Completeness after cleaning | (58 / 65) × 100 = 89.23% |

The expected totals are checked against the generated Markdown report in
`test_quality_report_counts`.

## Running the checks

From the project root:

```bash
python3 -m unittest discover tests -v
```

The suite contains eight original tests and seven additional report/export
tests. With the current implementation, all 15 tests pass. These tests verify
the specified cases; they do not establish that every possible input is handled.
