"""Vẽ biểu đồ bằng Matplotlib.  — PHẦN CỦA NGƯỜI 2

Đề yêu cầu ít nhất 4 biểu đồ, lưu vào thư mục output/. Gợi ý:
  1. plot_missing_bar      – tỷ lệ thiếu/không hợp lệ của từng cột
  2. plot_time_series      – chuỗi thời gian theo ngày của các biến đã chọn
  3. plot_sensor_vs_ref    – tán xạ cảm biến vs nồng độ chuẩn (ghi r lên hình)
  4. plot_hourly_profile   – trung bình theo giờ trong ngày (0–23)
"""
import matplotlib
import numpy as np

from src import config
from src.analysis import resample

matplotlib.use("Agg")  # vẽ ra file, không cần mở cửa sổ
import matplotlib.pyplot as plt  # noqa: E402


def plot_missing_bar(summary_rows, out_path):
    columns = [row["column"] for row in summary_rows]#Tạo danh sách tên cột và tỷ lệ thiếu

    missing_pct = [
        100 - row["completeness_pct"]
          for row in summary_rows
    ]

    fig, ax = plt.subplots(figsize=(10, 5))

    ax.bar(columns, missing_pct)

    ax.set_title("Missing Data Percentage")
    ax.set_xlabel("Columns")
    ax.set_ylabel("Missing (%)")

    plt.xticks(rotation=45)
    fig.tight_layout()

    fig.savefig(out_path)
    plt.close(fig)


def plot_time_series(dataset, variables, out_path):
    """Trung bình theo NGÀY, mỗi biến một khung riêng vì đơn vị khác nhau."""
    fig, axes = plt.subplots(len(variables), 1, figsize=(12, 3 * len(variables)),
                             sharex=True, squeeze=False)

    for ax, variable in zip(axes[:, 0], variables):
        days, daily_mean = resample(dataset, variable, "D")
        ax.plot(days.astype("datetime64[D]").astype(object), daily_mean, linewidth=1)
        unit = config.UNITS.get(variable, "")
        ax.set_ylabel(f"{variable}\n({unit})" if unit else variable)
        ax.grid(alpha=0.3)

    axes[0, 0].set_title("Daily mean over time (gaps = missing days)")
    axes[-1, 0].set_xlabel("Date")

    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


def plot_sensor_vs_ref(dataset, sensor, reference, out_path):
    sensor_values = dataset.column(sensor)
    reference_values = dataset.column(reference)

    # Chỉ lấy những cặp dữ liệu không bị thiếu
    mask = np.isfinite(sensor_values) & np.isfinite(reference_values)

    x = reference_values[mask]
    y = sensor_values[mask]

    fig, ax = plt.subplots(figsize=(8, 6))

    # Vẽ biểu đồ phân tán
    ax.scatter(x, y, alpha=0.6)

    # Tính hệ số tương quan Pearson
    if len(x) >= 2 and np.std(x) != 0 and np.std(y) != 0:
        r = np.corrcoef(x, y)[0, 1]
        correlation_text = f"Correlation (r) = {r:.3f}"
    else:
        correlation_text = "Correlation (r) = N/A"

    ax.set_title(f"{sensor} vs {reference}\n{correlation_text}")
    ax.set_xlabel(reference)
    ax.set_ylabel(sensor)

    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


def plot_hourly_profile(dataset, variables, out_path):
    # Lấy giờ trong ngày từ timestamps (0-23)
    timestamps = np.asarray(dataset.timestamps)
    hours = timestamps.astype("datetime64[h]").astype(int) % 24

    # Mỗi biến một khung riêng vì đơn vị khác nhau (CO mg/m^3, NO2 microg/m^3...)
    fig, axes = plt.subplots(len(variables), 1, figsize=(12, 2.8 * len(variables)),
                             sharex=True, squeeze=False)

    for ax, variable in zip(axes[:, 0], variables):
        values = dataset.column(variable)

        hourly_avg = []

        # Tính trung bình cho từng giờ
        for hour in range(24):
            mask = (hours == hour) & np.isfinite(values)

            if np.any(mask):
                avg = np.mean(values[mask])
            else:
                avg = np.nan

            hourly_avg.append(avg)

        # Vẽ biểu đồ
        ax.plot(range(24), hourly_avg, marker="o")
        unit = config.UNITS.get(variable, "")
        ax.set_ylabel(f"{variable}\n({unit})" if unit else variable)
        ax.grid(alpha=0.3)

    axes[0, 0].set_title("Average value by hour of day")
    axes[-1, 0].set_xlabel("Hour of Day")
    axes[-1, 0].set_xticks(range(24))

    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)
