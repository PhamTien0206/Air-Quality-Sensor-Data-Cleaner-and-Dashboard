"""Vẽ biểu đồ bằng Matplotlib.  — PHẦN CỦA NGƯỜI 2

Đề yêu cầu ít nhất 4 biểu đồ, lưu vào thư mục output/. Gợi ý:
  1. plot_missing_bar      – tỷ lệ thiếu/không hợp lệ của từng cột
  2. plot_time_series      – chuỗi thời gian theo ngày của các biến đã chọn
  3. plot_sensor_vs_ref    – tán xạ cảm biến vs nồng độ chuẩn (ghi r lên hình)
  4. plot_hourly_profile   – trung bình theo giờ trong ngày (0–23)
"""
import matplotlib

matplotlib.use("Agg")  # vẽ ra file, không cần mở cửa sổ
import matplotlib.pyplot as plt  # noqa: E402


def plot_missing_bar(summary_rows, out_path):
    # TODO: Người 2
    raise NotImplementedError


def plot_time_series(dataset, variables, out_path):
    # TODO: Người 2
    raise NotImplementedError


def plot_sensor_vs_ref(dataset, sensor, reference, out_path):
    # TODO: Người 2
    raise NotImplementedError


def plot_hourly_profile(dataset, variables, out_path):
    # TODO: Người 2
    raise NotImplementedError
