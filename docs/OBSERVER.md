# Bộ quan sát và mô-đun AI

Bản 0.1, 2026-12-06. Đây là phần lõi của nghiên cứu. Mục nào ghi "đề xuất" là chưa chốt.

Ký hiệu: $v$ vận tốc đất (hệ bắc–đông), $w$ gió nền ngang, $R(\psi)$ ma trận xoay thân → đất theo hướng mũi $\psi$, $u = R^\top (v - w)$ vận tốc khí trong hệ thân, $a$ lực riêng ngang do gia tốc kế đo (hệ thân), $b$ độ lệch gia tốc kế, $m$ khối lượng.

## 1. Bộ lọc nền: PX4 EKF2 (đã đọc mã nguồn, nhánh main, 2026-12-06)

File `src/modules/ekf2/EKF/aid_sources/drag/drag_fusion.cpp`, `params_drag.yaml`, `params_wind.yaml`, `covariance.cpp`.

**Phép đo.** Với multirotor, lực đẩy nằm dọc trục z thân, nên lực riêng ngang trong hệ thân chỉ còn lực cản:

$$\hat a_i = -\tfrac12\,\frac{\rho}{B_i}\,u_i\,\lVert u\rVert \;-\; M\,u_i , \qquad i\in\{x,y\}$$

- $B_i$ = `EKF2_BCOEF_X/Y` (hệ số đạn đạo, mặc định 100 kg/m²): cản thân, bậc hai.
- $M$ = `EKF2_MCOEF` (mặc định 0,15 1/s, hiệu chỉnh theo $\sqrt{\rho/\rho_0}$): cản rotor, bậc nhất.
- Innovation: $\hat a_i - (a_i - b_i)$; nhiễu đo `EKF2_DRAG_NOISE` = 2,5 (m/s²)²; cổng loại 5σ; hai trục hợp nhất tuần tự.

**Trạng thái liên quan.** Gió $w$ (2 thành phần) và độ lệch gia tốc kế $b$ là trạng thái. **Hệ số cản $B_i$, $M$ là tham số cố định, không được ước lượng.**

**Mô hình gió.** Bước ngẫu nhiên: $P_{ww} \mathrel{+}= q_w^2\,\Delta t$ với $q_w$ = `EKF2_WIND_NSD` = 0,05 m/s/√s cố định, chỉ cộng khi phương sai còn dưới mức ban đầu.

**Ba chỗ yếu mà phần mở rộng nhắm vào:**
1. Hệ số cản sai thì gió ước lượng sai theo, và không tự sửa được.
2. Nhiễu quá trình của gió $q_w$ cố định, không theo mức rối thực tế.
3. Khi bay thẳng giữ hướng, gió và độ lệch gia tốc kế không tách được (mục 2).

## 2. Mô hình dùng để phân tích và điều kiện quan sát được

Dùng cản bậc nhất theo trục thân, $C = \mathrm{diag}(c_x, c_y)$ [1/s]:

$$a = -C\,R^\top(\psi)\,(v - w) + b + \varepsilon \tag{1}$$

Ẩn số: $\theta = [\,w_N,\ w_E,\ c_x,\ c_y,\ b_x,\ b_y\,]$. Vận tốc $v$ lấy từ GNSS, $\psi$ từ từ kế.

Viết riêng từng trục thân $i$, với $r_i(\psi)$ là hàng thứ $i$ của $R^\top$:

$$a_i = -c_i\, r_i(\psi)\,v \;+\; r_i(\psi)\,\underbrace{(c_i w)}_{g_i} \;+\; b_i \tag{2}$$

Từ (2) đọc ra ngay điều kiện:

| Chuyển động | Hệ quả |
|---|---|
| $\psi$ và $v$ đều hằng (bay thẳng giữ hướng) | Mỗi trục chỉ có 1 phương trình cho 4 ẩn. Chỉ biết tổng $-c_i r_i v + r_i g_i + b_i$. |
| $v$ đổi, $\psi$ hằng | Tách được $c_i$. Còn $r_i g_i + b_i$ dính nhau: **gió và độ lệch gia tốc kế không tách được**. |
| $\psi$ đổi, $v = 0$ (treo, xoay mũi) | Tách được $b_i$ và tích $g_i = c_i w$. **Không tách được $c_i$ khỏi độ lớn gió.** |
| $\psi$ đổi và $v$ đổi | Tách được cả ba nhóm. |

Vậy hình bay phải có **cả đổi hướng mũi lẫn đổi vận tốc khí**. Điều này khớp với các bài đã đọc: Abeywardena 2014 (gió dính độ lệch), Shastry & Paley 2023 (hệ số cản không quan sát được ở tốc độ 0), Johansen 2015 (giữ tư thế thì thiếu hạng), Leishman 2014 (cần gia tốc).

Lưu ý: sai số góc nghiêng $\delta\phi$ đưa trọng lực vào trục ngang một lượng $g\,\delta\phi$, hành xử giống $b$. Trong (1), $b$ là tổng của độ lệch gia tốc kế và phần này.

## 3. Ước lượng cổ điển cho pha C (bình phương tối thiểu, dạng đóng)

Phương trình (2) **tuyến tính** theo $\beta_i = [\,c_i,\ g_{i,N},\ g_{i,E},\ b_i\,]$. Với các mẫu $k = 1..n$ trong cửa sổ:

$$a_{i,k} = \underbrace{[\,-r_i(\psi_k)v_k,\ \ r_i(\psi_k),\ \ 1\,]}_{\phi_{i,k}^\top}\,\beta_i + \varepsilon_{i,k}, \qquad \hat\beta_i = (\Phi_i^\top \Phi_i)^{-1}\Phi_i^\top a_i \tag{3}$$

Rồi $\hat w = \hat g_i / \hat c_i$ từ mỗi trục, gộp hai trục theo trọng số nghịch phương sai. Hiệp phương sai của $\hat\theta$ lấy từ $\sigma^2(\Phi^\top\Phi)^{-1}$ qua phép biến đổi $g \mapsto g/c$.

Hai điểm phải xử lý:
- **Nhiễu không trắng.** $\varepsilon$ chủ yếu là gió giật đi qua $C$, có tương quan theo thời gian. Phương sai phải chia cho số mẫu độc lập $n_\text{eff} \approx T / (2\tau)$ chứ không phải $n$.
- **Cản bậc hai.** Khi có thêm số hạng $\lVert u\rVert u$, (3) hết tuyến tính; dùng nghiệm (3) làm điểm đầu cho Gauss–Newton.

## 4. Cận Cramér–Rao và liên hệ với quãng đường bay mù

**Thông tin Fisher** của một cửa sổ, từ (1), với $H_k = \partial a_k/\partial\theta = [\,C R_k^\top,\ -\mathrm{diag}(u_k),\ I\,]$:

$$J = P_0^{-1} + \sum_k H_k^\top \Sigma_\varepsilon^{-1} H_k, \qquad \mathrm{cov}(\hat\theta) \succeq J^{-1} \tag{4}$$

**Từ sai số tham số sang tốc độ trôi.** Ở pha D không có GNSS, vận tốc được suy từ lực cản: $\hat v = \hat w + R\,\hat u$, với $\hat u = -\hat C^{-1}(a - \hat b)$. Lấy vi phân:

$$\delta v = \underbrace{[\,I,\ \ -R\,\mathrm{diag}(u/c),\ \ R\,C^{-1}\,]}_{G(\psi_D,\,u_D)}\ \delta\theta, \qquad \sigma_\text{trôi}^2 = \mathrm{tr}\big(G\,J^{-1}G^\top\big) \tag{5}$$

**Quãng đường dự đoán** khi sai số vận tốc gần hằng: $L^*_W \approx V \cdot (W/2) / \sigma_\text{trôi}$.

Hệ quả quan trọng của (5): thứ quyết định quãng đường là **tổ hợp** $G\,\delta\theta$, không phải sai số từng tham số riêng lẻ. Sai số gió và sai số độ lệch có thể lớn mà triệt tiêu nhau ở đúng hướng bay vào. Vì vậy kết quả pha C phải được đưa vào bộ lọc **kèm ma trận hiệp phương sai đầy đủ**, không chỉ các phương sai riêng.

**Tính thử** (`scripts/observability.py`; gió nền 5 m/s, gió giật σ = 1 m/s với τ = 10 s, bay vào 5 m/s, W = 100 m). Đây là cận lý thuyết với gió nền hằng, chưa phải mô phỏng:

| Hình bay | L* dự đoán sau 30 s | 60 s | 120 s | 300 s |
|---|---|---|---|---|
| thẳng, giữ hướng | 55 m | 55 | 56 | 56 |
| tròn, mũi giữ nguyên | 59 | 62 | 63 | 64 |
| treo + xoay mũi | 118 | 147 | 175 | 204 |
| đi-về 2 đường vuông góc, 3 tốc độ | 105 | 154 | 256 | 435 |
| số tám + quét mũi | 123 | 168 | 230 | 358 |
| vuông, mũi theo cạnh | 88 | 202 | 280 | 437 |
| tròn, mũi theo tiếp tuyến | 122 | 199 | 278 | 438 |

Đọc bảng:
- Không đổi hướng mũi thì gần như không học được gì, dù bay bao lâu.
- Treo và xoay mũi tốt lúc đầu nhưng chững lại, vì không tách được hệ số cản.
- Hình tròn mũi theo tiếp tuyến là hình đơn giản nhất mà đạt mức cao nhất.
- Giá trị tuyệt đối phụ thuộc các giả định chưa có nguồn (σ gió giật, τ, sai số vận tốc GNSS, tiên nghiệm). Chỉ nên tin thứ hạng, và phải kiểm lại bằng mô phỏng.

## 5. Mô-đun AI (đề xuất)

**Vai trò.** Bình phương tối thiểu ở mục 3 coi gió nền là hằng và nhiễu là Gauss. Gió thật thì không vậy. Mô-đun AI sửa ba thứ mà công thức đóng không làm được:
1. hiệu chỉnh ước lượng $\hat\theta_{LS}$ khi gió có xu thế trong cửa sổ;
2. cho hiệp phương sai trung thực (tính cả tương quan và mức rối);
3. cho nhiễu quá trình của gió $q_w$ để bộ lọc dùng ở pha D, thay cho giá trị cố định 0,05.

**Đích dự đoán.** Không phải gió trung bình trong cửa sổ, mà là gió trung bình **trong khoảng $T_D$ sắp tới**, vì đó mới là thứ quyết định độ trôi. Khi huấn luyện với Dryden thì biết trước giá trị này.

**Đầu vào** (5 Hz, cửa sổ tới 300 s, chuẩn hoá bằng hằng số cố định):
- $a_x, a_y$; $R^\top v$ (2); $\sin\psi, \cos\psi$;
- phần dư của bình phương tối thiểu $e_k = a_k - \phi_k^\top\hat\beta$ (2);
- vectơ toàn cục: $\hat\theta_{LS}$, đường chéo $J^{-1}$, độ dài cửa sổ.

**Kiến trúc.** 1D-CNN 3 tầng (16–32 kênh) → gộp trung bình và độ lệch chuẩn theo thời gian → ghép vectơ toàn cục → MLP 2 tầng. Mục tiêu dưới 50 nghìn tham số. Chỉ suy luận một lần ở cuối pha C.

**Đầu ra** dạng phần dư quanh nghiệm vật lý:

$$\hat\theta = \hat\theta_{LS} + S\,\Delta_\text{NN}, \qquad \Sigma = L L^\top, \qquad q_w = \mathrm{softplus}(\cdot) \tag{6}$$

$S$ là thang cố định theo từng tham số; $L$ là ma trận tam giác dưới 6×6 (đường chéo qua softplus). Khi $\Delta_\text{NN} = 0$ thì mô-đun trả lại đúng nghiệm cổ điển, nên trường hợp xấu nhất không tệ hơn baseline cổ điển nếu $\Sigma$ đúng.

**Hàm mất mát** (hợp lý cực đại Gauss, cộng số hạng cho độ trôi):

$$\mathcal L = \tfrac12 (\theta - \hat\theta)^\top \Sigma^{-1} (\theta - \hat\theta) + \tfrac12 \log\det\Sigma \;+\; \lambda\,\Big[\tfrac{\lVert \delta v_D\rVert^2}{s_D^2} + \log s_D^2\Big] \tag{7}$$

Trong đó $\delta v_D$ là sai số vận tốc thật ở pha D tính theo (5) với $\hat\theta$, và $s_D^2 = \mathrm{tr}(G\Sigma G^\top) + q_w^2 T_D$ là phương sai mô-đun tự dự đoán. Số hạng thứ hai buộc mô-đun tối ưu đúng thứ mình cần: tổ hợp $G\,\delta\theta$ và độ bất định của nó.

**Huấn luyện.** Chỉ dữ liệu mô phỏng với gió Dryden. Ngẫu nhiên hoá rộng: gió nền, cường độ và thang độ dài rối, hệ số cản (±30 %), độ lệch cảm biến, hình bay, tốc độ, thời lượng. Không dùng gió đo thật.

**Đưa vào bộ lọc.** Một phép cập nhật Kalman với phép đo giả $z = \hat\theta$, $R = \Sigma$, $H$ chọn các trạng thái $[w, b]$ cùng hệ số cản (hệ số cản được thêm vào làm trạng thái của bộ lọc nền). Sau đó đặt nhiễu quá trình của gió bằng $q_w$.

**Phép so sánh cô lập đóng góp của AI:** cùng hình bay, cùng dữ liệu; (a) chỉ $\hat\theta_{LS}$ với hiệp phương sai công thức; (b) $\hat\theta_{LS}$ với $n_\text{eff}$ hiệu chỉnh tay; (c) mô-đun AI.

## 6. Việc tiếp theo

- Kiểm thứ hạng ở mục 4 bằng mô phỏng 6 bậc tự do.
- Thay cản bậc nhất bằng mô hình có cả hai số hạng như PX4, xem thứ hạng có đổi không.
- Tìm nguồn cho σ gió giật, τ và sai số vận tốc GNSS.
- Tài liệu đang đọc để đối chiếu công thức: Chen và cộng sự (so sánh bộ lọc phi tuyến), Schiano và cộng sự, Allison và cộng sự (học máy), KalmanNet, Wetz và cộng sự. Kết quả sẽ thêm vào mục 7.
