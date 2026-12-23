"""Kiểm tra việc đọc dữ liệu, làm sạch, xuất CSV và viết báo cáo.

File mẫu do nhóm tự tạo theo ĐÚNG định dạng UCI (không phải số liệu thật):
  5 dòng dữ liệu + 2 dòng rỗng ";;;;" ở cuối.
  CO(GT) dòng 3 = -200, NMHC(GT) dòng 2–5 = -200, NO2(GT) dòng 3 = -200,
  RH dòng 5 = 150 (bất khả thi, > 100 %).

Chạy:  python -m unittest discover tests
"""
import csv
import math
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

import numpy as np

from src.analysis import basic_stats, correlation
from src.cleaning import apply_flags, flag_out_of_range, missing_summary
from src.parser import parse_csv, parse_number
from src.report import write_clean_csv, write_period_summary, write_quality_report

SAMPLE = Path(__file__).parent / "data" / "sample_AirQualityUCI.csv"


class TestParser(unittest.TestCase):
    def setUp(self):
        self.dataset, self.stats = parse_csv(SAMPLE)

    def test_decimal_comma(self):
        self.assertEqual(parse_number("2,5"), 2.5)
        self.assertEqual(parse_number("0,7500"), 0.75)
        self.assertTrue(math.isnan(parse_number("")))

    def test_row_count_and_empty_rows(self):
        self.assertEqual(len(self.dataset), 5)
        self.assertEqual(self.stats.empty_rows_skipped, 2)
        self.assertEqual(self.stats.bad_rows, [])

    def test_timestamp(self):
        self.assertEqual(self.dataset.timestamps[0].astype(datetime), datetime(2004, 3, 10, 18, 0))
        self.assertEqual(self.dataset.timestamps[3].astype(datetime), datetime(2004, 3, 11, 0, 0))

    def test_sentinel_becomes_nan_but_raw_kept(self):
        co = self.dataset.column("CO(GT)")
        self.assertTrue(np.isnan(co[2]))
        self.assertEqual(self.dataset.raw["CO(GT)"][2], -200.0)
        self.assertEqual(self.stats.sentinel_counts["CO(GT)"], 1)
        self.assertEqual(self.stats.sentinel_counts["NMHC(GT)"], 4)

    def test_manual_mean_co(self):
        """Kiểm tra tính tay: CO hợp lệ = 2.5, 2, 1.5, 1 -> trung bình 7/4 = 1.75."""
        self.assertAlmostEqual(np.nanmean(self.dataset.column("CO(GT)")), 1.75)


class TestCleaning(unittest.TestCase):
    def setUp(self):
        self.dataset, _ = parse_csv(SAMPLE)
        self.flags = flag_out_of_range(self.dataset)

    def test_rh_out_of_range_flagged(self):
        self.assertEqual(self.flags["RH"].tolist(), [False, False, False, False, True])
        cleaned = apply_flags(self.dataset, self.flags)
        self.assertTrue(np.isnan(cleaned.column("RH")[4]))
        self.assertEqual(cleaned.raw["RH"][4], 150.0)  # giá trị gốc vẫn còn

    def test_missing_summary_before_after(self):
        """Kiểm tra tính tay: NMHC có 4/5 giá trị -200 -> chỉ 20 % đầy đủ."""
        rows = {}
        for row in missing_summary(self.dataset, self.flags):
            rows[row["column"]] = row

        self.assertEqual(rows["NMHC(GT)"]["sentinel"], 4)
        self.assertEqual(rows["NMHC(GT)"]["completeness_pct"], 20.0)
        self.assertEqual(rows["RH"]["invalid"], 1)
        self.assertEqual(rows["RH"]["valid"], 4)

    def test_select_date_range(self):
        selected = self.dataset.select(
            start="2004-03-11", end="2004-03-11", variables=["CO(GT)"]
        )
        self.assertEqual(len(selected), 2)
        self.assertEqual(selected.column_names, ["CO(GT)"])


class TestReport(unittest.TestCase):
    def setUp(self):
        """Đọc và làm sạch 5 dòng mẫu trước mỗi bài kiểm tra."""
        self.dataset, self.stats = parse_csv(SAMPLE)
        self.flags = flag_out_of_range(self.dataset)
        self.cleaned = apply_flags(self.dataset, self.flags)
        self.summary = missing_summary(self.dataset, self.flags)

        # Ghi vào thư mục tạm để test không ghi đè kết quả của main.py.
        temporary_folder = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_folder.cleanup)
        self.output = Path(temporary_folder.name)

    def read_csv(self, path):
        """Đọc từng dòng theo tên cột để dễ kiểm tra từng ô."""
        with path.open(newline="", encoding="utf-8") as file:
            return list(csv.DictReader(file))

    def test_clean_csv_rows_and_header(self):
        path = self.output / "cleaned.csv"
        write_clean_csv(self.cleaned, self.flags, path)
        rows = self.read_csv(path)

        expected_header = ["timestamp"] + self.cleaned.column_names
        for name in self.cleaned.column_names:
            expected_header.append(name + "_flag")

        self.assertEqual(len(rows), 5)
        self.assertEqual(list(rows[0].keys()), expected_header)
        self.assertEqual(rows[0]["timestamp"], "2004-03-10 18:00:00")
        self.assertEqual(float(rows[0]["CO(GT)"]), 2.5)

    def test_clean_csv_missing_and_invalid_flags(self):
        path = self.output / "cleaned.csv"
        write_clean_csv(self.cleaned, self.flags, path)
        rows = self.read_csv(path)

        # Dòng 3 có CO = -200 nên ô để trống và cờ bằng 0.
        self.assertEqual(rows[2]["CO(GT)"], "")
        self.assertEqual(rows[2]["CO(GT)_flag"], "0")

        # Dòng 5 có RH = 150% vượt ngưỡng nên ô để trống và cờ bằng 1.
        self.assertEqual(rows[4]["RH"], "")
        self.assertEqual(rows[4]["RH_flag"], "1")
        self.assertEqual(self.cleaned.raw["RH"][4], 150.0)

    def test_daily_summary_manual_mean(self):
        path = self.output / "daily.csv"
        write_period_summary(self.cleaned, ["CO(GT)"], "D", path)
        rows = self.read_csv(path)

        self.assertEqual(len(rows), 2)
        # Ngày 10/03 bỏ qua -200, còn (2.5 + 2) / 2 = 2.25.
        self.assertEqual(rows[0]["period"], "2004-03-10")
        self.assertEqual(float(rows[0]["CO(GT)"]), 2.25)

        # Ngày 11/03 có trung bình (1.5 + 1) / 2 = 1.25.
        self.assertEqual(rows[1]["period"], "2004-03-11")
        self.assertEqual(float(rows[1]["CO(GT)"]), 1.25)

    def test_monthly_summary_manual_mean(self):
        path = self.output / "monthly.csv"
        write_period_summary(self.cleaned, ["CO(GT)"], "M", path)
        rows = self.read_csv(path)

        # Cả tháng có 4 số đo CO hợp lệ, tổng bằng 7.
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["period"], "2004-03")
        self.assertAlmostEqual(float(rows[0]["CO(GT)"]), 1.75)

    def test_hourly_summary_missing_group(self):
        path = self.output / "hourly.csv"
        write_period_summary(self.cleaned, ["CO(GT)"], "h", path)

        co_by_hour = {}
        for row in self.read_csv(path):
            hour = int(row["period"])
            co_by_hour[hour] = row["CO(GT)"]

        self.assertEqual(set(co_by_hour), {0, 1, 18, 19, 20})
        self.assertEqual(float(co_by_hour[18]), 2.5)
        self.assertEqual(float(co_by_hour[0]), 1.5)
        # Lúc 20 giờ chỉ có một số đo CO là -200.
        self.assertEqual(co_by_hour[20], "")

    def test_quality_report_counts(self):
        path = self.output / "quality_report.md"
        write_quality_report(self.summary, self.stats, path)
        text = path.read_text(encoding="utf-8")

        self.assertIn("Parsed records (whole file): 5", text)
        self.assertIn("Empty rows skipped: 2", text)

        # Có 6 ô -200 và 1 ô RH vượt ngưỡng trong 5 × 13 = 65 ô đo.
        self.assertIn("Missing before cleaning (sentinel + blank): 6", text)
        self.assertIn("Additional invalid values removed: 1", text)
        self.assertIn("Missing after cleaning: 7", text)
        self.assertIn("| RH | 5 | 0 | 0 | 1 | 4 | 1 | 80.00 |", text)
        self.assertIn("| Total | 65 | 6 | 0 | 1 | 58 | 7 | 89.23 |", text)

    def test_quality_report_statistics_and_correlations(self):
        path = self.output / "quality_report.md"
        co = self.cleaned.column("CO(GT)")
        sensor = self.cleaned.column("PT08.S1(CO)")

        basic = {"CO(GT)": basic_stats(co)}
        coefficient, pair_count = correlation(sensor, co)
        correlations = [
            ("PT08.S1(CO)", "CO(GT)", coefficient, pair_count),
            ("X", "Y", float("nan"), 0),
        ]
        write_quality_report(self.summary, self.stats, path, basic, correlations)
        text = path.read_text(encoding="utf-8")

        # Các số dưới đây được tính tay từ 4 cặp còn đủ cả hai giá trị.
        self.assertIn("| CO(GT) | 4 | 1.750 | 0.559 | 1.000 | 2.500 |", text)
        self.assertIn("| PT08.S1(CO) | CO(GT) | 0.994 | 4 |", text)
        self.assertIn("| X | Y | N/A | 0 |", text)


if __name__ == "__main__":
    unittest.main()
