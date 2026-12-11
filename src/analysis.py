"""Phân tích thống kê bằng NumPy.  — PHẦN CỦA NGƯỜI 2

Đầu vào luôn là `Dataset` (xem src/records.py). Nhớ dùng các hàm bỏ qua NaN:
np.nanmean, np.nanmin, np.nanmax, np.nanstd...
"""
import numpy as np


def basic_stats(values):
    """Trả về dict: count (không tính NaN), mean, std, min, max."""
    arr = np.asarray(values, dtype=float) #Chuyển dữ liệu thành NumPy array
    count = int(np.count_nonzero(~np.isnan(arr)))#Đếm dữ liệu không bị thiếu  
    mean = float(np.nanmean(arr))#Tính giá trị trung bình bỏ qua NaN
    std = float(np.nanstd(arr))#Tính độ lệch chuẩn bỏ qua NaN
    min_val = float(np.nanmin(arr))#Tính giá trị nhỏ nhất bỏ qua NaN
    max_val = float(np.nanmax(arr))#Tính giá trị lớn nhất bỏ qua NaN

    return {
        "count": count,
        "mean": mean,
        "std": std,
        "min": min_val,
        "max": max_val
    }

def resample(dataset, column, period="D"): #Lấy dữ liệu, Phân nhóm thời gian, tính trung bình
    """Tổng hợp trung bình theo kỳ: "h" = giờ trong ngày (0–23),
    "D" = theo ngày, "M" = theo tháng.

    Gợi ý: dataset.timestamps.astype("datetime64[D]") để gom theo ngày,
    .astype("datetime64[M]") để gom theo tháng.
    Trả về (nhãn_kỳ, giá_trị_trung_bình).
    """
    timestamps = dataset.timestamps #lưu thời gian đo.
    values = dataset.column(column) #lưu các giá trị cần tính trung bình.
    if period == "h": 
        labels = timestamps.astype("datetime64[h]").astype(int) % 24
    elif period == "D":
        labels = timestamps.astype("datetime64[D]")
    elif period == "M":
        labels = timestamps.astype("datetime64[M]")
    else:
        raise ValueError("period phải là 'h', 'D' hoặc 'M'") #những nhãn nhóm
    unique_labels = np.unique(labels)#Tìm các nhóm thời gian
      
    averages = []#Tạo danh sách lưu kết quả
    
    for label in unique_labels:#thêm vòng lặp
        group = values[labels == label]
        group = group[~np.isnan(group)]
        # Kỳ mất hết dữ liệu -> NaN (tránh cảnh báo "Mean of empty slice")
        averages.append(float(np.mean(group)) if group.size else np.nan)
    return unique_labels, np.array(averages)


def correlation(x, y): #Tính hệ số tương quan Pearson giữa hai biến.
    """Hệ số tương quan Pearson giữa cảm biến và nồng độ chuẩn.

    Chỉ dùng những giờ mà CẢ HAI giá trị đều không phải NaN, rồi np.corrcoef.
    Trả về (r, số_cặp_dùng_để_tính).
    """
    #chuyển dữ liệu đầu vào thành NumPy array.
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    #điều kiện lọc dữ liệu không bị thiếu.
    mask = ~np.isnan(x) & ~np.isnan(y)
    #lọc dữ liệu
    x_valid = x[mask]
    y_valid = y[mask]
    n_pairs = len(x_valid)
    if n_pairs < 2:
        return float("nan"), n_pairs #ít nhất 2 cặp dữ liệu hợp lệ
    r = float(np.corrcoef(x_valid, y_valid)[0, 1]) #Tính hệ số tương quan Pearson

    return r, n_pairs