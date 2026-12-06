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

**Tính thử** (`scripts/observability.py`; gió nền 5 m/s, gió giật σ = 1 m/s với τ = 10 s, sai số vận tốc GNSS 0,05 m/s, tiên nghiệm của $b$ là 0,8 m/s², bay vào 5 m/s, W = 100 m). Đây là cận lý thuyết với gió nền hằng, chưa phải mô phỏng:

| Hình bay | L* dự đoán sau 30 s | 60 s | 120 s | 300 s |
|---|---|---|---|---|
| thẳng, giữ hướng | 36 m | 36 | 36 | 36 |
| tròn, mũi giữ nguyên | 37 m | 38 | 38 | 38 |
| treo + xoay mũi | 116 m | 146 | 174 | 204 |
| đi-về 2 đường vuông góc, 3 tốc độ | 103 m | 153 | 255 | 434 |
| số tám + quét mũi | 119 m | 166 | 228 | 357 |
| vuông, mũi theo cạnh | 84 m | 200 | 278 | 435 |
| tròn, mũi theo tiếp tuyến | 118 m | 197 | 276 | 436 |

Đọc bảng:
- Không đổi hướng mũi thì gần như không học được gì, dù bay bao lâu.
- Treo và xoay mũi tốt lúc đầu nhưng chững lại, vì không tách được hệ số cản.
- Hình tròn mũi theo tiếp tuyến là hình đơn giản nhất mà đạt mức cao nhất.
- Giá trị tuyệt đối phụ thuộc các giả định chưa có nguồn (σ gió giật, τ, tiên nghiệm). Chỉ nên tin thứ hạng, và phải kiểm lại bằng mô phỏng.

## 4b. Lưới tốc độ theo lý thuyết (2026-12-06)

`scripts/speed_grid.py`. Pha C là hình tròn mũi theo tiếp tuyến, 120 s. Ở pha D sai số vị trí gồm hai phần: sai số tham số (lớn dần theo $T$) và gió đổi chậm (bước ngẫu nhiên $q$ = 0,05 m/s/√s, lớn dần theo $T^{1{,}5}$):

$$e(T)^2 = T^2\,\mathrm{tr}(G J^{-1} G^\top) + \tfrac{2}{3}\,q^2 T^3, \qquad L^* = V_D \cdot T^*,\ \ e(T^*) = W/2$$

### W = 100 m: L* dự đoán [m]

| Gió nền | Tốc độ bay hình | Bay mù 2 m/s | 5 m/s | 8 m/s | 11 m/s | 14 m/s |
|---|---|---|---|---|---|---|
| 0 m/s | 2 m/s | 115 | 203 | 205 | 199 | 194 |
| 0 m/s | 5 m/s | 89 | 286 | 341 | 311 | 284 |
| 0 m/s | 8 m/s | 68 | 241 | 459 | 502 | 449 |
| 0 m/s | 11 m/s | 58 | 192 | 407 | 629 | 673 |
| 0 m/s | 14 m/s | 53 | 165 | 338 | 582 | 801 |
| 2 m/s | 2 m/s | 110 | 211 | 227 | 225 | – |
| 2 m/s | 5 m/s | 90 | 271 | 343 | 329 | – |
| 2 m/s | 8 m/s | 70 | 238 | 441 | 500 | – |
| 2 m/s | 11 m/s | 60 | 194 | 399 | 604 | – |
| 5 m/s | 2 m/s | 106 | 217 | 246 | – | – |
| 5 m/s | 5 m/s | 91 | 262 | 348 | – | – |
| 5 m/s | 8 m/s | 72 | 236 | 426 | – | – |
| 8 m/s | 2 m/s | 106 | 218 | – | – | – |
| 8 m/s | 5 m/s | 91 | 260 | – | – | – |

### W = 200 m: L* dự đoán [m]

| Gió nền | Tốc độ bay hình | Bay mù 2 m/s | 5 m/s | 8 m/s | 11 m/s | 14 m/s |
|---|---|---|---|---|---|---|
| 0 m/s | 2 m/s | 218 | 397 | 408 | 398 | 388 |
| 0 m/s | 5 m/s | 173 | 542 | 666 | 617 | 567 |
| 0 m/s | 8 m/s | 134 | 466 | 870 | 976 | 889 |
| 0 m/s | 11 m/s | 115 | 377 | 783 | 1194 | 1302 |
| 0 m/s | 14 m/s | 105 | 326 | 661 | 1114 | 1519 |
| 2 m/s | 2 m/s | 209 | 412 | 450 | 449 | – |
| 2 m/s | 5 m/s | 176 | 518 | 669 | 652 | – |
| 2 m/s | 8 m/s | 138 | 461 | 840 | 972 | – |
| 2 m/s | 11 m/s | 118 | 381 | 769 | 1151 | – |
| 5 m/s | 2 m/s | 204 | 422 | 488 | – | – |
| 5 m/s | 5 m/s | 177 | 502 | 679 | – | – |
| 5 m/s | 8 m/s | 142 | 456 | 816 | – | – |
| 8 m/s | 2 m/s | 203 | 424 | – | – | – |
| 8 m/s | 5 m/s | 177 | 498 | – | – | – |

Lưới tốc độ: 2, 5, 8, 11, 14 m/s, tức từ 2 m/s tới gần tốc độ tối đa 14,7 m/s (xem dưới). Dấu "–": có hướng bay vào mà tốc độ so với không khí vượt 14,7 m/s. Bán kính vòng tròn tăng theo tốc độ để gia tốc hướng tâm không quá 2 m/s².

**Tốc độ tối đa của khung SK8** (tính từ `config/uav.toml`):
- Giới hạn nghiêng 45° (mặc định PX4): lực ngang tối đa bằng trọng lượng 77,6 N, cân bằng với lực cản ở **14,7 m/s** so với không khí.
- Nếu chỉ tính lực đẩy (dùng 80 % của 210,7 N, nghiêng 63°): 20,4 m/s.
- Nếu hệ số cản đúng theo cách viết có ½ρ (nghi vấn ở CONFIG_CHECK mục 9): 18,8 m/s thay cho 14,7 m/s.
- Tốc độ so với mặt đất tối đa = 14,7 trừ gió ngược.
- Lực cản mới được hiệu chỉnh ở 6,13–8,49 m/s; trên mức đó là ngoại suy.

Đọc bảng:
- **Bay mù nhanh thì đi xa hơn**, nếu pha C bay ở cùng tốc độ đó.
- **Mỗi cột, ô tốt nhất nằm ở hàng có tốc độ bay hình bằng tốc độ bay mù.** Sai số hệ số cản, gió và độ lệch triệt tiêu nhau tốt nhất ở đúng tốc độ khí đã hiệu chỉnh.
- Bay hình chậm rồi bay mù nhanh thì gần như không được lợi (gió 2 m/s, hàng 2 m/s: 211 → 227 → 225 m).
- Không gió: 115 m ở 2 m/s, 286 m ở 5, 459 m ở 8, 629 m ở 11, 801 m ở 14 m/s.
- Trần tốc độ do gió quyết định: gió 2 m/s thì bay mù tối đa khoảng 11 m/s; gió 5 m/s thì khoảng 8 m/s; gió 8 m/s thì khoảng 5 m/s.
- Đây là lý thuyết với cản bậc nhất. Cản thật có thêm phần bậc hai, có thể làm đổi mức lợi; phải kiểm bằng mô phỏng.

## 4c. Hình quét tốc độ, có kiểm tra vật lí (2026-12-06)

Hình bay không nên giữ một tốc độ. Hình mới "lượn quét tốc độ" (`sweep()` trong `scripts/observability.py`):

- lượn vòng liên tục, mũi theo tiếp tuyến;
- tốc độ đất dao động hình sin giữa 2 m/s và tốc độ đỉnh, chu kì 40 s;
- gia tốc hướng tâm giữ 2 m/s², nên chậm thì vòng hẹp, nhanh thì vòng rộng;
- tốc độ đỉnh được hạ dần cho tới khi cả quỹ đạo thoả: gia tốc ngang ≤ 3 m/s² (PX4 `MPC_ACC_HOR` mặc định, ghi theo trí nhớ, cần đối chiếu mã nguồn) và góc nghiêng ≤ 45° (lực đẩy ngang = m·a + lực cản bậc hai).

| Gió nền | Dải tốc độ đất | Gia tốc ngang lớn nhất | Góc nghiêng lớn nhất | Tốc độ khí lớn nhất | Bề rộng vùng bay |
|---|---|---|---|---|---|
| 0 m/s | 2–14 m/s | 2,2 m/s² | 43° | 14,0 m/s | 195 m |
| 2 m/s | 2–13 | 2,2 | 45° | 14,4 | 148 m |
| 5 m/s | 2–10,5 | 2,1 | 44° | 14,3 | 110 m |
| 8 m/s | 2–6,5 | 2,0 | 44° | 14,2 | 48 m |

L* dự đoán [m], W = 100 m, 120 s bay hình, so với hình tròn một tốc độ (tốt nhất trong các tốc độ cố định ở cột đó):

| Gió nền | Hình bay | Bay mù 2 m/s | 5 | 8 | 11 | 14 |
|---|---|---|---|---|---|---|
| 0 | quét 2–14 | 100 | 277 | 459 | 602 | 685 |
| 0 | một tốc độ, tốt nhất | 115 | 286 | 459 | 629 | 801 |
| 2 | quét 2–13 | 98 | 269 | 441 | 569 | – |
| 2 | một tốc độ, tốt nhất | 110 | 271 | 441 | 604 | – |
| 5 | quét 2–10,5 | 96 | 263 | 414 | – | – |
| 5 | một tốc độ, tốt nhất | 106 | 262 | 426 | – | – |
| 8 | quét 2–6,5 | 100 | 260 | – | – | – |
| 8 | một tốc độ, tốt nhất | 106 | 260 | – | – | – |

Nhận xét: một hình quét duy nhất đạt 85–100 % mức tốt nhất ở mọi tốc độ bay mù, không cần biết trước sẽ bay mù ở tốc độ nào. Hình một tốc độ chỉ tốt khi khớp tốc độ bay mù, lệch thì mất tới một nửa. Hạn chế: Fisher vẫn dùng cản bậc nhất; cần mô phỏng để xác nhận.

Bảng trên hạ tốc độ đỉnh theo gió đã biết. Thực tế không biết trước gió: dùng một lệnh 2–14 m/s cho mọi ngày, máy bay tự chậm lại khi ngược gió; kết quả gần như bằng (docs/SIM.md).

## 5. Mô-đun AI (đề xuất)

> Bản mới hơn, có đủ vào/ra từng khối: [ARCHITECTURE.md](ARCHITECTURE.md). Phần dưới giữ lại làm lịch sử.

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

## 6. Đối chiếu với tài liệu (đã đọc toàn văn, 2026-12-06)

Các con số dưới đây cần mở PDF kiểm lại trước khi trích dẫn.

| Bài | Trạng thái và phép đo | Mô hình cản | Hệ số cản | Độ lệch gia tốc kế | Độ bất định | Kết quả |
|---|---|---|---|---|---|---|
| PX4 EKF2 (mã nguồn) | gió, độ lệch là trạng thái; đo lực riêng ngang | bậc hai + bậc nhất | tham số cố định | trạng thái | hiệp phương sai EKF, $q_w$ cố định | – |
| Chen, Revard, Bai, Jacob, "Comparison of Nonlinear Filters for Quadcopter Wind Estimation" | $(x, v_r, q, v_w)$; đo vị trí GPS, gia tốc kế, từ kế; không dùng vận tốc GPS | bậc hai, hệ thân: $f_d = -\tfrac12\rho D\lVert v_r\rVert v_r$ | hiệu chỉnh trước bằng hồi quy, cần máy đo gió | giả định đã hiệu chỉnh hết | hiệp phương sai EKF | bay thật, treo: RMSE gió ngang 1,0–1,5 m/s; EKF bất biến tốt nhất về trung bình |
| Wetz, Wildmann, Beyrich, AMT 14 (2021) | không có bộ lọc; đảo đại số từ góc chúc | bậc hai, diện tích cản phụ thuộc góc chúc: $c_dA = 0{,}03 - 0{,}047\,\theta$ | hiệu chỉnh với tháp đo gió | không xét; lệch góc lắp tới ±4,3° | không | treo: 0,25 m/s (trung bình 10 phút), 0,35 m/s (2 phút) |
| van Baasbank, luận văn TU Delft 2023 | lọc hạt 15 trạng thái, hệ số cản là trạng thái | bậc nhất tốt ở tốc độ khí thấp, bậc hai tốt từ khoảng 13 m/s | chỉnh lại theo máy đo gió; khác nhau giữa treo và bay (0,14 / 0,55 / 1,70) | không có | lọc hạt | 0,4–3,0 m/s; kém khi bay xuôi gió |
| Schiano và cộng sự, IMAV 2014 | không có bộ ước lượng | bậc hai, đo trong hầm gió, cánh quạt không quay | $c_dA$ 0,012–0,015 m², đổi theo hướng mũi | – | – | chỉ là số đo lực cản |
| Allison, Bai, Jayaraman, arXiv:1907.05720 | LSTM 2×100 (khoảng 122 nghìn tham số), chạy độc lập; vào: vị trí, góc nghiêng, cửa sổ 1 s | ẩn trong trọng số | ẩn trong trọng số | không | không | mô phỏng; huấn luyện gió hằng từng đoạn, thử trên Dryden và LES; mỗi kiểu quỹ đạo phải một mạng riêng |
| Revach và cộng sự, KalmanNet, arXiv:2107.10043 | GRU thay phần tính hệ số khuếch đại Kalman | – | – | – | **bỏ hẳn hiệp phương sai** | bằng hoặc hơn EKF khi mô hình sai; bản nhỏ khoảng 25 nghìn tham số |

**Chỗ trống mà thiết kế ở mục 3–5 lấp:**
1. Chưa bài nào ước lượng **đồng thời** gió, hệ số cản và độ lệch gia tốc kế mà không cần máy đo gió tham chiếu. Tất cả đều cố định hệ số cản từ trước hoặc bỏ qua độ lệch.
2. Chưa mô-đun học máy nào **trả về độ bất định**. Allison chạy độc lập, KalmanNet bỏ hiệp phương sai. Thiết kế ở đây giữ nguyên EKF và chỉ đưa vào một phép đo giả có hiệp phương sai.
3. Chưa bài nào nối sai số tham số với **độ trôi khi bay mù** như công thức (5).

**Điều chỉnh thiết kế rút từ tài liệu:**
- **Mô hình cản phải có cả hai số hạng** $c_1 u + c_2\lVert u\rVert u$ (van Baasbank; PX4 cũng vậy). Mục 2–4 mới dùng bậc nhất để có nghiệm đóng; bước sau phải mở rộng.
- **Tiên nghiệm của $b$ phải rộng.** Lệch góc lắp 4,3° tương đương $g\sin 4{,}3° \approx 0{,}74$ m/s² (Wetz), lớn hơn dung sai gia tốc kế. Đã đặt 0,8 m/s².
- **Sai số vận tốc GNSS** NEO-M8N: 0,05 m/s (Wetz, Bảng B1). Đã dùng trong tính toán.
- **Không dùng mô hình lực đẩy cho kênh ngang.** Bản đồ PWM → lực đẩy chỉ chính xác khoảng 10 % (van Baasbank). Dùng lực riêng ngang của gia tốc kế như (1) thì lực đẩy không xuất hiện.
- **Đặc trưng đầu vào cho mạng:** dùng phần dư và hiệu sai phân thay vì giá trị thô (KalmanNet cho thấy đây là thứ giúp mạng dùng được trên chuỗi dài hơn lúc huấn luyện). Mục 5 đã dùng phần dư của bình phương tối thiểu.
- **Huấn luyện trên gió tổng hợp đơn giản có chuyển được sang gió khác** (Allison: gió hằng từng đoạn → Dryden, LES), nhưng mạng phụ thuộc kiểu quỹ đạo. Vì vậy phải ngẫu nhiên hoá hình bay, tốc độ, thời lượng khi huấn luyện, hoặc mỗi hình một mạng.
- **Mức chuẩn để so:** bộ lọc có hệ số cản hiệu chỉnh sẵn đạt RMSE gió 1,0–1,5 m/s khi treo (Chen).

## 7. Việc tiếp theo

- Kiểm thứ hạng ở mục 4 bằng mô phỏng 6 bậc tự do.
- Mở rộng (1)–(5) sang mô hình cản hai số hạng; xem thứ hạng hình bay có đổi không.
- Tìm nguồn cho σ gió giật và τ (lấy từ chính 3 bộ gió đo thật, phần phát triển).
- Đọc Klein và cộng sự (ICASSP 2022) về lấy hiệp phương sai từ KalmanNet; đọc bài EKF bất biến của Chen, Bai, Taylor (ACC 2022).
- Cài EKF bất biến của Chen làm một phương pháp so sánh.
