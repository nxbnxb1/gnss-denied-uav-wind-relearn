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

Mục đích: (a) kiểm tra cả dây chuyền chạy đúng, (b) đo thời gian tính thật, (c) xem yếu tố nào đáng giữ cho lưới cuối. Chưa có AI (S4), vì AI cần một đợt sinh dữ liệu huấn luyện riêng.

| Yếu tố | Mức | Số mức |
|---|---|---|
| Hình bay | quét tốc độ; tròn một tốc độ (bằng tốc độ bay mù); thẳng (đối chứng kém) | 3 |
| Thời lượng bay hình | 60, 120 s | 2 |
| Tốc độ bay mù | 5, 8, 11 m/s | 3 |
| Sai số cảm biến | ×1 | 1 |
| Phương pháp (rẽ nhánh, không tốn thêm pha bay hình) | S0, S1, S2, S3, S5 | 5 |
| Gió thật | 3 bộ × 3 ngày chỉnh × 5 giờ bắt đầu ngẫu nhiên | 45 |
| Gió Dryden | gió nền 2, 5, 8 m/s × 9 hạt giống | 27 |

Số chuyến: 3 × 2 × 3 × (45 + 27) = **1 296 chuyến**, mỗi chuyến rẽ 5 nhánh.

Thời gian (ước lượng): mỗi chuyến khoảng 870 giây bay mô phỏng (bay hình + 5 đoạn bay mù, mỗi đoạn tối đa 150 s), cỡ 70 giây máy khi có bộ lọc. Tổng khoảng 25 giờ máy; 20 việc × 2 nhân → **khoảng 40 phút**, để dư gấp đôi thì trong 1,5 giờ.

Trình tự:
- Bước 0 (5 phút, 1 việc): chạy 20 chuyến, đo thời gian thật, chạy các phép thử 7–9. Hỏng thì dừng.
- Bước 1: 20 việc song song, mỗi việc ghi một file kết quả.
- Bước 2 (1 việc): gộp, lập bảng, đăng lên trang tóm tắt của lần chạy. Không lưu gì trên máy cá nhân.

Câu hỏi lưới nhỏ phải trả lời, và quyết định kèm theo:

| Câu hỏi | Quyết định cho lưới cuối |
|---|---|
| S1 có hơn S0 không? | Nếu không: dừng, xem lại ý tưởng trước khi chạy lưới cuối |
| S2 hơn S1 bao nhiêu? S5 hơn S2 bao nhiêu? | Khoảng S2→S5 là phần AI có thể giành; nếu dưới 10 % thì AI khó có ích |
| Hình quét có hơn hình tròn không? | Giữ cả hai nếu chênh dưới 10 % |
| 60 s và 120 s chênh bao nhiêu? | Quyết định có cần mức 300 s không |
| Tốc độ bay mù nào tốt, có phụ thuộc gió không? | Bỏ mức tốc độ luôn thua |
| Dryden và gió thật có cho cùng thứ hạng không? | Nếu khác: ghi nhận, đây là rủi ro cho AI |

## 3. Đợt huấn luyện AI (giữa hai lưới)

- Sinh 22 000 chuyến chỉ có pha bay hình, gió Dryden, gió nền rải đều 0–10 m/s (20 000 huấn luyện + 2 000 kiểm tra). Khoảng 30–60 giờ máy → 20 việc, 1–1,5 giờ.
- Huấn luyện trên 1 máy (mạng 33 nghìn tham số, CPU là đủ). Đường cong học với 2 000, 5 000, 10 000, 20 000 chuyến.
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
5. Chương trình chạy một chuyến theo dòng tham số; chương trình gộp; workflow 20 việc.
6. Thống kê gió của 3 bộ (đang chạy lại trên GitHub).

## 6. Chi phí trên GitHub

- Kho riêng tư: gói miễn phí có 2 000 phút mỗi tháng. Lưới nhỏ tốn khoảng 800–1 800 phút, gần hết hạn mức; lưới cuối tốn khoảng 24 000 phút, không đủ.
- Kho công khai: miễn phí không giới hạn phút với máy chuẩn, và máy có 4 nhân thay vì 2 (nhanh gấp đôi).
- Vì vậy cần chuyển kho sang công khai trước lưới cuối, hoặc chạy trên máy khác.
- Rủi ro: dùng Actions nặng từng dẫn tới khoá tài khoản cũ; chia đợt và không chạy lại vô ích.
