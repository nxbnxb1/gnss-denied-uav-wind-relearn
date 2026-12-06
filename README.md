# Bay ra học lại gió rồi bay vào vùng mất GNSS

Nghiên cứu mô phỏng cho quadrotor. Đây là một **phần mở rộng** đặt trên bộ lọc chuẩn (kiểu PX4 EKF2), không phải bộ lọc mới.

## Ý tưởng

1. UAV bay nhiệm vụ bình thường. Phần mở rộng tắt, không thu dữ liệu.
2. UAV bay vào vùng mất GNSS.
3. UAV bay ra lại vùng có GNSS.
4. Ở vùng có GNSS, UAV bay một hình định sẵn để ước lượng gió, hệ số cản và độ lệch gia tốc kế. Mô-đun AI nhỏ chỉ bật ở bước này.
5. UAV bay thẳng vào vùng mất GNSS. Thước đo là quãng đường bay được trước khi sai số vị trí vượt nửa bề rộng hành lang.

## Câu hỏi nghiên cứu

- Bay ra ước lượng rồi mới bay vào có đi xa hơn bay thẳng vào không?
- Nên bay hình gì, tốc độ nào, bao lâu? Trả lời bằng lưới thử nghiệm.
- Mô-đun AI nhỏ có thêm được gì so với ước lượng bình phương tối thiểu?
- Nếu các cảm biến gần như lý tưởng (sai số dưới 1 %) thì còn lại bao nhiêu sai số?
- So với các phương pháp đã công bố thì thế nào?

## Nội dung repo

| Đường dẫn | Nội dung |
|---|---|
| [docs/DESIGN.md](docs/DESIGN.md) | Thiết kế nghiên cứu: quy trình, lưới, baseline, mô-đun AI, thước đo |
| [docs/LITERATURE.md](docs/LITERATURE.md) | Các bài đã đọc toàn văn và điều rút ra |
| [docs/CONFIG_CHECK.md](docs/CONFIG_CHECK.md) | Kết quả kiểm tra cấu hình UAV và các điểm còn mở |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Kiến trúc bộ quan sát và mô-đun AI: vào, ra, công thức từng khối |
| [docs/GRID_PLAN.md](docs/GRID_PLAN.md) | Kịch bản lưới nhỏ (thử) và lưới cuối, nguyên tắc nhân quả |
| [docs/SIM.md](docs/SIM.md) | Mô phỏng bay: động lực học, bộ điều khiển, kết quả bay thử |
| [sim/quad.py](sim/quad.py) | Mô phỏng quadrotor 6 bậc tự do và bộ điều khiển PID nhiều tầng |
| [config/uav.toml](config/uav.toml) | Cấu hình UAV và cảm biến, mỗi giá trị kèm nguồn |
| [scripts/check_config.py](scripts/check_config.py) | Kiểm tra tính nhất quán của cấu hình |
| [refs/README.md](refs/README.md) | Danh sách tài liệu và trạng thái đọc |

## Nguyên tắc

- Chỉ trích dẫn bài đã đọc toàn văn và thực sự liên quan.
- Mỗi giá trị cấu hình phải có nguồn, hoặc ghi rõ là lựa chọn thiết kế.
- Huấn luyện AI không được thấy gió thật, chỉ dùng gió Dryden.
- Chọn cấu hình trên tập hạt giống phát triển, báo cáo trên tập kiểm tra riêng.
- Repo này không chứa và không dùng kết quả chạy của dự án trước. Mọi con số kết quả phải do mã trong repo này sinh ra.

## Trạng thái

Mới có thiết kế, tài liệu và cấu hình. Chưa có mã mô phỏng và chưa có kết quả.

## Chạy kiểm tra cấu hình

```bash
python3 scripts/check_config.py
```

Cần Python 3.11 trở lên, không cần thư viện ngoài.
