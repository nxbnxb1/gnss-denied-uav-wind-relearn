# Kiến trúc: bộ quan sát + mô-đun AI (bản thiết kế, 2026-12-06)

Trạng thái: THIẾT KẾ, chưa lập trình, chưa có kết quả. Thay cho đề xuất ở OBSERVER.md mục 5 (mạng nhỏ, chia nhánh theo dải gió, đầu ra đơn giản hơn).

## 0. Toàn cảnh

```
Bay thường ──mất GNSS──> Quay ra vùng có GNSS ──> Bay hình (30–300 s) ──> Bay mù vào vùng mất GNSS
 chỉ bộ lọc nền            chỉ bộ lọc nền            + Khối 1 (mỗi mẫu)       + Khối 4 (bộ lọc nền mở rộng)
                                                     cuối hình: Khối 2, 3
```

Bốn khối của phần mở rộng. Tắt cả bốn thì hệ thống đúng bằng bộ lọc nền.

| Khối | Tên | Chạy khi nào | Việc |
|---|---|---|---|
| 1 | Bộ quan sát | suốt lúc bay hình, 5 Hz | ước lượng gió, hệ số cản, độ lệch phép đo |
| 2 | Mô-đun AI | một lần, cuối lúc bay hình | sửa nhẹ ước lượng, cho độ tin cậy đúng, cho tốc độ đổi của gió |
| 3 | Bàn giao | một lần, lúc bắt đầu bay mù | nạp kết quả vào bộ lọc nền |
| 4 | Bay mù | suốt lúc bay mù | bộ lọc nền chạy không GNSS, dùng lực cản để giữ vận tốc |

Kí hiệu: $v$ vận tốc so với đất; $w$ gió; $u = R^\top (v - w)$ vận tốc so với không khí trong hệ thân; $a$ lực riêng gia tốc kế đo (trục thân x, y).

## 1. Khối 1: bộ quan sát

**Mô hình đo** (mỗi trục thân $i \in \{x, y\}$):

$$a_i = -k_i\,\lVert u\rVert\,u_i + b_i + \varepsilon_i \tag{A1}$$

**Ẩn cần tìm** (6 số): $\theta = [\,w_N,\ w_E,\ k_x,\ k_y,\ b_x,\ b_y\,]$.
$k$ là hệ số cản chia khối lượng. $b$ gộp độ lệch gia tốc kế và sai lệch góc lắp (nghiêng lệch $\delta$ cho $b \approx g\,\delta$).

**Vào** (mỗi 0,2 s, khi có mẫu GNSS):

| Tín hiệu | Kích thước | Lấy từ |
|---|---|---|
| vận tốc đất $v$ | 2 | GNSS |
| tư thế $R$ (thân -> đất) | 3×3 | bộ lọc nền |
| lực riêng $a_x, a_y$, trung bình trong 0,2 s | 2 | gia tốc kế |

**Thuật toán** (lưu cả cửa sổ: tối đa 1500 mẫu × 7 số, rất nhỏ):

1. Điểm đầu: bình phương tối thiểu dạng đóng với cản bậc nhất (OBSERVER.md mục 3).
2. Gauss–Newton 5 vòng trên (A1), có tiên nghiệm:
   $\hat\theta = \arg\min \sum_k \lVert a_k - h_k(\theta)\rVert^2/\sigma_a^2 + (\theta - \theta_0)^\top P_0^{-1} (\theta - \theta_0)$.
   Tiên nghiệm $\theta_0$: gió lấy từ bộ lọc nền; $k$ lấy giá trị danh định, $\sigma$ = 30 %; $b = 0$, $\sigma$ = 0,8 m/s².
3. Hiệp phương sai $P_{LS} = \hat\sigma_a^2\,(J^\top J + P_0^{-1})^{-1}$, $\hat\sigma_a^2$ từ phần dư.

**Ra:**

| Tín hiệu | Kích thước |
|---|---|
| $\hat\theta_{LS}$ | 6 |
| $P_{LS}$ | 6×6 |
| chuỗi phần dư $r_k = a_k - h_k(\hat\theta_{LS})$ | n×2 |
| chuỗi $\hat u_k$ (tốc độ khí ước lượng, hệ thân) | n×2 |

**Nguồn gốc và mức độ mới.**
- Phương pháp giải (bình phương tối thiểu phi tuyến, Gauss–Newton có tiên nghiệm) là kinh điển, rất phổ biến; không phải đóng góp.
- Mô hình đo (lực cản -> tốc độ khí -> gió) có sẵn trong PX4 EKF2 và trong Chen, Revard, Bai, Jacob (cùng máy SK8). Cả hai giữ hệ số cản CỐ ĐỊNH và ước lượng liên tục từng mẫu.
- Ý "ước lượng dòng chảy từ độ lệch giữa vị trí thật và vị trí tự tính" có ở tàu lượn dưới nước (Merckelbach 2016).
- Khác ở đây: (1) tìm đồng thời gió, hệ số cản và độ lệch phép đo; (2) tìm theo lô trên một hình bay được chọn để tách ba thứ đó; (3) trả ra hiệp phương sai đủ 6×6 và phần dư để khối sau dùng. Đây là cải tiến về cách dùng, không phải thuật toán mới.

**Điểm yếu đã biết** (lí do cần Khối 2): bước 2–3 coi gió là hằng và nhiễu là độc lập giữa các mẫu. Gió thật có giật kéo dài nhiều giây và đổi dần, nên $P_{LS}$ quá tự tin và $\hat w$ là gió trung bình của lúc bay hình chứ chưa chắc là gió lúc bay mù.

## 2. Khối 2: mô-đun AI

**Việc của nó.** Đọc phần dư mà Khối 1 không giải thích được, rồi trả lời ba câu:
1. Nghiệm của Khối 1 nên dịch đi bao nhiêu? (ví dụ gió đang đổi dần trong lúc bay hình)
2. Nghiệm đó thật ra kém chắc chắn hơn bao nhiêu lần?
3. Gió hôm nay đổi nhanh cỡ nào trong phút tới?

Nó KHÔNG ước lượng vị trí, không thay bộ lọc, không chạy lúc bay thường. Lúc bay mù nó không suy luận lại; chỉ có việc chọn lại nhánh để lấy $q_w$ (mục 4).

Cách hiểu: huấn luyện ngoại tuyến bằng Dryden cho mạng hiểu biết CHUNG về cách gió dao động; bay hình là bước CHỈNH THEO HÔM NAY (gió, hệ số cản, độ lệch, chọn nhánh). Trọng số của mạng không đổi khi bay.

**Vào:**

| Phần | Nội dung | Kích thước |
|---|---|---|
| Chuỗi (5 Hz) | $r_x, r_y, \hat u_x, \hat u_y, \sin\psi, \cos\psi$ | n×6, n = 150…1500 |
| Vectơ tổng | $\hat\theta_{LS}$ (6), căn đường chéo $P_{LS}$ (6), thời lượng bay hình (1), độ lớn phần dư RMS (1) | 14 |

Chuẩn hoá bằng hằng số cố định (không theo từng chuyến).

Hình: [figures/ai_architecture.pdf](figures/ai_architecture.pdf), sinh bằng `scripts/make_fig_ai.py` (cần matplotlib).

**Kiến trúc: thân chung + nhánh theo dải gió** (ý của tác giả, 2026-12-06).

Thân chung đọc chuỗi; phần quyết định chia thành 9 nhánh, mỗi nhánh lo một dải gió nền rộng 2 m/s, các dải chồng nhau 1 m/s:

| Nhánh | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|---|
| Dải gió nền [m/s] | 0–2 | 1–3 | 2–4 | 3–5 | 4–6 | 5–7 | 6–8 | 7–9 | 8–10 |

Chọn nhánh bằng tốc độ gió $W = \lVert\hat w_{LS}\rVert$ do Khối 1 đo, KHÔNG do mạng tự đoán. Vì các dải chồng nhau, $W$ luôn nằm trong hai nhánh kề nhau; đầu ra là trung bình có trọng số của hai nhánh đó, trọng số tam giác theo khoảng cách tới tâm dải:

$$y = \sum_j \alpha_j(W)\,y_j, \qquad \alpha_j(W) = \max\big(0,\ 1 - |W - c_j|\big), \quad c_j = 1, 2, \dots, 9$$

Ví dụ $W$ = 4,3 m/s: nhánh 3–5 (tâm 4) nặng 0,7; nhánh 4–6 (tâm 5) nặng 0,3. Nhờ vậy kết quả không nhảy bậc khi gió ở mép dải, và sai số nhỏ của $W$ không làm chọn nhầm hẳn nhánh. $W$ < 1 dùng nhánh 1, $W$ > 9 dùng nhánh 9.

| Phần | Tầng | Vào -> ra | Số tham số |
|---|---|---|---|
| Thân chung | Tích chập 1 chiều, cửa sổ 7, bước 2, ReLU | 6 -> 16 kênh | 688 |
| | Tích chập 1 chiều, cửa sổ 5, bước 2, ReLU | 16 -> 24 | 1 944 |
| | Tích chập 1 chiều, cửa sổ 5, bước 2, ReLU | 24 -> 32 | 3 872 |
| | Gộp theo thời gian: trung bình và lớn nhất; ghép vectơ tổng | 32 -> 78 | 0 |
| Mỗi nhánh | Tầng đầy đủ, ReLU | 78 -> 32 | 2 528 |
| | Tầng ra | 32 -> 13 | 429 |
| **Tổng** | thân 6 504 + 9 nhánh × 2 957 | | **33 117** |

Khi bay chỉ tính thân và 2 nhánh. Bộ nhớ khoảng 130 kB. Gộp theo thời gian cho phép chuỗi dài ngắn tuỳ ý; tầm nhìn của tầng tích chập cuối khoảng 7 s, đủ thấy một cơn gió giật.

Huấn luyện: cả mạng cùng lúc, với đúng phép trộn ở trên; mỗi nhánh chỉ nhận tín hiệu sửa từ các chuyến có gió trong dải của nó, thân chung học từ mọi chuyến.

**Ra** (13 số) và ràng buộc an toàn:

| Đầu ra | Kích thước | Công thức | Giới hạn |
|---|---|---|---|
| độ dịch $\Delta$ | 6 | $\hat\theta = \hat\theta_{LS} + 2\,\sigma_{LS} \odot \tanh(\Delta)$ | không dịch quá 2 lần độ bất định của chính Khối 1 |
| hệ số nới $s$ | 6 | $\Sigma = D\,P_{LS}\,D,\ D = \mathrm{diag}(e^{s})$, $s \in [\ln 0{,}5,\ \ln 8]$ | giữ nguyên tương quan của Khối 1 |
| tốc độ đổi của gió $q_w$ | 1 | $q_w = 0{,}01 + \mathrm{softplus}(\cdot)$, chặn trên 0,5 m/s/√s | |

Khi mạng trả về 0 ở mọi đầu ra thì $\hat\theta = \hat\theta_{LS}$, $\Sigma = P_{LS}$: đúng bằng không có AI.

**Chốt an toàn.** Nếu đầu vào ra ngoài khoảng đã thấy khi huấn luyện (phần dư RMS, dải tốc độ khí, thời lượng), bỏ qua AI và dùng Khối 1 với hệ số nới cố định.

**Huấn luyện** (ngoại tuyến, chỉ gió Dryden trong mô phỏng `sim/quad.py`):
- Ngẫu nhiên hoá: gió nền 0–10 m/s, cường độ và thang dài của rối, hệ số cản ±30 %, độ lệch cảm biến, thời lượng 30–300 s, hình bay.
- Nhãn: $k, b$ thật; gió thật (trung bình 10 s) tại các thời điểm $\tau \in \{0, 15, 30, 60, 120\}$ s sau khi hết bay hình.
- Hàm mất mát (hợp lý cực đại Gauss), $e_\tau = w(\tau) - \hat w$:

$$\mathcal L = \sum_\tau \Big[ e_\tau^\top S_\tau^{-1} e_\tau + \log\det S_\tau \Big] + e_{kb}^\top \Sigma_{kb}^{-1} e_{kb} + \log\det\Sigma_{kb}, \qquad S_\tau = \Sigma_{w} + q_w^2\,\tau\,I \tag{A2}$$

  $\Sigma_w$ là độ bất định của gió ngay lúc bàn giao, $q_w$ là tốc độ nó lớn lên. Mạng bị phạt cả khi quá tự tin lẫn khi quá dè dặt.
- Gió đo thật (MoTUS, PIANO, Hartheim) chỉ dùng để kiểm tra.
- Số mẫu: dự kiến 20 000 chuyến huấn luyện + 2 000 kiểm tra, gió nền rải đều 0–10 m/s nên mỗi nhánh thấy khoảng 4 000 chuyến; chốt bằng đường cong học (2 000, 5 000, 10 000, 20 000).
- Dải gió nền: mỗi chuyến một mức gió nền, gió dao động quanh mức đó; mức gió nền thay đổi giữa các chuyến (0–10 m/s). Mạng nhận mức gió do Khối 1 đo làm đầu vào, nên không phải đoán hôm đó gió mạnh hay yếu.
- Phép thử kiến trúc: so mạng chia nhánh theo dải gió với mạng một nhánh duy nhất (cùng dữ liệu, cùng thân), theo từng dải gió. Nếu chia nhánh không hơn thì báo đúng như vậy.

**Chi phí khi bay:** một lần suy luận (thân + 2 nhánh), cỡ vài chục mili giây trên vi điều khiển (ước lượng, chưa đo); bộ nhớ khoảng 130 kB.

## 3. Khối 3: bàn giao cho bộ lọc nền

Lúc bắt đầu bay mù, làm đúng một lần:

| Việc | Chi tiết |
|---|---|
| Thêm 4 trạng thái hằng vào bộ lọc | $k_x, k_y, b_x, b_y$, nhiễu quá trình bằng 0 |
| Đặt giá trị | $[w, k, b] \leftarrow \hat\theta$ |
| Đặt hiệp phương sai của khối 6 trạng thái này | $\leftarrow \Sigma$ (đủ 6×6, vì sai số của gió và của hệ số cản bù nhau) |
| Đặt nhiễu quá trình của gió | $\leftarrow q_w$ (bộ lọc nền dùng số cố định 0,05) |
| Phép đo lực cản của bộ lọc | đổi sang (A1), dùng $k, b$ là trạng thái |

**Vào:** $\hat\theta$ (6), $\Sigma$ (6×6), $q_w$ (1). **Ra:** bộ lọc nền đã nạp, 4 trạng thái thêm.

## 4. Khối 4: bay mù

Bộ lọc nền chạy như thường nhưng không có GNSS:
- dự đoán bằng gia tốc kế và con quay;
- khí áp kế giữ độ cao, la bàn giữ hướng;
- **phép đo lực cản (A1)** sửa vận tốc: từ $a$ suy ra $u$, cộng gió $\hat w$ ra vận tốc đất;
- gió vẫn là trạng thái của bộ lọc và vẫn được cập nhật. Gia tốc kế cho hai thứ cùng lúc: cộng dồn gia tốc cho biết vận tốc đất đổi bao nhiêu (ngắn hạn), lực cản cho biết tốc độ khí. Hiệu của hai cái là gió. Nên **gió đổi nhanh (vài giây tới vài chục giây) vẫn theo được**; **gió đổi chậm (cỡ phút)** thì lẫn với độ trôi của gia tốc kế và không tách được. Ranh giới nhanh/chậm phụ thuộc chất lượng cảm biến, phải đo bằng mô phỏng.

**Đổi nhánh khi bay mù** (ý của tác giả, 2026-12-06). Mỗi nhánh của Khối 2 có thêm một giá trị $q_w$ đặc trưng cho dải gió của nó. Khi gió do bộ lọc ước lượng $\lVert\hat w(t)\rVert$ chuyển sang dải khác thì trộn lại hai nhánh kề theo cùng công thức $\alpha_j(W)$ và cập nhật $q_w$. Phần dịch nghiệm $\Delta$ và hệ số nới $s$ chỉ dùng một lần lúc bàn giao, không tính lại. Giới hạn: càng bay mù lâu thì $\hat w$ càng kém tin, nên việc đổi nhánh chỉ đáng tin ở đoạn đầu; phải thử xem có lợi không (so với giữ nguyên nhánh).

**Ra:** vị trí ước lượng $\hat p(t)$ và độ bất định $\sigma_p(t)$. Từ $\sigma_p$ máy bay tự biết khi nào sai số có thể vượt nửa hành lang.

## 5. Các phép so sánh để tách đóng góp

| Kí hiệu | Cấu hình | Trả lời câu hỏi |
|---|---|---|
| S0 | bộ lọc nền, không quay ra | mốc thấp nhất |
| S1 | quay ra, bay hình, chỉ bộ lọc nền (gió 2 trạng thái, hệ số cản cố định) | bay hình có lợi không |
| S2 | S1 + Khối 1, 3, 4 (không AI, $q_w$ = 0,05) | bộ quan sát thêm được gì |
| S3 | S2 + nới $P_{LS}$ theo tương quan phần dư (công thức, không AI) | đối thủ cổ điển của AI |
| S4 | S2 + Khối 2 | AI thêm được gì so với S3 |
| S5 | biết đúng $\theta$ và gió tương lai | trần trên |

## 6. Rủi ro đã biết

- Dự án trước cho thấy riêng việc học tốc độ đổi của gió chỉ thêm khoảng 5 %. Nếu S4 không hơn S3 rõ rệt thì kết luận trung thực là AI không cần, và đóng góp chính là S1–S2.
- Dryden là gió dừng quanh một giá trị trung bình; gió thật có đổi dần cả giờ. Khoảng cách này là thứ phép thử trên gió thật đo.
- (A1) dùng cản bậc hai theo bài về SK8; ở tốc độ thấp cản của quadrotor gần bậc nhất (van Baasbank). Có thể phải thêm số hạng bậc nhất cố định.
