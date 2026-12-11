"""Kiểm tra giá trị bất khả thi và tóm tắt dữ liệu thiếu.

Nguyên tắc: KHÔNG sửa file gốc và KHÔNG xoá `dataset.raw`.
Giá trị sai chỉ bị đánh dấu (flag) và thay bằng NaN trong bản đã làm sạch.
"""
import numpy as np

from src import config
from src.records import Dataset
    

def flag_out_of_range(dataset, ranges=None):
    """Trả về dict cột -> mảng bool, True nếu giá trị nằm ngoài khoảng hợp lệ.

    Giá trị thiếu (NaN) không bị tính là sai.
    """
    ranges = ranges or config.VALID_RANGES
    flags = {}
    for name in dataset.column_names:
        values = dataset.column(name)
        if name not in ranges:
            flags[name] = np.zeros(len(values), dtype=bool)
            continue
        lo, hi = ranges[name]
        with np.errstate(invalid="ignore"):
            flags[name] = ~np.isnan(values) & ((values < lo) | (values > hi))
    return flags


def apply_flags(dataset, flags):
    """Tạo Dataset mới: giá trị bị flag -> NaN. `raw` giữ nguyên."""
    cleaned = {
        name: np.where(flags[name], np.nan, dataset.column(name))
        for name in dataset.column_names
    }
    return Dataset(dataset.timestamps, cleaned, dataset.raw)


def missing_summary(dataset, flags=None):
    """Bảng tóm tắt độ đầy đủ cho từng cột.

    Trả về list dict, mỗi dict gồm:
      column, total, sentinel (-200), blank, invalid (ngoài khoảng),
      valid, completeness_pct
    """
    rows = []
    n = len(dataset)
    for name in dataset.column_names:
        raw = dataset.raw[name]
        sentinel = int(np.sum(raw == config.MISSING_SENTINEL))
        blank = int(np.sum(np.isnan(raw)))
        invalid = int(flags[name].sum()) if flags else 0
        valid = n - sentinel - blank - invalid
        rows.append({
            "column": name,
            "total": n,
            "sentinel": sentinel,
            "blank": blank,
            "invalid": invalid,
            "valid": valid,
            "completeness_pct": round(100.0 * valid / n, 2) if n else 0.0,
        })
    return rows
