# Kịch bản chạy lưới (2026-12-06)

Trạng thái: KẾ HOẠCH. Chưa chạy được ngay vì còn thiếu mã (mục 5). Mọi con số thời gian là ước lượng, bước 0 của lưới nhỏ sẽ đo lại.

## 1. Nguyên tắc nhân quả (áp dụng cho cả hai lưới)

| # | Nguyên tắc | Cách làm |
|---|---|---|
| 1 | So sánh theo cặp | Các phương pháp S0…S5 chạy trên CÙNG gió, cùng nhiễu cảm biến, cùng hạt giống. Khác biệt kết quả chỉ do phương pháp. |
| 2 | Chung phần bay hình | Mô phỏng pha bay hình một lần rồi rẽ nhánh cho từng phương pháp tại lúc bắt đầu bay mù. Lúc bay hình còn GNSS nên quỹ đạo giống nhau; lúc bay mù mỗi phương pháp tự lái bằng vị trí nó ước lượng (vòng kín). |
| 3 | Không dùng thông tin tương lai | Bộ quan sát và AI chỉ thấy dữ liệu tới lúc bàn giao. Riêng S5 (trần trên) được biết trước, và được ghi rõ là không khả thi. |
| 4 | Tách dữ liệu chỉnh và dữ liệu báo cáo | Mỗi bộ gió thật: 3 ngày để chỉnh, 7 ngày để báo cáo (chia bằng hạt giống cố định, trước khi xem kết quả). AI chỉ huấn luyện bằng Dryden. |
| 5 | Biến nhiễu được ngẫu nhiên hoá | Giờ bắt đầu, hướng bay vào so với gió, hệ số cản thật (±15 %), độ lệch cảm biến: rút ngẫu nhiên theo hạt giống của từng chuyến. |
| 6 | Chia 20 việc không theo yếu tố | Chuyến thứ i vào việc số (i mod 20). Mỗi việc chứa đủ mọi mức của mọi yếu tố, nên một việc hỏng không làm lệch riêng yếu tố nào. |
| 7 | Phép thử giả dược | S0 (không quay ra) không được phụ thuộc hình bay hay thời lượng bay hình. Nếu phụ thuộc thì có lỗi rò rỉ. |
| 8 | Phép thử trần và sàn | S5 phải tốt hơn hoặc bằng mọi phương pháp. Cảm biến gần lý tưởng + gió hằng thì phải bay tới giới hạn thời gian. |
| 9 | Lặp lại được | Cùng hạt giống và cùng mã (ghi mã commit) phải cho đúng cùng kết quả. |
| 10 | Thống kê | Trung vị của hiệu theo cặp, khoảng tin cậy bootstrap theo NGÀY (các giờ trong cùng một ngày không độc lập). |

Mỗi chuyến ghi một dòng: mọi yếu tố, hạt giống, mã commit, quãng đường bay mù với W = 100 và 200 m (đo cùng một chuyến), thời gian bay mù, sai số gió / hệ số cản / độ lệch lúc bàn giao, gió trung bình và độ rối thật, phần thời gian chạm giới hạn nghiêng, có chạm giới hạn thời gian không.

Phương pháp: S0 không quay ra; S1 bay hình + bộ lọc nền; S2 thêm bộ quan sát; S3 thêm nới độ bất định bằng công thức; S4 thêm AI; S5 trần trên (ARCHITECTURE.md mục 5).

## 2. Lưới nhỏ (thử nghiệm, 1–2 giờ, 20 việc song song)

Mục đích: chạy ĐÚNG cả dây chuyền thật (kể cả AI) ở quy mô nhỏ, để biết cái nào có lợi và nên cải tiến chỗ nào.
Một lần chạy gồm 3 chặng nối nhau.

### Chặng 1: huấn luyện nhanh AI (khoảng 15–20 phút)

- Kiến trúc GIỮ NGUYÊN (thân chung + 9 nhánh, 33 117 tham số). Chỉ giảm dữ liệu và số vòng.
- Dữ liệu: 3 000 chuyến chỉ có pha bay hình, gió Dryden, gió nền rải đều 0–10 m/s (2 700 huấn luyện + 300 kiểm tra). 20 việc, khoảng 5–10 phút.
- Huấn luyện trên 1 máy, 30 vòng, dừng sớm theo tập kiểm tra. Huấn luyện luôn 2 mạng đối chứng trên cùng dữ liệu: mạng 1 nhánh, và mạng không đọc chuỗi (chỉ nhận 14 số tóm tắt).
- Ghi đường cong học ở 750, 1 500, 3 000 chuyến. Nếu ở 3 000 đường cong còn đi xuống rõ thì kết luận "AI không có lợi" bị coi là CHƯA ĐỦ CĂN CỨ (mạng còn thiếu dữ liệu), không phải là kết luận.

### Chặng 2: thử trên dây chuyền thật

**Phần A, sàng lọc yếu tố** (mọi phương pháp, kể cả AI):

| Yếu tố | Mức | Số mức |
|---|---|---|
| Hình bay | quét tốc độ; tròn một tốc độ (bằng tốc độ bay mù); thẳng (đối chứng kém) | 3 |
| Thời lượng bay hình | 60, 120 s | 2 |
| Tốc độ bay mù | 5, 8, 11 m/s | 3 |
| Sai số cảm biến | ×1 | 1 |
| Phương pháp (rẽ nhánh từ cùng một pha bay hình) | S0, S1, S2, S3, S4, S5 | 6 |
| Gió thật | 3 bộ × 3 ngày chỉnh × 5 giờ bắt đầu ngẫu nhiên | 45 |
| Gió Dryden (hạt giống khác với lúc huấn luyện) | gió nền 2, 5, 8 m/s × 9 hạt giống | 27 |

3 × 2 × 3 × 72 = **1 296 chuyến**, mỗi chuyến rẽ 6 nhánh.

**Phần B, tách từng thành phần** (chỉ ở hình quét tốc độ, 120 s, bay mù 5 và 8 m/s, cùng 72 đoạn gió → 144 chuyến, mỗi chuyến rẽ 11 nhánh):

| Nhóm | Biến thể | Cho biết | Cần huấn luyện lại? |
|---|---|---|---|
| AI: đầu ra | đủ; tắt độ dịch Δ; tắt hệ số nới s; q cố định 0,05 | đầu ra nào của AI thật sự có ích | không (ép đầu ra về 0 lúc chạy) |
| AI: kiến trúc | 9 nhánh so với 1 nhánh | chia nhánh theo dải gió có lợi không | có (đã làm ở chặng 1) |
| AI: đầu vào | có chuỗi so với chỉ 14 số tóm tắt | phần đọc chuỗi (tích chập) có cần không | có (đã làm ở chặng 1) |
| AI: lúc bay mù | có đổi nhánh so với giữ nguyên nhánh | đổi nhánh khi bay mù có lợi không | không |
| Trần từng phần | biết đúng chỉ gió; biết đúng chỉ hệ số cản; biết đúng chỉ độ lệch | sai số của đại lượng nào đang giới hạn quãng đường → biết nên cải tiến khối nào | không |

### Chặng 3: gộp và báo cáo (1 việc, vài phút)

Bảng theo cặp cho từng so sánh, đăng lên trang tóm tắt của lần chạy. Không lưu gì trên máy cá nhân.

### Kiểm soát để chạy ngắn mà vẫn kết luận được

| Biện pháp | Tác dụng |
|---|---|
| So sánh theo cặp trên cùng gió và cùng nhiễu | loại gần hết dao động do gió khác nhau; cần ít chuyến hơn nhiều so với so hai nhóm độc lập |
| Rẽ nhánh từ chung một pha bay hình | 6–11 phương pháp chỉ tốn 1 lần bay hình |
| Hai tầng thước đo | tầng rẻ: sai số gió / hệ số cản / độ lệch ngay lúc bàn giao (không cần bay mù), tính cho mọi biến thể; tầng đắt: quãng đường bay mù thật |
| Bước 0 (5 phút, 1 việc, 20 chuyến) | đo thời gian thật và chạy các phép thử 7–9 trước khi mở 20 việc; hỏng thì dừng |
| Ngân sách thời gian cứng: 75 phút mỗi việc | mỗi việc xử lý chuyến theo thứ tự đã xáo trộn; hết giờ thì dừng và nộp phần đã xong. Vì thứ tự ngẫu nhiên và cân bằng, kết quả dở dang vẫn không lệch |
| Bay mù tối đa 150 s; dừng ngay khi lệch quá 100 m | không tính tiếp chuyến đã có kết quả |
| Ba mức kết luận cho mỗi so sánh | "có lợi" (khoảng tin cậy 90 % của hiệu theo cặp nằm trên 0), "không đáng kể" (nằm trọn trong ±5 %), "chưa rõ" (còn lại → mang sang lưới cuối) |

Thời gian (ước lượng, bước 0 sẽ đo lại): phần A khoảng 31 giờ máy, phần B khoảng 5 giờ máy; 20 việc × 2 nhân → khoảng 55 phút; cộng chặng 1 khoảng 20 phút. Tổng **khoảng 1 giờ 15 phút**, giới hạn cứng 2 giờ.

Độ nhạy dự kiến (giả định, sẽ kiểm bằng số liệu): với 72 đoạn gió theo cặp, nếu độ lệch chuẩn của hiệu theo cặp cỡ 30 % thì phát hiện được chênh lệch khoảng 7–10 %.

Câu hỏi lưới nhỏ phải trả lời, và quyết định kèm theo:

| Câu hỏi | Quyết định |
|---|---|
| S1 có hơn S0 không? | Nếu không: dừng, xem lại ý tưởng trước khi chạy lưới cuối |
| S2 hơn S1 bao nhiêu? S5 hơn S2 bao nhiêu? | Khoảng S2→S5 là phần AI có thể giành; nếu dưới 10 % thì AI khó có ích |
| S4 có hơn S3 không? | Nếu "có lợi": giữ AI, huấn luyện đủ. Nếu "chưa rõ": xem đường cong học. Nếu "không đáng kể" và đường cong đã phẳng: AI không cần |
| Trần từng phần: đại lượng nào quan trọng nhất? | Dồn công cải tiến vào khối ước lượng đại lượng đó |
| Tắt đầu ra nào thì AI kém đi? | Giữ đầu ra đó; đầu ra không có tác dụng thì bỏ cho nhẹ |
| 9 nhánh có hơn 1 nhánh không? Đổi nhánh khi bay mù có lợi không? | Giữ hoặc bỏ phần đó |
| Hình quét có hơn hình tròn không? 60 s và 120 s chênh bao nhiêu? Tốc độ nào tốt? | Cắt bớt mức cho lưới cuối |
| Dryden và gió thật có cho cùng thứ hạng không? | Nếu khác: đây là rủi ro cho AI, ghi nhận |

## 3. Đợt huấn luyện AI đầy đủ (giữa hai lưới, chỉ khi lưới nhỏ không loại AI)

- Sinh 22 000 chuyến chỉ có pha bay hình, gió Dryden, gió nền rải đều 0–10 m/s (20 000 huấn luyện + 2 000 kiểm tra). Khoảng 30–60 giờ máy → 20 việc, 1–1,5 giờ.
- Huấn luyện trên 1 máy. Đường cong học với 2 000, 5 000, 10 000, 20 000 chuyến.
- Chọn mọi siêu tham số trên 3 ngày chỉnh; không đụng 7 ngày báo cáo.

## 4. Lưới cuối

Không chạy đủ mọi tổ hợp (sẽ là 135 000 chuyến). Chia thành một lõi đủ tổ hợp và các nhánh phụ đổi từng yếu tố một.

**Lõi** (trả lời: hình nào, bao lâu, tốc độ nào, phương pháp nào):

| Yếu tố | Mức | Số mức |
|---|---|---|
| Hình bay | quét tốc độ; tròn một tốc độ; số tám; đi-về hai đường vuông góc; treo + xoay mũi; thẳng (đối chứng) | 6 |
| Thời lượng bay hình | 30, 60, 120, 300 s | 4 |
| Tốc độ bay mù | 2, 5, 8, 11, 14 m/s | 5 |
| Sai số cảm biến | ×1 | 1 |
| Phương pháp | S0, S1, S2, S3, S4, S5 | 6 |
| Gió thật | 3 bộ × 7 ngày báo cáo × 5 giờ bắt đầu | 105 |

6 × 4 × 5 × 105 = **12 600 chuyến**, khoảng 250 giờ máy → 20 việc × 2 nhân khoảng 6,5 giờ; chia 2 đợt, mỗi đợt dưới 4 giờ (một việc trên GitHub tối đa 6 giờ). Các mức sẽ được cắt bớt theo kết quả lưới nhỏ.

**Nhánh phụ** (chỉ ở 2 hình tốt nhất, thời lượng tốt nhất, 5 tốc độ):

| Nhánh | Đổi gì | Số chuyến |
|---|---|---|
| Cảm biến | sai số ×0,1 và ×0,01 (gần lý tưởng) | 2 × 5 × 2 × 105 = 2 100 |
| Dryden | gió nền 2, 4, 6, 8, 10 × 3 mức rối × 5 hạt giống | 2 × 5 × 75 = 750 |
| AI: kiến trúc | 9 nhánh so với 1 nhánh | 2 × 5 × 105 = 1 050 |
| AI: đổi nhánh khi bay mù | có so với không | 1 050 |
| Hệ số cản | lệch thật ±30 %; cách hiểu công thức thứ hai (lực cản nhỏ hơn 1,63 lần) | 2 100 |

Tổng lưới cuối khoảng 19 600 chuyến, cỡ 400 giờ máy, 3 đợt.

**Bảng kết quả chính của bài:** quãng đường bay mù (trung vị, khoảng tin cậy) theo phương pháp × bộ gió × W; hiệu theo cặp S1−S0, S2−S1, S4−S3; hình bay × tốc độ ở phương pháp tốt nhất.

## 5. Còn thiếu trước khi chạy được lưới nhỏ

1. Cảm biến có sai số (gia tốc kế, con quay, la bàn, khí áp, GNSS).
2. Bộ lọc nền (EKF) và phép đo lực cản.
3. Bộ quan sát (Khối 1), bàn giao (Khối 3), pha bay mù (Khối 4), S3 và S5.
4. Đọc gió thật từ cache và sinh gió Dryden.
5. Mô-đun AI (Khối 2): mạng, sinh dữ liệu, huấn luyện, các biến thể tắt từng phần.
6. Chương trình chạy một chuyến theo dòng tham số; chương trình gộp; workflow 20 việc.
7. Thống kê gió của 3 bộ (đang chạy lại trên GitHub).

## 6. Chi phí trên GitHub

- Kho riêng tư: gói miễn phí có 2 000 phút mỗi tháng. Lưới nhỏ tốn khoảng 800–1 800 phút, gần hết hạn mức; lưới cuối tốn khoảng 24 000 phút, không đủ.
- Kho công khai: miễn phí không giới hạn phút với máy chuẩn, và máy có 4 nhân thay vì 2 (nhanh gấp đôi).
- Vì vậy cần chuyển kho sang công khai trước lưới cuối, hoặc chạy trên máy khác.
- Rủi ro: dùng Actions nặng từng dẫn tới khoá tài khoản cũ; chia đợt và không chạy lại vô ích.
