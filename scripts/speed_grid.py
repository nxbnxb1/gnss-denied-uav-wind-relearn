"""Lưới tốc độ (lý thuyết): bay hình nhanh hay chậm, bay mù nhanh hay chậm.

Dùng cận Cramér–Rao của scripts/observability.py cho pha C (hình tròn, mũi theo tiếp tuyến, 120 s), rồi tính
quãng đường bay mù L* = V_D * T*, với T* là lúc sai số vị trí RMS chạm W/2:

    e(T)^2 = T^2 * tr(G P G^T)  +  2 * q^2 * T^3 / 3
             (sai số tham số)      (gió đổi chậm, bước ngẫu nhiên q cho mỗi trục)

Giả định: cản bậc nhất, gió nền hằng trong pha C, q = 0,05 m/s/sqrt(s) (mặc định EKF2_WIND_NSD của PX4).
Đây KHÔNG phải mô phỏng. Dùng: python scripts/speed_grid.py
"""
import numpy as np

import observability as ob

Q_SLOW = 0.05          # m/s/sqrt(s)
V_AIR_MAX = 14.7       # m/s, giới hạn nghiêng 45 độ (docs/CONFIG_CHECK.md)
T_PAT = 120
SPEEDS = (2.0, 5.0, 8.0, 11.0, 14.0)   # từ 2 m/s tới gần v_max = 14,7 m/s


def lstar(P, w, v_d, half_w):
    out, parts = [], []
    for psi in np.linspace(0, 2 * np.pi, 16, endpoint=False):
        R = ob.rot(psi)
        vg = v_d * np.array([np.cos(psi), np.sin(psi)])
        u = R.T @ (vg - w)
        if np.linalg.norm(u) > V_AIR_MAX:
            return None, None                      # có hướng bay vào vượt giới hạn tốc độ khí
        blocks = [np.eye(2), R @ -np.diag(u / ob.C_TRUE), R @ np.diag(1 / ob.C_TRUE)]
        G = np.hstack(blocks)
        s2 = np.trace(G @ P @ G.T)
        lo, hi = 0.0, 1e5
        for _ in range(60):
            T = (lo + hi) / 2
            lo, hi = (T, hi) if T * T * s2 + 2 * Q_SLOW ** 2 * T ** 3 / 3 < half_w ** 2 else (lo, T)
        out.append(v_d * lo)
        Gc = np.hstack([0 * blocks[0], blocks[1], 0 * blocks[2]])      # riêng phần hệ số cản
        parts.append(np.trace(Gc @ P @ Gc.T) / s2)
    return np.median(out), np.mean(parts)


if __name__ == "__main__":
    for half_w, name in ((50.0, "W = 100 m"), (100.0, "W = 200 m")):
        print(f"\n### {name}: L* dự đoán [m]\n")
        print("| Gió nền | Tốc độ bay hình | Bay mù 2 m/s | 5 m/s | 8 m/s | 11 m/s | 14 m/s |")
        print("|---|---|---|---|---|---|---|")
        for wind in (0.0, 2.0, 5.0, 8.0):
            w = wind * np.array([np.cos(0.7), np.sin(0.7)])
            for v_pat in SPEEDS:
                if v_pat + wind > V_AIR_MAX:
                    continue
                _, v, psi = ob.pattern("tròn, mũi theo tiếp tuyến", T_PAT, V=v_pat, R=max(40.0, v_pat ** 2 / 2))  # gia tốc hướng tâm <= 2 m/s^2
                P = np.linalg.inv(ob.fisher(v, psi, w))
                cells = []
                for v_d in SPEEDS:
                    L, share = lstar(P, w, v_d, half_w)
                    cells.append("–" if L is None else f"{L:.0f}")
                print(f"| {wind:.0f} m/s | {v_pat:.0f} m/s | " + " | ".join(cells) + " |")
            v_hi, _, v, psi = ob.sweep_feasible(T_PAT, w)
            P = np.linalg.inv(ob.fisher(v, psi, w))
            cells = ["–" if (L := lstar(P, w, v_d, half_w)[0]) is None else f"{L:.0f}" for v_d in SPEEDS]
            print(f"| {wind:.0f} m/s | quét 2–{v_hi:g} m/s | " + " | ".join(cells) + " |")
    print("\n### Kiểm tra vật lí của hình quét tốc độ (120 s)\n")
    print("| Gió nền | Dải tốc độ đất | Gia tốc ngang lớn nhất [m/s²] | Góc nghiêng lớn nhất [độ] | Tốc độ khí lớn nhất [m/s] | Bề rộng vùng bay [m] |")
    print("|---|---|---|---|---|---|")
    for wind in (0.0, 2.0, 5.0, 8.0):
        w = wind * np.array([np.cos(0.7), np.sin(0.7)])
        v_hi, _, v, _ = ob.sweep_feasible(T_PAT, w)
        a, tilt, um, ext = ob.physics(v, w)
        print(f"| {wind:.0f} m/s | 2–{v_hi:g} | {a:.1f} | {tilt:.0f} | {um:.1f} | {ext:.0f} |")
