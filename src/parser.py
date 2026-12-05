"""Đọc file AirQualityUCI.csv thành `Dataset`.

Những điểm đặc biệt của file gốc mà parser xử lý:
  * phân cách cột là ';', số thập phân dùng ','  ("2,6" -> 2.6)
  * ngày dạng DD/MM/YYYY, giờ dạng HH.MM.SS
  * mỗi dòng có 2 cột rỗng thừa ở cuối (";;")
  * cuối file có các dòng chỉ gồm ";;;;;..." -> bỏ qua
  * giá trị thiếu ghi là -200 -> đổi thành NaN, nhưng vẫn giữ trong `raw`
"""
from dataclasses import dataclass, field
from datetime import datetime

import numpy as np

from src import config
from src.records import Dataset


@dataclass
class ParseStats:
    """Thống kê quá trình đọc file, dùng cho báo cáo chất lượng."""

    lines_read: int = 0
    rows_parsed: int = 0
    empty_rows_skipped: int = 0
    bad_rows: list = field(default_factory=list)  # (số dòng, lý do)
    sentinel_counts: dict = field(default_factory=dict)  # cột -> số giá trị -200
    blank_counts: dict = field(default_factory=dict)     # cột -> số ô rỗng


def parse_number(text):
    """'2,6' -> 2.6 ; '' -> nan. Ném ValueError nếu không phải số."""
    text = text.strip()
    if text == "":
        return float("nan")
    return float(text.replace(config.DECIMAL_SEPARATOR, "."))


def parse_timestamp(date_text, time_text):
    """('10/03/2004', '18.00.00') -> datetime(2004, 3, 10, 18, 0)."""
    return datetime.strptime(
        f"{date_text.strip()} {time_text.strip()}",
        f"{config.DATE_FORMAT} {config.TIME_FORMAT}",
    )


def parse_csv(path=None, columns=None):
    """Đọc file CSV và trả về (Dataset, ParseStats).

    path:    đường dẫn file, mặc định config.RAW_CSV
    columns: danh sách cột muốn đọc, mặc định tất cả config.NUMERIC_COLUMNS
    """
    path = path or config.RAW_CSV
    wanted = columns or config.NUMERIC_COLUMNS
    stats = ParseStats(
        sentinel_counts={c: 0 for c in wanted},
        blank_counts={c: 0 for c in wanted},
    )

    timestamps = []
    raw_values = {c: [] for c in wanted}

    with open(path, encoding=config.FILE_ENCODING) as f:
        header = f.readline().rstrip("\r\n").split(config.DELIMITER)
        header = [h.strip() for h in header]
        try:
            idx_date, idx_time = header.index("Date"), header.index("Time")
            col_index = {c: header.index(c) for c in wanted}
        except ValueError as exc:
            raise ValueError(f"Header không đúng định dạng UCI: {exc}") from exc

        for line_no, line in enumerate(f, start=2):
            stats.lines_read += 1
            fields = line.rstrip("\r\n").split(config.DELIMITER)
            if all(x.strip() == "" for x in fields):
                stats.empty_rows_skipped += 1
                continue
            try:
                ts = parse_timestamp(fields[idx_date], fields[idx_time])
                row = {}
                for c, i in col_index.items():
                    cell = fields[i] if i < len(fields) else ""
                    if cell.strip() == "":
                        stats.blank_counts[c] += 1
                    row[c] = parse_number(cell)
            except (ValueError, IndexError) as exc:
                stats.bad_rows.append((line_no, str(exc)))
                continue

            timestamps.append(ts)
            for c in wanted:
                raw_values[c].append(row[c])
            stats.rows_parsed += 1

    raw = {c: np.array(v, dtype=float) for c, v in raw_values.items()}
    cleaned = {}
    for c, arr in raw.items():
        is_sentinel = arr == config.MISSING_SENTINEL
        stats.sentinel_counts[c] = int(is_sentinel.sum())
        cleaned[c] = np.where(is_sentinel, np.nan, arr)

    return Dataset(timestamps, cleaned, raw), stats
