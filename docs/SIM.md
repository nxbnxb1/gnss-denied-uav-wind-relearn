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

## Bay thử hình lượn quét tốc độ (120 s, bỏ 5 s đầu)

| Gió nền | Tốc độ đặt | Tốc độ bay được | Sai tốc độ RMS | Lệch vị trí RMS / lớn nhất | Nghiêng lớn nhất | Rotor lớn nhất |
|---|---|---|---|---|---|---|
| 0 m/s | 2–14 m/s | 2,0–14,3 | 0,42 m/s | 1,7 / 2,5 m | 44° | 51 % |
| 2 m/s | 2–13 | 1,9–13,3 | 0,41 | 1,6 / 3,4 | 45° | 52 % |
| 5 m/s | 2–10,5 | 1,7–10,9 | 0,44 | 1,3 / 2,4 | 43° | 51 % |
| 8 m/s | 2–6,5 | 1,5–7,0 | 0,61 | 1,3 / 2,4 | 45° | 51 % |

Hình quét tốc độ bay được thật: giới hạn là góc nghiêng (lực cản), rotor mới dùng nửa lực tối đa.

## Chưa có

Cảm biến có sai số, bộ lọc EKF, bộ quan sát, gió thật, pha mất GNSS và bay mù.
