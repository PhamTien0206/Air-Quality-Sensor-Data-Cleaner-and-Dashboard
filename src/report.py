"""Xuất kết quả.  — PHẦN CỦA NGƯỜI 3

Đề yêu cầu:
  * file CSV đã làm sạch (output/cleaned.csv)
  * báo cáo chất lượng dữ liệu (output/quality_report.md hoặc .txt)
  * bảng trước/sau: bao nhiêu giá trị bị coi là thiếu hoặc không hợp lệ
"""
import csv

import numpy as np


def write_clean_csv(dataset, flags, out_path):
    """Ghi CSV sạch: dấu phẩy phân cách, dấu chấm thập phân, ô trống = thiếu.

    Thêm cột <tên>_flag (1 = bị đánh dấu ngoài khoảng) để không mất thông tin.
    Ví dụ khung đã chạy được; Người 3 có thể chỉnh định dạng.
    """
    names = dataset.column_names
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["timestamp"] + names + [f"{n}_flag" for n in names])
        for i, ts in enumerate(dataset.timestamps):
            vals = dataset.columns
            row = [str(ts).replace("T", " ")]
            row += ["" if np.isnan(vals[n][i]) else f"{vals[n][i]:g}" for n in names]
            row += [int(flags[n][i]) for n in names]
            w.writerow(row)


def write_period_summary(dataset, variables, period, out_path):
    """Ghi bảng trung bình theo kỳ ("h" giờ trong ngày, "D" ngày, "M" tháng).

    Mỗi dòng là một kỳ, mỗi cột là một biến. Ô trống = kỳ đó mất hết dữ liệu.
    """
    from src.analysis import resample

    labels, table = None, {}
    for name in variables:
        labels, table[name] = resample(dataset, name, period)
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["period"] + list(variables))
        for i, label in enumerate(labels):
            row = [str(label)]
            row += ["" if np.isnan(table[n][i]) else f"{table[n][i]:.3f}" for n in variables]
            w.writerow(row)


def write_quality_report(summary_rows, stats, out_path, basic=None, correlations=None):
    """Write the data quality report using the current group configuration."""
    from pathlib import Path
    from src import config

    total = sum(row["total"] for row in summary_rows)
    sentinel = sum(row["sentinel"] for row in summary_rows)
    blank = sum(row["blank"] for row in summary_rows)
    invalid = sum(row["invalid"] for row in summary_rows)
    valid = sum(row["valid"] for row in summary_rows)
    completeness = 100 * valid / total if total else 0
    records = summary_rows[0]["total"] if summary_rows else 0

    def fmt(value):
        return f"{value:.3f}" if np.isfinite(value) else "N/A"

    lines = [
        "# Air Quality Data Quality Report", "",
        "## 1. Dataset and scope", "",
        "Source: UCI Air Quality (DOI: 10.24432/C59K5F).", "",
        f"- Input rows (excluding header): {stats.lines_read}",
        f"- Parsed records (whole file): {stats.rows_parsed}",
        f"- Empty rows skipped: {stats.empty_rows_skipped}",
        f"- Malformed rows skipped: {len(stats.bad_rows)}",
        f"- Records in selected date range: {records}",
        f"- Requested start date: {config.START_DATE or 'Beginning of dataset'}",
        f"- Requested end date: {config.END_DATE or 'End of dataset'}",
        "", "## 2. Cleaning rules", "",
        "- Source delimiter: semicolon; decimal separator: comma.",
        f"- Sentinel {config.MISSING_SENTINEL:g} and blank cells are treated as missing (NaN).",
        "- Values outside the configured inclusive ranges are flagged and replaced with NaN.",
        "- The raw input is preserved; no missing values are imputed.",
        "- The ranges below are project screening thresholds, not verified instrument limits.",
        "", "| Variable | Minimum | Maximum |", "|---|---:|---:|",
    ]
    for name, (lo, hi) in config.VALID_RANGES.items():
        lines.append(f"| {name} | {lo:g} | {hi:g} |")

    lines += ["", "## 3. Before and after cleaning", "",
              "Counts cover measurement cells in the selected date range.", "",
              "| Variable | Total | Sentinel | Blank | Invalid | Valid after | Missing after | Complete (%) |",
              "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for row in summary_rows:
        missing = row["sentinel"] + row["blank"] + row["invalid"]
        lines.append(f"| {row['column']} | {row['total']} | {row['sentinel']} | "
                     f"{row['blank']} | {row['invalid']} | {row['valid']} | "
                     f"{missing} | {row['completeness_pct']:.2f} |")
    lines += [f"| Total | {total} | {sentinel} | {blank} | {invalid} | {valid} | {total-valid} | {completeness:.2f} |",
              "", f"- Missing before cleaning (sentinel + blank): {sentinel + blank}",
              f"- Additional invalid values removed: {invalid}",
              f"- Missing after cleaning: {total-valid}",
              f"- Valid after cleaning: {valid}",
              "", "## 4. Descriptive statistics", "",
              "Standard deviation uses ddof=0; missing observations are excluded.", "",
              "| Variable | Count | Mean | Std | Min | Max |", "|---|---:|---:|---:|---:|---:|"]
    for name, values in (basic or {}).items():
        lines.append(f"| {name} | {values['count']} | " +
                     " | ".join(fmt(values[key]) for key in ("mean", "std", "min", "max")) + " |")
    lines += ["", "## 5. Pearson correlation", "",
              "Only paired non-missing values are used. N/A means correlation is undefined.", "",
              "| Sensor | Reference | r | Pairs |", "|---|---|---:|---:|"]
    for sensor, reference, r, n in correlations or []:
        lines.append(f"| {sensor} | {reference} | {fmt(r)} | {n} |")
    if any(s == "PT08.S2(NMHC)" and ref == "C6H6(GT)" for s, ref, _, _ in (correlations or [])):
        lines += ["", "PT08.S2 vs C6H6 is a cross-variable comparison, not a direct NMHC reference."]
    lines += ["", "## 6. Output files", ""]
    folder = Path(out_path).parent
    for filename in ("cleaned.csv", "summary_hourly_profile.csv", "summary_daily.csv", "summary_monthly.csv"):
        if (folder / filename).is_file():
            lines.append(f"- [{filename}]({filename})")
    for plot in sorted(folder.glob("plot_*.png")):
        lines.append(f"- [{plot.name}]({plot.name})")
    lines += ["", "## 7. Validation", "", "See the unit tests in `tests/` for manual calculation checks.", ""]
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
