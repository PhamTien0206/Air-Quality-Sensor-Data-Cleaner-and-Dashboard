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
    """Ghi báo cáo chất lượng (gợi ý định dạng Markdown, output/quality_report.md).

    summary_rows: list dict từ cleaning.missing_summary -> bảng trước/sau cho
                  từng cột (sentinel = số -200, invalid = ngoài khoảng, valid...)
    stats:        ParseStats từ src/parser.py (số dòng đọc, dòng rỗng, dòng lỗi)
    basic:        dict biến -> dict từ analysis.basic_stats (count, mean, std...)
    correlations: list (cảm_biến, nồng_độ_chuẩn, r, số_cặp)

    Nên có: khoảng thời gian dữ liệu, luật làm sạch đã áp dụng, bảng trước/sau
    (tổng số ô bị coi là thiếu/không hợp lệ), bảng thống kê, bảng tương quan,
    danh sách file biểu đồ trong output/.
    """
    # TODO: Người 3
    raise NotImplementedError
