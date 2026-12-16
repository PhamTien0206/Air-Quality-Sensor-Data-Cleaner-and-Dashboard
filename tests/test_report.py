"""Tests for Person 3: CSV exports, period summaries and quality report.

Expected values are calculated from the group's five-row sample dataset.
Run from the project root: python3 -m unittest discover tests -v
"""
import csv
import tempfile
import unittest
from pathlib import Path

from src.analysis import basic_stats, correlation
from src.cleaning import apply_flags, flag_out_of_range, missing_summary
from src.parser import parse_csv
from src.report import write_clean_csv, write_period_summary, write_quality_report

SAMPLE = Path(__file__).parent / "data" / "sample_AirQualityUCI.csv"


class TestReport(unittest.TestCase):
    def setUp(self):
        self.dataset, self.stats = parse_csv(SAMPLE)
        self.flags = flag_out_of_range(self.dataset)
        self.cleaned = apply_flags(self.dataset, self.flags)
        self.summary = missing_summary(self.dataset, self.flags)
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.output = Path(temp.name)

    def read_csv(self, path):
        with path.open(newline="", encoding="utf-8") as file:
            return list(csv.DictReader(file))

    def test_clean_csv_rows_and_header(self):
        path = self.output / "cleaned.csv"
        write_clean_csv(self.cleaned, self.flags, path)
        rows = self.read_csv(path)
        self.assertEqual(len(rows), 5)
        expected = ["timestamp"] + self.cleaned.column_names
        expected += [f"{name}_flag" for name in self.cleaned.column_names]
        self.assertEqual(list(rows[0]), expected)
        self.assertEqual(rows[0]["timestamp"], "2004-03-10 18:00:00")
        self.assertEqual(float(rows[0]["CO(GT)"]), 2.5)

    def test_clean_csv_missing_and_invalid_flags(self):
        path = self.output / "cleaned.csv"
        write_clean_csv(self.cleaned, self.flags, path)
        rows = self.read_csv(path)
        # Sentinel -200 is missing, not an out-of-range flag.
        self.assertEqual(rows[2]["CO(GT)"], "")
        self.assertEqual(rows[2]["CO(GT)_flag"], "0")
        # RH = 150 is invalid, so it is blank and flagged.
        self.assertEqual(rows[4]["RH"], "")
        self.assertEqual(rows[4]["RH_flag"], "1")
        self.assertEqual(self.cleaned.raw["RH"][4], 150.0)

    def test_daily_summary_manual_mean(self):
        path = self.output / "daily.csv"
        write_period_summary(self.cleaned, ["CO(GT)"], "D", path)
        rows = self.read_csv(path)
        # March 10: (2.5 + 2)/2 = 2.25; March 11: (1.5 + 1)/2 = 1.25.
        self.assertEqual([r["period"] for r in rows], ["2004-03-10", "2004-03-11"])
        self.assertEqual([float(r["CO(GT)"]) for r in rows], [2.25, 1.25])

    def test_monthly_summary_manual_mean(self):
        path = self.output / "monthly.csv"
        write_period_summary(self.cleaned, ["CO(GT)"], "M", path)
        rows = self.read_csv(path)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["period"], "2004-03")
        self.assertAlmostEqual(float(rows[0]["CO(GT)"]), 1.75)

    def test_hourly_summary_missing_group(self):
        path = self.output / "hourly.csv"
        write_period_summary(self.cleaned, ["CO(GT)"], "h", path)
        rows = {int(row["period"]): row["CO(GT)"] for row in self.read_csv(path)}
        self.assertEqual(set(rows), {0, 1, 18, 19, 20})
        self.assertEqual(float(rows[18]), 2.5)
        self.assertEqual(float(rows[0]), 1.5)
        self.assertEqual(rows[20], "")

    def test_quality_report_counts(self):
        path = self.output / "quality_report.md"
        write_quality_report(self.summary, self.stats, path)
        text = path.read_text(encoding="utf-8")
        # 5 rows x 13 variables = 65 cells; 6 sentinels + 1 invalid = 7 missing.
        # 58/65 * 100 = 89.23% complete.
        self.assertIn("Parsed records (whole file): 5", text)
        self.assertIn("Empty rows skipped: 2", text)
        self.assertIn("| Total | 65 | 6 | 0 | 1 | 58 | 7 | 89.23 |", text)
        self.assertIn("Missing before cleaning (sentinel + blank): 6", text)
        self.assertIn("Additional invalid values removed: 1", text)
        self.assertIn("Missing after cleaning: 7", text)

    def test_quality_report_statistics_and_correlations(self):
        path = self.output / "quality_report.md"
        basic = {"CO(GT)": basic_stats(self.cleaned.column("CO(GT)"))}
        r, n = correlation(self.cleaned.column("PT08.S1(CO)"), self.cleaned.column("CO(GT)"))
        correlations = [("PT08.S1(CO)", "CO(GT)", r, n), ("X", "Y", float("nan"), 0)]
        write_quality_report(self.summary, self.stats, path, basic, correlations)
        text = path.read_text(encoding="utf-8")
        self.assertIn("| CO(GT) | 4 | 1.750 |", text)
        self.assertIn(f"| PT08.S1(CO) | CO(GT) | {r:.3f} | 4 |", text)
        self.assertIn("| X | Y | N/A | 0 |", text)


if __name__ == "__main__":
    unittest.main()
