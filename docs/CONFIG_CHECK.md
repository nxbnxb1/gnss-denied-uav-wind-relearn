# Kiểm tra cấu hình UAV

Ngày 2026-12-06. Cấu hình ở `config/uav.toml` dùng lại các **giá trị có nguồn công bố** mà dự án trước đã thu thập (khung SK8 của Chen & Bai, bộ cảm biến Pixhawk 4). Không dùng mã và không dùng kết quả chạy của dự án đó.

## Đã kiểm bằng tính toán (`scripts/check_config.py`)

| Mục | Kết quả |
|---|---|
| Lực treo mỗi rotor | 19,39 N, nằm trong bảng rotor, ứng với ga 56,0 % |
| Tỉ số lực đẩy / trọng lượng | 2,72 |
| Bảng rotor: T / ω² | gần hằng, lệch 6,5 % giữa các hàng |
| Góc nghiêng cân bằng trong gió | 6,6° ở 5 m/s; 12,8° ở 7 m/s; 24,9° ở 10 m/s |
| Hai cách khớp lực cản ở 7 m/s | trục x: 17,6 N và 19,2 N; trục y: 13,7 N và 10,1 N; trục z: 17,1 N và 18,7 N |
| Tốc độ khí tối đa (nghiêng 45°) | 14,7 m/s |
| GNSS | CEP 2,5 m ứng với độ lệch chuẩn 2,12 m mỗi trục |

Các giá trị nhất quán với nhau về mặt vật lý.

## Chưa kiểm với nguồn gốc

Các giá trị dưới đây mới được chép từ ghi chép của dự án trước. Cần mở nguồn gốc ra đối chiếu trước khi dùng trong bài báo.

| Nguồn | Giá trị | Việc cần làm |
|---|---|---|
| CB: Chen & Bai, IEEE TAES 62 (2026) 528–537, doi:10.1109/TAES.2025.3623086 | khối lượng, khoảng cách động cơ, D2, D1, tần số cảm biến, tốc độ gió hiệu chỉnh | cần PDF (bài trả phí) |
| ICM: ICM-20689 DS-000114 rev 2.2 | toàn bộ mục `[imu]` | đối chiếu Bảng 1 và 2 |
| UBX: u-blox NEO-M8 UBX-15031086 | CEP 2,5 m | đối chiếu Bảng 1 |
| IST, MS: IST8310 v1.5, MS5611-01BA03 | mục `[mag]`, `[baro]` | đối chiếu |
| TM: bảng thử T-Motor MN505-S KV320 | toàn bộ mục `[rotor]` | đối chiếu trang sản phẩm |

## Điểm cần lưu ý cho nghiên cứu này

1. **Giới hạn tốc độ khí 14,7 m/s.** Gió cộng tốc độ bay ngược gió phải thấp hơn mức này. Với tốc độ bay vào 5 m/s, gió ngược tối đa khoảng 9,7 m/s. Lớp gió mạnh của dữ liệu thật phải được chọn theo giới hạn này.
2. **Lực cản chỉ được hiệu chỉnh ở 6,13–8,49 m/s.** Lưới tốc độ 2–8 m/s cộng gió sẽ đi ra ngoài khoảng đó. Các bài đã đọc cho thấy hệ số cản đổi theo tốc độ (Faessler 2018; Bramati 2024), nên mô hình thật của mô phỏng không nên dùng đúng một hệ số cố định mà bộ ước lượng cũng dùng.
3. **Trục y lệch 26 % giữa hai cách khớp** ở 7 m/s. Đây là mức bất định thực của mô hình cản, lớn hơn mức 15 % đang đặt.
4. **Thiếu sai số vận tốc GNSS.** Pha ước lượng dùng vận tốc GNSS, nhưng cấu hình mới chỉ có sai số vị trí. Cần lấy từ datasheet NEO-M8.
5. **Mô-men quán tính chưa có nguồn.** Dự án trước ước từ hình học khung với các khối lượng giả định. Cần tìm nguồn hoặc quét độ nhạy.
6. **Độ lệch gia tốc kế trong lúc bay.** Mới có dung sai ban đầu và hệ số nhiệt. Chưa có mô hình trôi theo thời gian có nguồn.
7. **Sai số hướng mũi 1° là lựa chọn thiết kế**, chưa có nguồn đo trên quadrotor đang bay.
8. **Khung nặng 7,9 kg.** Thời hằng m/D1 khoảng 2,9 s. Các bài hiệu chỉnh hình bay đã đọc phần lớn dùng máy nhỏ hơn nhiều; cần cân nhắc thêm một khung nhỏ để kết luận về hình bay không phụ thuộc một máy.

## Bổ sung 2026-12-06 (sau khi đọc bài hội nghị của Chen, Revard, Bai, Jacob)

9. **Nghi vấn hệ số ½ρ ở lực cản.** Bài hội nghị cùng nhóm, cùng máy SK8 (cùng đa thức lực đẩy 78,2270; 1,0525; …) viết $f_d = -\tfrac12\rho\,D\,\lVert v_r\rVert v_r$ với $D = \mathrm{diag}(0{,}36;\ 0{,}28;\ 0{,}35)$. Theo cách viết đó $D$ có đơn vị m² và lực cản ở 7 m/s chỉ là 10,8 N (trục x), không phải 17,6 N như `config/uav.toml` đang hiểu (coi 0,36 là N·s²/m²). Hai cách hiểu lệch nhau 1,63 lần. Phải đọc bài TAES 2026 để biết cách nào đúng; cho tới lúc đó coi hệ số cản của khung này là chưa chắc chắn.
10. **Sai số vận tốc GNSS đã có nguồn tạm:** 0,05 m/s cho NEO-M8N (Wetz và cộng sự 2021, Bảng B1). Cần đối chiếu datasheet.
11. Bài hội nghị không in khối lượng, mật độ không khí, Q, R.
