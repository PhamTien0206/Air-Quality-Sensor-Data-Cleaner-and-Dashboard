"""Kiểm tra parser và cleaning bằng file mẫu tests/data/sample_AirQualityUCI.csv.

File mẫu do nhóm tự tạo theo ĐÚNG định dạng UCI (không phải số liệu thật):
  5 dòng dữ liệu + 2 dòng rỗng ";;;;" ở cuối.
  CO(GT) dòng 3 = -200, NMHC(GT) dòng 2–5 = -200, NO2(GT) dòng 3 = -200,
  RH dòng 5 = 150 (bất khả thi, > 100 %).

Chạy:  python -m unittest discover tests
"""
import math
import unittest
from datetime import datetime
from pathlib import Path

import numpy as np

from src.cleaning import apply_flags, flag_out_of_range, missing_summary
from src.parser import parse_csv, parse_number

SAMPLE = Path(__file__).parent / "data" / "sample_AirQualityUCI.csv"


class TestParser(unittest.TestCase):
    def setUp(self):
        self.ds, self.stats = parse_csv(SAMPLE)

    def test_decimal_comma(self):
        self.assertEqual(parse_number("2,5"), 2.5)
        self.assertEqual(parse_number("0,7500"), 0.75)
        self.assertTrue(math.isnan(parse_number("")))

    def test_row_count_and_empty_rows(self):
        self.assertEqual(len(self.ds), 5)
        self.assertEqual(self.stats.empty_rows_skipped, 2)
        self.assertEqual(self.stats.bad_rows, [])

    def test_timestamp(self):
        self.assertEqual(self.ds.timestamps[0].astype(datetime), datetime(2004, 3, 10, 18, 0))
        self.assertEqual(self.ds.timestamps[3].astype(datetime), datetime(2004, 3, 11, 0, 0))

    def test_sentinel_becomes_nan_but_raw_kept(self):
        co = self.ds.column("CO(GT)")
        self.assertTrue(np.isnan(co[2]))
        self.assertEqual(self.ds.raw["CO(GT)"][2], -200.0)
        self.assertEqual(self.stats.sentinel_counts["CO(GT)"], 1)
        self.assertEqual(self.stats.sentinel_counts["NMHC(GT)"], 4)

    def test_manual_mean_co(self):
        """Kiểm tra tính tay: CO hợp lệ = 2.5, 2, 1.5, 1 -> trung bình 7/4 = 1.75."""
        self.assertAlmostEqual(np.nanmean(self.ds.column("CO(GT)")), 1.75)


class TestCleaning(unittest.TestCase):
    def setUp(self):
        self.ds, _ = parse_csv(SAMPLE)
        self.flags = flag_out_of_range(self.ds)

    def test_rh_out_of_range_flagged(self):
        self.assertEqual(self.flags["RH"].tolist(), [False, False, False, False, True])
        cleaned = apply_flags(self.ds, self.flags)
        self.assertTrue(np.isnan(cleaned.column("RH")[4]))
        self.assertEqual(cleaned.raw["RH"][4], 150.0)  # giá trị gốc vẫn còn

    def test_missing_summary_before_after(self):
        """Kiểm tra tính tay: NMHC có 4/5 giá trị -200 -> chỉ 20 % đầy đủ."""
        rows = {r["column"]: r for r in missing_summary(self.ds, self.flags)}
        self.assertEqual(rows["NMHC(GT)"]["sentinel"], 4)
        self.assertEqual(rows["NMHC(GT)"]["completeness_pct"], 20.0)
        self.assertEqual(rows["RH"]["invalid"], 1)
        self.assertEqual(rows["RH"]["valid"], 4)

    def test_select_date_range(self):
        sub = self.ds.select(start="2004-03-11", end="2004-03-11", variables=["CO(GT)"])
        self.assertEqual(len(sub), 2)
        self.assertEqual(sub.column_names, ["CO(GT)"])


if __name__ == "__main__":
    unittest.main()
