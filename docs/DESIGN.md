# Thiết kế nghiên cứu

Bản 0.1, 2026-12-06. Các mục ghi "còn mở" chưa được chốt.

## 1. Quy trình bay

| Pha | UAV làm gì | Phần mở rộng |
|---|---|---|
| A. Bình thường | Bay nhiệm vụ có GNSS | Tắt, không thu dữ liệu |
| B. Mất GNSS | Phát hiện mất tín hiệu, quay ra | Tắt |
| C. Có lại GNSS | Bay hình ước lượng trong thời gian T | Bật |
| D. Bay vào | Bay thẳng vào vùng mất GNSS, hướng mũi giữ nguyên | Đã xong, kết quả đã đưa vào bộ lọc |

Chỉ chặng D được chấm điểm. Sai số ở chặng quay ra (pha B) không phải tiêu chí.

## 2. Thước đo

- **Chính:** quãng đường L*_W, là quãng đường bay được ở pha D cho tới lần đầu sai số vị trí ngang vượt W/2. W = 100 m và 200 m.
- **Phụ:** sai số gió, hệ số cản và độ lệch gia tốc kế ở cuối pha C; độ nhất quán của hiệp phương sai (NEES); tổng thời gian và quãng đường tốn cho pha C.
- Báo cáo trung vị và khoảng tin cậy, gom nhóm theo ngày của dữ liệu gió.
- Báo cáo riêng theo mức gió thay đổi sau khi mất GNSS, vì lợi ích của việc học lại giảm khi gió đổi (xem LITERATURE.md, Gallo & Barrientos; Merckelbach).

## 3. Đóng góp cần chứng minh

1. Bay ra ước lượng rồi bay vào so với bay thẳng vào (không bay ra).
2. Hình bay, tốc độ và thời lượng nào tốt nhất.
3. Mô-đun AI nhỏ so với ước lượng cổ điển trên cùng dữ liệu.

## 4. Lưới thử nghiệm

| Chiều | Giá trị dự kiến |
|---|---|
| Hình bay | lượn quét tốc độ từ 2 m/s tới tốc độ đỉnh khả dĩ (hình chính, OBSERVER.md mục 4c); tròn; số tám có quét hướng mũi rộng; đi-về trên hai đường vuông góc ở vài tốc độ; treo tại chỗ và xoay hướng mũi; hình sao; vuông và đường thẳng giữ hướng (đối chứng kém) |
| Kích thước | bán kính hoặc cạnh 20, 40, 60 m (còn mở) |
| Tốc độ | bay mù: 2, 5, 8, 11, 14 m/s (tới gần tốc độ tối đa 14,7 m/s; bỏ ô có tốc độ khí vượt mức này). Bay hình: trải cả dải tốc độ khả dĩ, lệnh bay không phụ thuộc gió (gió chưa biết), máy bay tự chậm lại khi chạm giới hạn nghiêng 45°; hình một tốc độ chỉ làm đối chứng |
| Thời lượng T | 30, 60, 120, 180, 300 s |
| Lớp gió | nhẹ, vừa, mạnh |
| Sai số cảm biến | danh định (x1); x0,1; gần lý tưởng (mọi sai số dưới 1 % giá trị danh định, tức x0,01) |

Tiết kiệm số lần chạy: mỗi hình bay một chuyến dài 300 s, rồi rẽ nhánh sang pha D tại T = 30, 60, 120, 180, 300 s.

Lý do chọn các hình và khoảng thời lượng: xem docs/LITERATURE.md, mục "Rút ra cho lưới".

## 5. Gió

- **Kiểm tra:** gió đo thật 20 Hz. Mỗi lần chạy lấy một đoạn với điểm bắt đầu ngẫu nhiên trong bộ dữ liệu, các đoạn không chồng nhau, để có nhiều hạt giống.
- **Bộ dữ liệu dự kiến:** MoTUS (EPFL, doi:10.5281/zenodo.1033386, CC BY 4.0), WFIP2 (tháp met.z21). Các bộ khác: còn mở. Dữ liệu phải được tải lại từ nguồn gốc, không lấy từ dự án trước.
- **Huấn luyện AI:** chỉ gió Dryden (MIL-F-8785C độ cao thấp) với tham số ngẫu nhiên hóa rộng. Không dùng gió thật.
- **Chia hạt giống:** tập phát triển để chọn cấu hình lưới, tập kiểm tra riêng để báo cáo.

## 6. Bộ lọc nền và phần mở rộng

- **Nền:** EKF kiểu PX4 EKF2 có hợp nhất lực cản và trạng thái gió.
- **Phần mở rộng ở pha C:** đọc cửa sổ dữ liệu của hình bay (vận tốc GNSS, gia tốc kế, góc nghiêng, hướng mũi, lấy mẫu 5–10 Hz), cho ra gió, hệ số cản, độ lệch gia tốc kế và độ bất định của từng đại lượng. Kết quả đưa vào EKF như một phép đo giả.
- **Mô-đun AI:** mạng nhỏ (1D-CNN hoặc GRU, cỡ vài chục nghìn tham số), chỉ suy luận trên máy bay.
- **Luật dừng:** dừng pha C khi tự kiểm với GNSS cho thấy đã đủ thông tin, hoặc khi đã quét đủ các hướng mũi (còn mở).
- **Còn mở:** AI làm gì khi đang bật (chỉ suy luận, hay tinh chỉnh lớp cuối); có được hiệu chỉnh độ bất định của AI trên một tập hạt giống gió thật riêng hay không.

## 7. So sánh

| Nhóm | Phương pháp |
|---|---|
| Không bay ra | EKF kiểu PX4, bay thẳng vào với ước lượng có lúc mất GNSS |
| Bay ra, cổ điển | EKF kiểu PX4 + hình bay + bình phương tối thiểu |
| Bay ra, AI | EKF kiểu PX4 + hình bay + mô-đun AI |
| Công trình liên quan | Kalman thích nghi (IAE, VB); quỹ đạo tối ưu theo tính quan sát được (Shastry & Paley 2021); hình vuông bình phương tối thiểu (Hattenberger 2022) |
| Cận trên | Biết đúng trạng thái lúc mất GNSS; biết đúng gió sau khi mất |

Mỗi phương pháp so sánh phải được cài lại trong repo này theo bài gốc đã đọc toàn văn.

## 8. Thứ tự làm

1. Mô phỏng 6 bậc tự do, mô hình cảm biến, gió Dryden; kiểm tra từng khối.
2. EKF nền; kiểm tra với trường hợp không gió và gió hằng.
3. Bộ sinh hình bay và pha D; thước đo L*_W.
4. Ước lượng bình phương tối thiểu ở pha C.
5. Lưới thử nghiệm trên tập phát triển.
6. Mô-đun AI và phép so sánh.
7. Tập kiểm tra với gió thật.
