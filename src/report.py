"""Xuất CSV sạch, bảng trung bình theo kỳ và báo cáo chất lượng dữ liệu."""
import csv
from pathlib import Path

import numpy as np

from src import config
from src.analysis import resample


def write_clean_csv(dataset, flags, out_path):
    """Ghi dữ liệu sau khi làm sạch. Mỗi cột đo có một cột cờ tương ứng."""
    column_names = dataset.column_names
    flag_names = []
    for name in column_names:
        flag_names.append(name + "_flag")

    with open(out_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["timestamp"] + column_names + flag_names)

        for row_index in range(len(dataset)):
            timestamp = dataset.timestamps[row_index]
            row = [str(timestamp).replace("T", " ")]

            for name in column_names:
                value = dataset.column(name)[row_index]
                if np.isnan(value):
                    row.append("")
                else:
                    row.append(f"{value:g}")

            # Cả -200 và giá trị ngoài khoảng đều để trống.
            # Chỉ giá trị ngoài khoảng có cờ bằng 1.
            for name in column_names:
                row.append(int(flags[name][row_index]))

            writer.writerow(row)


def write_period_summary(dataset, variables, period, out_path):
    """Ghi trung bình theo giờ trong ngày (h), ngày (D) hoặc tháng (M)."""
    # Các biến cùng dùng một dãy thời gian nên có chung nhãn kỳ.
    period_labels = []
    averages = {}
    for name in variables:
        period_labels, values = resample(dataset, name, period)
        averages[name] = values

    with open(out_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["period"] + list(variables))

        for period_index, label in enumerate(period_labels):
            row = [str(label)]
            for name in variables:
                average = averages[name][period_index]
                if np.isnan(average):
                    row.append("")  # Kỳ này không có số đo hợp lệ của biến này.
                else:
                    row.append(f"{average:.3f}")

            writer.writerow(row)


def write_quality_report(summary_rows, stats, out_path, basic=None, correlations=None):
    """Ghi báo cáo Markdown từ kết quả đọc file, làm sạch và phân tích."""
    # stats đếm dòng của cả file. summary_rows chỉ tính trong khoảng ngày đã chọn.
    # Mỗi cột đo có cùng số dòng nên chỉ cần lấy tổng của cột đầu tiên.
    selected_records = 0
    if summary_rows:
        selected_records = summary_rows[0]["total"]

    report_path = Path(out_path)
    with report_path.open("w", encoding="utf-8") as report:
        _write_dataset_info(report, stats, selected_records)
        _write_cleaning_rules(report)
        _write_before_after(report, summary_rows)
        _write_statistics(report, basic or {})
        _write_correlations(report, correlations or [])
        _write_output_files(report, report_path.parent)

        report.write("## 7. Validation\n\n")
        report.write("See the unit tests in `tests/` for manual calculation checks.\n")


def _write_dataset_info(report, stats, selected_records):
    start_date = config.START_DATE or "Beginning of dataset"
    end_date = config.END_DATE or "End of dataset"

    report.write(
        "# Air Quality Data Quality Report\n\n"
        "## 1. Dataset and scope\n\n"
        "Source: UCI Air Quality (DOI: 10.24432/C59K5F).\n\n"
        f"- Input rows (excluding header): {stats.lines_read}\n"
        f"- Parsed records (whole file): {stats.rows_parsed}\n"
        f"- Empty rows skipped: {stats.empty_rows_skipped}\n"
        f"- Malformed rows skipped: {len(stats.bad_rows)}\n"
        f"- Records in selected date range: {selected_records}\n"
        f"- Requested start date: {start_date}\n"
        f"- Requested end date: {end_date}\n\n"
    )


def _write_cleaning_rules(report):
    sentinel = config.MISSING_SENTINEL
    report.write(
        "## 2. Cleaning rules\n\n"
        "- Source delimiter: semicolon; decimal separator: comma.\n"
        f"- Sentinel {sentinel:g} and blank cells are treated as missing (NaN).\n"
        "- Values outside the configured inclusive ranges are flagged and replaced with NaN.\n"
        "- The raw input is preserved; no missing values are imputed.\n"
        "- The ranges below are project screening thresholds, not verified instrument limits.\n\n"
    )

    report.write("| Variable | Minimum | Maximum |\n")
    report.write("|---|---:|---:|\n")
    for name, (minimum, maximum) in config.VALID_RANGES.items():
        report.write(f"| {name} | {minimum:g} | {maximum:g} |\n")
    report.write("\n")


def _write_before_after(report, summary_rows):
    """Mỗi dòng của bảng mô tả một cột đo. Dòng cuối cộng tất cả các cột."""
    report.write(
        "## 3. Before and after cleaning\n\n"
        "Counts cover measurement cells in the selected date range.\n\n"
        "| Variable | Total | Sentinel | Blank | Invalid | Valid after | Missing after | Complete (%) |\n"
        "|---|---:|---:|---:|---:|---:|---:|---:|\n"
    )

    total_cells = 0
    total_sentinel = 0
    total_blank = 0
    total_invalid = 0
    total_valid = 0

    for row in summary_rows:
        missing_before = row["sentinel"] + row["blank"]
        missing_after = missing_before + row["invalid"]
        report.write(
            f"| {row['column']} | {row['total']} | {row['sentinel']} | {row['blank']} "
            f"| {row['invalid']} | {row['valid']} | {missing_after} "
            f"| {row['completeness_pct']:.2f} |\n"
        )

        total_cells += row["total"]
        total_sentinel += row["sentinel"]
        total_blank += row["blank"]
        total_invalid += row["invalid"]
        total_valid += row["valid"]

    total_missing_before = total_sentinel + total_blank
    total_missing_after = total_missing_before + total_invalid
    completeness = 0.0
    if total_cells > 0:
        completeness = 100 * total_valid / total_cells

    report.write(
        f"| Total | {total_cells} | {total_sentinel} | {total_blank} | {total_invalid} "
        f"| {total_valid} | {total_missing_after} | {completeness:.2f} |\n\n"
    )
    report.write(
        f"- Missing before cleaning (sentinel + blank): {total_missing_before}\n"
        f"- Additional invalid values removed: {total_invalid}\n"
        f"- Missing after cleaning: {total_missing_after}\n"
        f"- Valid after cleaning: {total_valid}\n\n"
    )


def _format_number(value):
    """Hiển thị N/A khi không tính được thống kê hoặc hệ số tương quan."""
    if not np.isfinite(value):
        return "N/A"
    return f"{value:.3f}"


def _write_statistics(report, basic):
    report.write(
        "## 4. Descriptive statistics\n\n"
        "Standard deviation uses ddof=0; missing observations are excluded.\n\n"
        "| Variable | Count | Mean | Std | Min | Max |\n"
        "|---|---:|---:|---:|---:|---:|\n"
    )

    for name, values in basic.items():
        mean = _format_number(values["mean"])
        standard_deviation = _format_number(values["std"])
        minimum = _format_number(values["min"])
        maximum = _format_number(values["max"])
        report.write(
            f"| {name} | {values['count']} | {mean} | {standard_deviation} "
            f"| {minimum} | {maximum} |\n"
        )
    report.write("\n")


def _write_correlations(report, correlations):
    report.write(
        "## 5. Pearson correlation\n\n"
        "Only paired non-missing values are used. N/A means correlation is undefined.\n\n"
        "| Sensor | Reference | r | Pairs |\n"
        "|---|---|---:|---:|\n"
    )

    has_cross_comparison = False
    for sensor, reference, coefficient, pair_count in correlations:
        report.write(f"| {sensor} | {reference} | {_format_number(coefficient)} | {pair_count} |\n")
        if sensor == "PT08.S2(NMHC)" and reference == "C6H6(GT)":
            has_cross_comparison = True

    if has_cross_comparison:
        report.write("\nPT08.S2 vs C6H6 is a cross-variable comparison, not a direct NMHC reference.\n")
    report.write("\n")


def _write_output_files(report, folder):
    """Chỉ tạo liên kết đến các file đã có trong thư mục kết quả."""
    report.write("## 6. Output files\n\n")
    csv_files = [
        "cleaned.csv",
        "summary_hourly_profile.csv",
        "summary_daily.csv",
        "summary_monthly.csv",
    ]
    for filename in csv_files:
        if (folder / filename).is_file():
            report.write(f"- [{filename}]({filename})\n")

    for plot in sorted(folder.glob("plot_*.png")):
        report.write(f"- [{plot.name}]({plot.name})\n")
    report.write("\n")
