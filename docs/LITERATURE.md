# Tài liệu đã đọc

Cập nhật 2026-12-06. Tất cả các bài dưới đây đã được đọc toàn văn. **Trước khi trích một con số vào bài báo, phải mở PDF đối chiếu lại**, vì phần lớn được đọc qua văn bản trích từ PDF. Thông tin thư mục (tên bài, số trang, DOI) cũng cần kiểm lại lúc viết.

## A. Hình bay để ước lượng gió, lực cản, độ lệch cảm biến

| Bài | Thật / mô phỏng | Điều rút ra |
|---|---|---|
| Shastry & Paley, IEEE L-CSS 2021, "UAV State and Parameter Estimation in Wind Using Calibration Trajectories Optimized for Observability" | Mô phỏng | **Gần đề tài nhất.** IMU + cảm biến vận tốc đất; UKF 23 trạng thái gồm gió, hệ số cản, độ lệch gia tốc kế và con quay. Quỹ đạo Lissajous kép tối ưu, biên độ hướng mũi 2,49 rad, khoảng 0,22 Hz, cửa sổ 60 s. Bộ lọc hỏng 92 % với quỹ đạo tự đặt, 4 % với quỹ đạo tối ưu. Không xét thời lượng, không so hình đơn giản, không có mất GNSS. |
| Shastry & Paley, IJRNC 2023 | Bay thật trong nhà | Hệ số cản không quan sát được ở tốc độ bằng không. Hình elip 3D. Ước lượng lệch cao 50–86 %. |
| Hattenberger, Bronz, Condomines, IMAV 2022, "Evaluation of drag coefficient for a quadrotor model" | Mô phỏng + bay thật | Hình vuông 40 m ở 2 m/s, bình phương tối thiểu cho đồng thời k/m và gió. Mô phỏng lệch dưới 4 %; ngoài trời thấp hơn 35–52 % khi có gió giật; các góc vuông cho kết quả xấu. |
| Hattenberger và cộng sự, IMAV 2021 | Bay thật | Treo tại chỗ và xoay hướng mũi hội tụ êm (10–20 s trong nhà); hình vuông kém ổn định hơn. |
| Bramati và cộng sự, JTECH 2024 | Bay thật (hexacopter) | Bay đi-về ở nhiều bậc tốc độ trên hai đường vuông góc. Cặp chặng ngược chiều tách gió hằng khỏi lực cản; một cặp là chưa đủ (4 ẩn, 2 phương trình). Hệ số cản đổi theo tốc độ dưới khoảng 8 m/s. RMSE khoảng 0,65 m/s. |
| González-Rocha và cộng sự, JGCD 2019, "Sensing Wind from Quadrotor Motion" | Bay thật | Lực cản tuyến tính theo tốc độ, không phụ thuộc góc trượt. Hiệu chỉnh chỉ làm trong trời lặng. RMSE 0,4–0,9 m/s. |
| Palomaki và cộng sự, JTECH 2017 | Bay thật | Chỉ treo tại chỗ. RMSE khoảng 0,3–0,5 m/s với trung bình 10 s; một chuyến lệch −0,77 m/s. |
| Faessler, Franchi, Scaramuzza, IEEE RA-L 2018 | Bay thật | So hình tròn và hình số tám nằm. Hệ số cản nhận dạng từ hình tròn dùng lại tốt hơn. Hệ số phụ thuộc tốc độ (0,544 ở 4 m/s; 0,425 ở 2,8 m/s). |
| Leishman và cộng sự, IEEE CSM 2014, "Quadrotors and Accelerometers" | Bay thật | Mô hình cản rotor. Hệ số cản chỉ quan sát được khi bay có gia tốc. Thời hằng m/μ. |
| Abeywardena và cộng sự, 2014 | Bay thật | Gió và độ lệch gia tốc kế gộp vào nhau trong phép đo gia tốc kế (lệch + k·gió); chỉ tách được nhờ động lực học vận tốc có phép đo ngoài. |
| Hausman và cộng sự, 2016 / RA-L 2017; Preiss và cộng sự, IJRR 2018 | Mô phỏng + bay thật | Hình số tám gần bằng hình sao (0,102 và 0,105 m), quỹ đạo tối ưu 0,055 m. Với độ lệch gia tốc kế, hình tự đặt gần bằng tối ưu. Không có gió và lực cản; không xét thời lượng. |
| Grebe và cộng sự, MFI 2021 | — | Hiệu chỉnh camera-IMU. Chỉ tham khảo phương pháp. |

## B. Ước lượng gió không có cảm biến luồng khí, cánh bằng

| Bài | Điều rút ra |
|---|---|
| Rautenberg và cộng sự, 2018 | Hình tròn tốt nhất. Độ lệch chuẩn 0,22 m/s với 240 s, 0,41 m/s với 60 s. Hai vòng tròn chưa đủ. |
| Bonin và cộng sự, 2013 | Một vòng tròn khoảng 30 s cho sai số khoảng 1,1–1,2 m/s và 15°. |
| Mayer và cộng sự, IJMAV 2012 | Cửa sổ dài tệ hơn khi gió đổi nhanh (2,62 so với 0,84 m/s) và tốt hơn khi gió đổi chậm (0,22 so với 0,27). Bán kính nhỏ tốt hơn. Gom theo góc hướng bền vững hơn. |
| Cho và cộng sự, IEEE TAES 2011 | Một vòng tròn đủ (khoảng 60 s mô phỏng, 30 s bay thật). Gió giật là kiểu hỏng chính. |
| Johansen và cộng sự, ICUAS 2015 | Giữ nguyên tư thế thì ma trận quan sát chỉ có hạng 2 trên 4; cần đổi hướng mũi để thấy gió ngang. |

## C. Tính quan sát được

| Bài | Điều rút ra |
|---|---|
| van Breugel, CDC 2021 (arXiv:2106.03974) | Phân tích giải tích. Bay thẳng thì hướng gió không quan sát được. Cần cảm biến góc luồng khí. |
| Cellini và cộng sự, 2026 (arXiv:2511.08766) | Mô phỏng cho gió; cần đổi hướng mũi; giả định có cảm biến luồng khí; bay thật chỉ cho độ cao. Bộ lọc Kalman có AI hỗ trợ (AI-KF). |

## D. Kiểm tra tính mới của ý "mất GNSS → bay ra → ước lượng → bay vào"

| Bài | Thật / mô phỏng | Trùng không |
|---|---|---|
| Rigoni, Scremin, Conti, arXiv:2410.02442 (2024) | Dữ liệu bay thật, pha quay về chỉ mô phỏng từ log | Không. Quay về điểm cất cánh, gió đo bằng máy đo gió gắn thêm, không bay vào lại. |
| Lee và cộng sự, arXiv:1901.09513 (2019) | Mô phỏng + 2 chuyến tàu lượn thật | Trùng một phần cơ chế. Nổi lên lấy GPS, dùng độ trôi để ước lượng trường dòng chảy. Không thiết kế hình bay, không luật dừng, chưa dùng ước lượng cho chặng sau. |
| Merckelbach, Biogeosciences 13 (2016) 6637–6649, doi:10.5194/bg-13-6637-2016 | Thật | Trùng một phần cơ chế. Thêm Kalman cho dòng triều. Cảnh báo: dùng dòng chảy vừa ước lượng cho chặng sau chỉ có ích khi dòng đổi chậm so với thời gian chặng đó. |
| Prentice & Roy, "The Belief Roadmap" | Mô phỏng | Không. Chọn đường qua vùng định vị tốt để giảm sai số vị trí; không ước lượng gió hay tham số. |
| Gallo & Barrientos, arXiv:2108.05188 (2021) | Mô phỏng, 100 lần chạy mỗi kịch bản | Không. Cánh bằng có ống Pitot; giữ gió ở giá trị cuối rồi bay mù. Sai số 1,52 % quãng đường khi gió hằng, 7,18 % khi gió đổi; gió đổi sau khi mất GNSS chiếm gần hết sai số (7121 trên 7428 m). |

**Kết luận tính mới:** trong các bài đã đọc, chưa bài nào làm trọn vòng mất GNSS, bay ra, bay hình để ước lượng gió cùng hệ số cản và độ lệch cảm biến, rồi bay vào lại và đo bằng quãng đường bay mù. Khi viết chỉ nên dùng "theo hiểu biết của chúng tôi".

## Rút ra cho lưới

- **Hình ứng viên:** tròn; số tám có quét hướng mũi rộng; đi-về ở vài tốc độ trên hai đường vuông góc; treo tại chỗ và xoay hướng mũi; sao.
- **Đối chứng kém:** vuông; đường thẳng giữ hướng.
- **Thời lượng:** 30–300 s, kèm luật dừng theo độ phủ hướng mũi.
- **Tốc độ:** hiệu chỉnh ở đúng tốc độ sẽ bay vào, vì hệ số cản đổi theo tốc độ.
- **Phải có đổi hướng mũi và có gia tốc**, nếu không gió ngang và hệ số cản không quan sát được.
- **Báo cáo theo mức gió thay đổi**, vì cửa sổ dài chỉ có lợi khi gió đổi chậm.

## Chưa đọc được

- Vanegas & Gonzalez, Sensors 2016 (UBNAV): chưa tải được; ít liên quan.
- Merckelbach, Briggs, Smeed, Griffiths 2008, "Current measurements from autonomous underwater gliders": bài gốc của phương pháp tàu lượn.
- Chen & Bai, IEEE TAES 2026: nguồn của khung SK8, cần đọc để kiểm cấu hình.
