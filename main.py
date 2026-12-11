"""Chạy toàn bộ pipeline:  python main.py

Các bước:
  1. Đọc file CSV gốc (không sửa file gốc)
  2. Lọc theo khoảng ngày trong src/config.py
  3. Đổi -200 thành NaN, đánh dấu giá trị bất khả thi
  4. Thống kê, tương quan cảm biến vs nồng độ chuẩn
  5. Ghi kết quả vào output/: CSV sạch, bảng tổng hợp giờ/ngày/tháng,
     biểu đồ, báo cáo chất lượng
"""
import sys

from src import config, plots
from src.analysis import basic_stats, correlation
from src.cleaning import apply_flags, flag_out_of_range, missing_summary
from src.parser import parse_csv
from src.report import write_clean_csv, write_period_summary, write_quality_report


def main():
    if not config.RAW_CSV.exists():
        sys.exit(
            f"Không tìm thấy {config.RAW_CSV}\n"
            "Hãy tải dataset từ UCI và đặt AirQualityUCI.csv vào data/raw/ (xem README)."
        )
    out_dir = config.OUTPUT_DIR
    out_dir.mkdir(exist_ok=True)
    variables = config.SELECTED_VARIABLES

    # 1–3. Đọc, lọc theo ngày, làm sạch -------------------------------------
    dataset, stats = parse_csv()
    print(f"Đọc {stats.rows_parsed} dòng, bỏ {stats.empty_rows_skipped} dòng rỗng, "
          f"{len(stats.bad_rows)} dòng lỗi.")

    selected = dataset.select(config.START_DATE, config.END_DATE)
    if len(selected) == 0:
        sys.exit("Khoảng ngày trong config không có dữ liệu nào.")
    print(f"Khoảng dữ liệu dùng: {selected.timestamps[0]} -> {selected.timestamps[-1]} "
          f"({len(selected)} giờ)")

    flags = flag_out_of_range(selected)
    cleaned = apply_flags(selected, flags)
    summary = missing_summary(selected, flags)

    # Bảng trước/sau
    print(f"\n{'Cột':<15}{'Tổng':>7}{'-200':>7}{'Sai':>6}{'Hợp lệ':>8}{'Đầy đủ %':>10}")
    for r in summary:
        print(f"{r['column']:<15}{r['total']:>7}{r['sentinel']:>7}{r['invalid']:>6}"
              f"{r['valid']:>8}{r['completeness_pct']:>10}")
    total_missing = sum(r["sentinel"] + r["blank"] for r in summary)
    total_invalid = sum(r["invalid"] for r in summary)
    print(f"Tổng: {total_missing} ô bị coi là thiếu, {total_invalid} ô không hợp lệ.")

    # 4. Phân tích --------------------------------------------------------
    basic = {name: basic_stats(cleaned.column(name)) for name in variables}
    print("\nThống kê các biến đã chọn:")
    for name, s in basic.items():
        print(f"  {name:<10} n={s['count']:<6} mean={s['mean']:.3f}  std={s['std']:.3f}  "
              f"min={s['min']:.3f}  max={s['max']:.3f}")

    correlations = []
    print("\nTương quan cảm biến vs nồng độ chuẩn:")
    for sensor, reference in config.SENSOR_REFERENCE_PAIRS:
        r, n = correlation(cleaned.column(sensor), cleaned.column(reference))
        correlations.append((sensor, reference, r, n))
        print(f"  {sensor:<15} vs {reference:<10} r = {r:.3f}  ({n} cặp)")

    # 5. Xuất kết quả ------------------------------------------------------
    write_clean_csv(cleaned, flags, out_dir / "cleaned.csv")
    for period, name in [("h", "hourly_profile"), ("D", "daily"), ("M", "monthly")]:
        write_period_summary(cleaned, variables, period, out_dir / f"summary_{name}.csv")

    plots.plot_missing_bar(summary, out_dir / "plot_missing.png")
    plots.plot_time_series(cleaned, variables, out_dir / "plot_time_series.png")
    plots.plot_hourly_profile(cleaned, variables, out_dir / "plot_hourly_profile.png")
    for sensor, reference in config.SENSOR_REFERENCE_PAIRS:
        safe = sensor.replace("(", "_").replace(")", "").replace(".", "")
        plots.plot_sensor_vs_ref(cleaned, sensor, reference, out_dir / f"plot_scatter_{safe}.png")

    try:
        write_quality_report(summary, stats, out_dir / "quality_report.md", basic, correlations)
        print(f"\nĐã ghi báo cáo chất lượng: {out_dir / 'quality_report.md'}")
    except NotImplementedError:
        print("\n(Chưa có báo cáo chất lượng: write_quality_report còn TODO - Người 3)")

    print(f"Đã ghi kết quả vào {out_dir}")


if __name__ == "__main__":
    main()
