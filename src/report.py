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


def write_quality_report(summary_rows, stats, out_path):
    """Ghi báo cáo chất lượng: thông tin đọc file + bảng missing_summary.

    stats là ParseStats từ src/parser.py.
    """
    # TODO: Người 3
    raise NotImplementedError
