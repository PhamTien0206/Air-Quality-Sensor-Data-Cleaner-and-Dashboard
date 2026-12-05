# Air-Quality-Sensor-Data-Cleaner-and-Dashboard

Create an offline pipeline that imports real sensor measurements, handles missing/sentinel values and produces an interpretable environmental dashboard. The difficulty is in understanding the source format and documenting cleaning rules, not in advanced algorithms.

## Cài đặt

Yêu cầu Python 3.11 trở lên.

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Tải dataset tại https://archive.ics.uci.edu/dataset/360/air+quality (nút **Download**), giải nén và đặt file `AirQualityUCI.csv` vào thư mục `data/raw/`.

## Chạy

```
python main.py                        # chạy pipeline
python -m unittest discover tests     # chạy test
```

Muốn đổi khoảng ngày hay danh sách biến thì sửa `START_DATE`, `END_DATE`, `SELECTED_VARIABLES` trong `src/config.py`.

## Cấu trúc

| File | Nội dung | Người phụ trách |
|---|---|---|
| `src/config.py` | Định dạng file, giá trị thiếu, ngưỡng hợp lệ, khoảng ngày, biến | Cả nhóm |
| `src/records.py` | Class `Dataset`, `SensorRecord` – cấu trúc dữ liệu chung | Người 1 |
| `src/parser.py` | Đọc CSV, chuyển kiểu, xử lý `-200` | Người 1 |
| `src/cleaning.py` | Đánh dấu giá trị bất khả thi, tóm tắt dữ liệu thiếu | Người 1 |
| `src/analysis.py` | Thống kê NumPy, tổng hợp giờ/ngày/tháng, tương quan | Người 2 |
| `src/plots.py` | Biểu đồ Matplotlib | Người 2 |
| `src/report.py` | CSV sạch, báo cáo chất lượng | Người 3 |
| `tests/` | Test và kiểm tra tính tay | Người 3 |

## Định dạng file nguồn (đã xác nhận)

- Phân cách cột: `;` — số thập phân: `,` (ví dụ `2,6` = 2.6)
- Ngày: `DD/MM/YYYY` — giờ: `HH.MM.SS`
- Mỗi dòng có 2 cột rỗng thừa ở cuối; cuối file có các dòng chỉ gồm `;;;;`
- Giá trị thiếu được ghi là `-200` (theo mô tả chính thức của UCI)

## Luật làm sạch dữ liệu

1. **Giá trị thiếu:** mọi ô bằng `-200` được coi là thiếu (NaN). Giá trị gốc vẫn được giữ trong `Dataset.raw`.
2. **Dòng rỗng** ở cuối file bị bỏ qua và được đếm.
3. **Giá trị bất khả thi:** giá trị ngoài khoảng trong `VALID_RANGES` (`src/config.py`) bị đánh dấu và coi là không hợp lệ. File gốc **không bị sửa**; CSV sạch có thêm cột `<tên>_flag`.

| Biến | Khoảng hợp lệ | Lý do |
|---|---|---|
| CO, NMHC, C6H6, NOx, NO2 (GT) | ≥ 0 | Nồng độ không thể âm |
| PT08.S1–S5 | 0 – 3000 | Phản hồi cảm biến luôn dương |
| T | −20 – 50 °C | Khí hậu Ý |
| RH | 0 – 100 % | Định nghĩa độ ẩm tương đối |

> TODO: cả nhóm xem lại ngưỡng trên với dữ liệu thật và bổ sung lý do.

## Nguồn dữ liệu

S. De Vito et al., *Air Quality* dataset, UCI Machine Learning Repository, https://doi.org/10.24432/C59K5F (CC BY 4.0).
