"""Cấu trúc dữ liệu chung của cả nhóm.

Mọi module (cleaning, analysis, plots, report) đều nhận và trả về `Dataset`.
Đừng đổi tên thuộc tính khi chưa báo cả nhóm.
"""
from dataclasses import dataclass
from datetime import datetime

import numpy as np


@dataclass
class SensorRecord:
    """Một dòng đo theo giờ. Giá trị thiếu là float('nan')."""

    timestamp: datetime
    values: dict


class Dataset:
    """Toàn bộ dữ liệu dạng cột.

    Thuộc tính:
        timestamps: mảng numpy datetime64[s], mỗi phần tử là một giờ đo.
        columns:    dict tên cột -> mảng float, giá trị thiếu là NaN.
        raw:        dict tên cột -> mảng float ĐÚNG như trong file (còn -200),
                    giữ lại để so sánh trước/sau và không làm mất dữ liệu gốc.
    """

    def __init__(self, timestamps, columns, raw=None):
        self.timestamps = np.asarray(timestamps, dtype="datetime64[s]")
        self.columns = {k: np.asarray(v, dtype=float) for k, v in columns.items()}
        if raw is None:
            raw = {k: v.copy() for k, v in self.columns.items()}
        self.raw = {k: np.asarray(v, dtype=float) for k, v in raw.items()}
        for name, arr in self.columns.items():
            if len(arr) != len(self.timestamps):
                raise ValueError(f"Cột {name} có {len(arr)} giá trị, cần {len(self.timestamps)}")

    def __len__(self):
        return len(self.timestamps)

    @property
    def column_names(self):
        return list(self.columns.keys())

    def column(self, name):
        """Trả về mảng giá trị đã xử lý (NaN = thiếu) của một cột."""
        return self.columns[name]

    def select(self, start=None, end=None, variables=None):
        """Lọc theo khoảng ngày [start, end] (tính cả ngày end) và danh sách biến.

        start, end: chuỗi "YYYY-MM-DD" hoặc None.
        """
        mask = np.ones(len(self), dtype=bool)
        if start is not None:
            mask &= self.timestamps >= np.datetime64(start, "s")
        if end is not None:
            mask &= self.timestamps < np.datetime64(end, "D") + np.timedelta64(1, "D")
        names = variables if variables is not None else self.column_names
        return Dataset(
            self.timestamps[mask],
            {n: self.columns[n][mask] for n in names},
            {n: self.raw[n][mask] for n in names},
        )

    def records(self):
        """Duyệt từng dòng dưới dạng SensorRecord (tiện khi in hoặc kiểm tra tay)."""
        for i, ts in enumerate(self.timestamps):
            yield SensorRecord(
                timestamp=ts.astype(datetime),
                values={n: float(self.columns[n][i]) for n in self.columns},
            )
