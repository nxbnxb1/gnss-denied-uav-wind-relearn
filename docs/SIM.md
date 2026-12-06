# Mô phỏng bay

Mã: `sim/quad.py`. Bay thử: `python scripts/fly_pattern.py` (120 s bay mất khoảng 3 s tính).

## Máy bay

- 6 bậc tự do: vị trí, vận tốc, tư thế (ma trận xoay), tốc độ quay.
- Lực: trọng lực, lực đẩy 4 rotor dọc trục đứng của thân, lực cản bậc hai trong hệ thân `F = -D2 |u| u` với `u` là vận tốc so với không khí.
- Rotor: lực đẩy đáp ứng trễ bậc nhất 0,05 s, giới hạn 0 tới 52,7 N mỗi rotor (bảng T-Motor).
- Bước tính 4 ms (250 Hz).

Hai giá trị là ƯỚC LƯỢNG, chưa có nguồn: mô-men quán tính (0,35; 0,35; 0,60 kg m²) và hằng số thời gian rotor. Chúng ảnh hưởng độ nhanh khi đổi tư thế, ít ảnh hưởng lực cản ở trạng thái ổn định.

## Bộ điều khiển

PID nhiều tầng loại chuẩn, chỉ là công cụ để bám quỹ đạo:

1. sai vị trí -> vận tốc mong muốn;
2. sai vận tốc (tỉ lệ + tích phân) + gia tốc của quỹ đạo -> lực mong muốn; giới hạn nghiêng 45°;
3. hướng lực + hướng mũi -> tư thế mong muốn -> tốc độ quay mong muốn (tối đa 220°/s);
4. sai tốc độ quay -> mô-men -> lực 4 rotor.

Mọi hệ số điều khiển là lựa chọn thiết kế. Bộ điều khiển hiện dùng trạng thái thật; khi có bộ lọc sẽ đổi sang trạng thái ước lượng.

## Bay hình khi không biết trước gió (120 s, bỏ 5 s đầu)

Gió là ngẫu nhiên và máy bay chưa biết gió khi bắt đầu bay hình, nên lệnh bay phải GIỐNG NHAU cho mọi ngày gió:
tốc độ đặt quét 2 -> 14 m/s, chỉ bám vận tốc (không kéo về vị trí). Đoạn ngược gió máy bay chạm giới hạn nghiêng 45°
và tự bay chậm lại; đoạn xuôi gió bay đủ tốc độ đặt.

| Gió nền | Tốc độ đặt | Tốc độ đất bay được | Tốc độ khí bay được | Nghiêng lớn nhất | Thời gian chạm giới hạn nghiêng | Vùng bay rộng | Rotor lớn nhất |
|---|---|---|---|---|---|---|---|
| 0 m/s | 2–14 m/s | 2,2–12,5 | 2,2–12,5 | 37° | 0 % | 187 m | 46 % |
| 2 m/s | 2–14 | 1,9–12,8 | 0,0–14,1 | 44° | 0 % | 187 m | 51 % |
| 5 m/s | 2–14 | 1,4–13,1 | 1,1–14,7 | 45° | 6 % | 182 m | 52 % |
| 8 m/s | 2–14 | 1,1–13,2 | 3,7–15,0 | 45° | 10 % | 182 m | 54 % |

L* lý thuyết [m] (W = 100 m) tính trên quỹ đạo bay được thật, so với hình lập khi biết trước gió (OBSERVER.md mục 4c):

| Gió nền | Cách lập hình bay | Bay mù 2 m/s | 5 | 8 | 11 | 14 |
|---|---|---|---|---|---|---|
| 0 m/s | không biết gió | 100 | 277 | 451 | 573 | 635 |
| 0 m/s | biết trước gió | 100 | 277 | 459 | 602 | 685 |
| 2 m/s | không biết gió | 98 | 268 | 441 | 562 | – |
| 2 m/s | biết trước gió | 98 | 269 | 441 | 569 | – |
| 5 m/s | không biết gió | 98 | 262 | 429 | – | – |
| 5 m/s | biết trước gió | 96 | 263 | 414 | – | – |
| 8 m/s | không biết gió | 98 | 259 | – | – | – |
| 8 m/s | biết trước gió | 100 | 260 | – | – | – |

Kết luận: không cần biết gió để lập hình bay; kết quả gần như bằng nhau. Khi không gió máy bay mới đạt 12,5 trong 14 m/s
đặt (bộ điều khiển bám vận tốc bị trễ, chưa bù trước lực cản), nên cột 11 và 14 m/s thấp hơn 5–7 %.

## Chưa có

Cảm biến có sai số, bộ lọc EKF, bộ quan sát, gió thật, pha mất GNSS và bay mù.
