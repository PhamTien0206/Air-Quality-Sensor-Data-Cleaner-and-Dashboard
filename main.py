"""Chạy toàn bộ pipeline:  python main.py

Hiện tại đã chạy được: đọc file -> đổi -200 thành NaN -> đánh dấu giá trị sai
-> in bảng tóm tắt -> ghi output/cleaned.csv.
Phần phân tích, biểu đồ và báo cáo chất lượng sẽ được nối vào khi các bạn viết xong.
"""
import sys

from src import config
from src.cleaning import apply_flags, flag_out_of_range, missing_summary
from src.parser import parse_csv
from src.report import write_clean_csv


def main():
    if not config.RAW_CSV.exists():
        sys.exit(
            f"Không tìm thấy {config.RAW_CSV}\n"
            "Hãy tải dataset từ UCI và đặt AirQualityUCI.csv vào data/raw/ (xem README)."
        )

    dataset, stats = parse_csv()
    print(f"Đọc {stats.rows_parsed} dòng, bỏ {stats.empty_rows_skipped} dòng rỗng, "
          f"{len(stats.bad_rows)} dòng lỗi.")

    # Lọc theo khoảng ngày cấu hình trong src/config.py
    selected = dataset.select(config.START_DATE, config.END_DATE)
    flags = flag_out_of_range(selected)
    cleaned = apply_flags(selected, flags)

    print(f"\n{'Cột':<15}{'Tổng':>7}{'-200':>7}{'Sai':>6}{'Hợp lệ':>8}{'Đầy đủ %':>10}")
    for r in missing_summary(selected, flags):
        print(f"{r['column']:<15}{r['total']:>7}{r['sentinel']:>7}{r['invalid']:>6}"
              f"{r['valid']:>8}{r['completeness_pct']:>10}")

    config.OUTPUT_DIR.mkdir(exist_ok=True)
    out = config.OUTPUT_DIR / "cleaned.csv"
    write_clean_csv(cleaned, flags, out)
    print(f"\nĐã ghi {out}")

    # TODO Người 2: analysis + plots
    # TODO Người 3: write_quality_report


if __name__ == "__main__":
    main()
