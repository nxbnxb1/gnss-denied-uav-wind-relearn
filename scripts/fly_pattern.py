"""Bay thử hình "lượn quét tốc độ" bằng mô phỏng đầy đủ (sim/quad.py) và báo máy bay bám quỹ đạo tốt đến đâu.
Dùng: python scripts/fly_pattern.py"""
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
import observability as ob
from sim import quad

DT, T = 0.004, 120.0


def make_ref(v_hi):
    t, v, psi = ob.sweep(T + 1, 2.0, v_hi, FS=1 / DT)
    p = np.cumsum(v, 0) * DT
    a = np.gradient(v, DT, axis=0)
    return lambda s: (p[k := int(round(s / DT))], v[k], a[k], psi[k])


if __name__ == "__main__":
    print("| Gió nền | Dải tốc độ đặt | Dải tốc độ bay được | Sai tốc độ RMS [m/s] | Lệch vị trí RMS / lớn nhất [m] | Nghiêng lớn nhất [độ] | Tốc độ khí lớn nhất | Rotor lớn nhất [% lực tối đa] | Thời gian chạm giới hạn |")
    print("|---|---|---|---|---|---|---|---|---|")
    for wind in (0.0, 2.0, 5.0, 8.0):
        w2 = wind * np.array([np.cos(0.7), np.sin(0.7)])
        v_hi = ob.sweep_feasible(T, w2)[0]
        log = quad.fly(make_ref(v_hi), lambda t: np.array([*w2, 0.0]), T, DT)
        s = log["t"] > 5                                     # bỏ 5 s đầu (quá độ lúc xuất phát)
        sp = np.linalg.norm(log["v"][s, :2], axis=1)
        ev = np.linalg.norm(log["v"][s, :2] - log["v_ref"][s], axis=1)
        ep = np.linalg.norm(log["p"][s, :2] - log["p_ref"][s], axis=1)
        print(f"| {wind:.0f} m/s | 2–{v_hi:g} | {sp.min():.1f}–{sp.max():.1f} | {np.sqrt(np.mean(ev**2)):.2f} | "
              f"{np.sqrt(np.mean(ep**2)):.1f} / {ep.max():.1f} | {log['tilt'][s].max():.0f} | {log['airspeed'][s].max():.1f} | "
              f"{100 * log['f'][s].max() / quad.T_MAX:.0f} | {100 * log['sat'][s].mean():.0f} % |")
