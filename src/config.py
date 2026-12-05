"""Cấu hình chung của project.

Mọi thông số về định dạng file, giá trị thiếu, ngưỡng hợp lệ, khoảng ngày và
danh sách biến đều đặt ở đây để cả nhóm chỉnh ở MỘT chỗ.
"""
from pathlib import Path

# ---------------------------------------------------------------------------
# Đường dẫn
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent.parent
RAW_CSV = ROOT / "data" / "raw" / "AirQualityUCI.csv"
OUTPUT_DIR = ROOT / "output"

# ---------------------------------------------------------------------------
# Định dạng file CSV chính thức của UCI (đã xác nhận với file gốc)
# ---------------------------------------------------------------------------
DELIMITER = ";"          # phân cách cột là dấu chấm phẩy
DECIMAL_SEPARATOR = ","  # số thập phân dùng dấu phẩy: "2,6" = 2.6
DATE_FORMAT = "%d/%m/%Y"  # 10/03/2004 = ngày 10 tháng 3
TIME_FORMAT = "%H.%M.%S"  # 18.00.00
MISSING_SENTINEL = -200.0  # UCI ghi giá trị thiếu là -200
FILE_ENCODING = "latin-1"

# 13 cột số theo đúng thứ tự trong file (sau Date và Time)
NUMERIC_COLUMNS = [
    "CO(GT)",         # CO chuẩn, mg/m^3
    "PT08.S1(CO)",    # phản hồi cảm biến (nhắm CO)
    "NMHC(GT)",       # NMHC chuẩn, microg/m^3
    "C6H6(GT)",       # Benzen chuẩn, microg/m^3
    "PT08.S2(NMHC)",  # phản hồi cảm biến (nhắm NMHC)
    "NOx(GT)",        # NOx chuẩn, ppb
    "PT08.S3(NOx)",   # phản hồi cảm biến (nhắm NOx)
    "NO2(GT)",        # NO2 chuẩn, microg/m^3
    "PT08.S4(NO2)",   # phản hồi cảm biến (nhắm NO2)
    "PT08.S5(O3)",    # phản hồi cảm biến (nhắm O3)
    "T",              # nhiệt độ, °C
    "RH",             # độ ẩm tương đối, %
    "AH",             # độ ẩm tuyệt đối
]

UNITS = {
    "CO(GT)": "mg/m^3",
    "NMHC(GT)": "microg/m^3",
    "C6H6(GT)": "microg/m^3",
    "NOx(GT)": "ppb",
    "NO2(GT)": "microg/m^3",
    "T": "°C",
    "RH": "%",
    "AH": "",
}

# ---------------------------------------------------------------------------
# Luật kiểm tra giá trị bất khả thi: (min, max), cho phép bằng biên.
# Giá trị ngoài khoảng chỉ bị ĐÁNH DẤU, file gốc không bị sửa.
# TODO (cả nhóm): xem lại các ngưỡng này với dữ liệu thật và ghi lý do vào README.
# ---------------------------------------------------------------------------
VALID_RANGES = {
    "CO(GT)": (0.0, 50.0),        # nồng độ không thể âm
    "NMHC(GT)": (0.0, 2000.0),
    "C6H6(GT)": (0.0, 100.0),
    "NOx(GT)": (0.0, 5000.0),
    "NO2(GT)": (0.0, 1000.0),
    "PT08.S1(CO)": (0.0, 3000.0),   # phản hồi cảm biến luôn dương
    "PT08.S2(NMHC)": (0.0, 3000.0),
    "PT08.S3(NOx)": (0.0, 3000.0),
    "PT08.S4(NO2)": (0.0, 3000.0),
    "PT08.S5(O3)": (0.0, 3000.0),
    "T": (-20.0, 50.0),           # khí hậu Ý
    "RH": (0.0, 100.0),           # độ ẩm tương đối theo định nghĩa 0–100 %
    "AH": (0.0, 5.0),
}

# ---------------------------------------------------------------------------
# Lựa chọn cho báo cáo (đề yêu cầu cấu hình được)
# ---------------------------------------------------------------------------
START_DATE = None  # ví dụ "2004-04-01"; None = từ đầu file
END_DATE = None    # ví dụ "2004-06-30"; None = đến cuối file (tính cả ngày này)
SELECTED_VARIABLES = ["CO(GT)", "NO2(GT)", "C6H6(GT)"]

# Cặp (cảm biến, nồng độ chuẩn) dùng để so sánh và tính tương quan
SENSOR_REFERENCE_PAIRS = [
    ("PT08.S1(CO)", "CO(GT)"),
    ("PT08.S2(NMHC)", "C6H6(GT)"),
    ("PT08.S4(NO2)", "NO2(GT)"),
]
