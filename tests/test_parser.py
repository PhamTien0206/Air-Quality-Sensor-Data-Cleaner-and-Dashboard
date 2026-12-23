import unittest
from pathlib import Path

import numpy as np

from src.parser import parse_csv, parse_number
from src.cleaning import flag_out_of_range, apply_flags, missing_summary

SAMPLE = Path(__file__).parent / "data" / "sample_AirQualityUCI.csv"

def test_decimal_comma():
    assert parse_number("2,5") == 2.5
    assert parse_number("0,7500") == 0.75
    assert np.isnan(parse_number(""))

def test_row_count_and_empty_rows():
    dataset, stats = parse_csv(SAMPLE)

    assert len(dataset) == 5
    assert stats.empty_rows_skipped == 2
    assert stats.bad_rows == []

def test_timestamp():
    dataset, stats = parse_csv(SAMPLE)
    first_time = str(dataset.timestamps[0])
    fourth_time = str(dataset.timestamps[3])

    assert first_time == "2004-03-10T18:00:00"
    assert fourth_time == "2004-03-11T00:00:00"

def test_sentinel_becomes_nan_but_raw_kept():
    dataset, stats = parse_csv(SAMPLE)
    co = dataset.column("CO(GT)")
    original_co = dataset.raw["CO(GT)"]

    assert np.isnan(co[2])
    assert original_co[2] == -200
    assert stats.sentinel_counts["CO(GT)"] == 1
    assert stats.sentinel_counts["NMHC(GT)"] == 4

def test_manual_mean_co():
    dataset, stats = parse_csv(SAMPLE)
    co = dataset.column("CO(GT)")

    expected = (2.5 + 2 + 1.5 + 1) / 4
    actual = np.nanmean(co)

    assert actual == expected

def test_rh_out_of_range_flagged():
    dataset, stats = parse_csv(SAMPLE)
    flags = flag_out_of_range(dataset)

    expected = [False, False, False, False, True]
    actual = list(flags["RH"])

    assert actual == expected

    cleaned = apply_flags(dataset, flags)
    humidity = cleaned.column("RH")

    assert np.isnan(humidity[4])
    assert cleaned.raw["RH"][4] == 150

def test_missing_summary_before_after():
    dataset, stats = parse_csv(SAMPLE)
    flags = flag_out_of_range(dataset)
    summary = missing_summary(dataset, flags)

    rows = {}
    for row in summary:
        name = row["column"]
        rows[name] = row

    expected_percent = (5 - 4) / 5 * 100

    assert rows["NMHC(GT)"]["sentinel"] == 4
    assert rows["NMHC(GT)"]["completeness_pct"] == expected_percent
    assert rows["RH"]["invalid"] == 1
    assert rows["RH"]["valid"] == 4

def test_select_date_range():
    dataset, stats = parse_csv(SAMPLE)
    selected = dataset.select(
        start="2004-03-11",
        end="2004-03-11",
        variables=["CO(GT)"]
    )

    assert len(selected) == 2
    assert selected.column_names == ["CO(GT)"]

def load_tests(loader, tests, pattern):
    functions = [
        test_decimal_comma,
        test_row_count_and_empty_rows,
        test_timestamp,
        test_sentinel_becomes_nan_but_raw_kept,
        test_manual_mean_co,
        test_rh_out_of_range_flagged,
        test_missing_summary_before_after,
        test_select_date_range
    ]
    for function in functions:
        test = unittest.FunctionTestCase(function)
        tests.addTest(test)
    return tests

if __name__ == "__main__":
    unittest.main()