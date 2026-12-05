"""Phân tích thống kê bằng NumPy.  — PHẦN CỦA NGƯỜI 2

Đầu vào luôn là `Dataset` (xem src/records.py). Nhớ dùng các hàm bỏ qua NaN:
np.nanmean, np.nanmin, np.nanmax, np.nanstd...
"""
import numpy as np


def basic_stats(values):
    """Trả về dict: count (không tính NaN), mean, std, min, max."""
    # TODO: Người 2
    raise NotImplementedError


def resample(dataset, column, period="D"):
    """Tổng hợp trung bình theo kỳ: "h" = giờ trong ngày (0–23),
    "D" = theo ngày, "M" = theo tháng.

    Gợi ý: dataset.timestamps.astype("datetime64[D]") để gom theo ngày,
    .astype("datetime64[M]") để gom theo tháng.
    Trả về (nhãn_kỳ, giá_trị_trung_bình).
    """
    # TODO: Người 2
    raise NotImplementedError


def correlation(x, y):
    """Hệ số tương quan Pearson giữa cảm biến và nồng độ chuẩn.

    Chỉ dùng những giờ mà CẢ HAI giá trị đều không phải NaN, rồi np.corrcoef.
    Trả về (r, số_cặp_dùng_để_tính).
    """
    # TODO: Người 2
    raise NotImplementedError
