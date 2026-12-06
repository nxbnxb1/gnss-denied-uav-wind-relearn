"""Cận Cramér–Rao cho pha C: mỗi hình bay cho bao nhiêu thông tin về gió, hệ số cản, độ lệch gia tốc kế,
và sai số đó thành tốc độ trôi bao nhiêu khi bay mù ở pha D. Công thức: docs/OBSERVER.md mục 2–4.

Đây là cận lý thuyết với gió nền hằng và lực cản tuyến tính, KHÔNG phải kết quả mô phỏng.
Dùng: python scripts/observability.py
"""
import numpy as np

# --- tham số (config/uav.toml; các giá trị "giả định" chưa có nguồn, xem docs/OBSERVER.md) ----
M = 7.910
C_TRUE = np.array([2.74, 1.44]) / M      # 1/s, lực cản tuyến tính trục thân x, y chia khối lượng
SIG_GUST = 1.0                           # m/s, độ lệch chuẩn gió giật (giả định)
TAU_GUST = 10.0                          # s, thời gian tương quan của gió giật (giả định)
SIG_VGNSS = 0.05                         # m/s, sai số vận tốc GNSS NEO-M8N (Wetz 2021, Bảng B1)
SIG_ACC = 0.02                           # m/s^2, nhiễu gia tốc kế sau lọc (giả định, nhỏ)
PRIOR = np.array([10, 10, 0.3 * C_TRUE[0], 0.3 * C_TRUE[1], 0.8, 0.8])    # sigma tiên nghiệm: gió, c, b (b gồm cả lệch góc lắp, Wetz 2021)
FS = 5.0                                 # Hz, tần số mẫu của pha C
V_IN, W_HALF = 5.0, 50.0                 # tốc độ bay vào; nửa bề rộng hành lang (W = 100 m)
G0 = 9.81
D2X = 0.36                               # N s^2/m^2, cản bậc hai trục x (config/uav.toml), dùng để kiểm tra góc nghiêng
TILT_MAX = np.deg2rad(45)                # PX4 MPC_TILTMAX_AIR mặc định
A_HOR = 3.0                              # m/s^2, gia tốc ngang tối đa khi bay tự động (PX4 MPC_ACC_HOR mặc định)
A_TURN = 2.0                             # m/s^2, gia tốc hướng tâm dùng khi lượn


def rot(psi):
    """Thân -> đất (chỉ xoay quanh trục đứng)."""
    c, s = np.cos(psi), np.sin(psi)
    return np.array([[c, -s], [s, c]])


def pattern(name, T, V=5.0, R=40.0, yaw_rate=np.deg2rad(30)):
    """Trả về t, vận tốc đất v (n,2), hướng mũi psi (n)."""
    t = np.arange(0, T, 1 / FS)
    om = V / R
    if name == "thẳng, giữ hướng":
        v, psi = np.tile([V, 0.0], (len(t), 1)), np.zeros_like(t)
    elif name == "treo + xoay mũi":
        v, psi = np.zeros((len(t), 2)), yaw_rate * t
    elif name == "tròn, mũi theo tiếp tuyến":
        psi = om * t
        v = V * np.stack([np.cos(psi), np.sin(psi)], 1)
    elif name == "tròn, mũi giữ nguyên":
        v, psi = V * np.stack([np.cos(om * t), np.sin(om * t)], 1), np.zeros_like(t)
    elif name == "số tám + quét mũi":
        ph = om * t                       # lemniscate Gerono, quét mũi ±180 độ
        v = V * np.stack([np.cos(ph), np.cos(2 * ph)], 1) / np.sqrt(2)
        psi = np.pi * np.sin(yaw_rate / np.pi * t)
    elif name == "vuông, mũi theo cạnh":
        k = (np.floor(t * V / (2 * R)) % 4).astype(int)
        psi = k * np.pi / 2
        v = V * np.stack([np.cos(psi), np.sin(psi)], 1)
    elif name == "đi-về 2 đường vuông góc, 3 tốc độ":
        leg = 20.0                        # mỗi chặng 20 s: hướng 0,180,90,270 x tốc độ 2,5,8
        k = np.floor(t / leg).astype(int)
        psi = np.array([0, np.pi, np.pi / 2, -np.pi / 2])[k % 4]
        sp = np.array([2.0, 5.0, 8.0])[(k // 4) % 3]
        v = sp[:, None] * np.stack([np.cos(psi), np.sin(psi)], 1)
    elif name == "lượn quét tốc độ":
        return sweep(T, 2.0, V)
    else:
        raise ValueError(name)
    return t, v, psi


def sweep(T, v_lo, v_hi, period=40.0, FS=FS):
    """Lượn vòng, mũi theo tiếp tuyến, tốc độ dao động hình sin giữa v_lo và v_hi.
    Tốc độ quay hướng = A_TURN / V nên gia tốc hướng tâm luôn bằng A_TURN: chậm thì vòng hẹp, nhanh thì vòng rộng."""
    t = np.arange(0, T, 1 / FS)
    V = (v_hi + v_lo) / 2 - (v_hi - v_lo) / 2 * np.cos(2 * np.pi * t / period)
    psi = np.cumsum(A_TURN / V) / FS
    return t, V[:, None] * np.stack([np.cos(psi), np.sin(psi)], 1), psi


def physics(v, w):
    """Kiểm tra vật lí của một quỹ đạo: gia tốc ngang lớn nhất, góc nghiêng lớn nhất [độ], tốc độ khí lớn nhất,
    bề rộng vùng bay [m]. Góc nghiêng: lực đẩy ngang = m*a + lực cản bậc hai, lực đẩy đứng = m*g."""
    a = np.gradient(v, 1 / FS, axis=0)
    u = v - w
    un = np.linalg.norm(u, axis=1)
    need = a + (D2X / M) * un[:, None] * u
    tilt = np.degrees(np.arctan(np.linalg.norm(need, axis=1) / G0))
    pos = np.cumsum(v, 0) / FS
    return np.linalg.norm(a, axis=1)[2:-2].max(), tilt[2:-2].max(), un.max(), np.ptp(pos, 0).max()


def sweep_feasible(T, w, v_lo=2.0, v_top=14.0):
    """Hạ tốc độ đỉnh cho tới khi cả quỹ đạo nằm trong giới hạn nghiêng và gia tốc."""
    v_hi = v_top
    while v_hi > v_lo + 1:
        t, v, psi = sweep(T, v_lo, v_hi)
        a, tilt, _, _ = physics(v, w)
        if a <= A_HOR and tilt <= np.degrees(TILT_MAX):
            return v_hi, t, v, psi
        v_hi -= 0.5
    raise ValueError("gió quá mạnh")


def fisher(v, psi, w):
    """Ma trận thông tin của theta = [wN, wE, cx, cy, bx, by] từ phép đo a = -C R^T (v - w) + b."""
    C = np.diag(C_TRUE)
    # nhiễu tương đương mỗi mẫu: gió giật và sai số vận tốc GNSS đi qua C; gió giật tương quan TAU_GUST,
    # nên số mẫu độc lập giảm 2*TAU_GUST*FS lần
    var = (C_TRUE ** 2) * (SIG_GUST ** 2 * max(1.0, 2 * TAU_GUST * FS) + SIG_VGNSS ** 2) + SIG_ACC ** 2
    J = np.diag(1 / PRIOR ** 2)
    for vk, pk in zip(v, psi):
        Rt = rot(pk).T
        u = Rt @ (vk - w)
        H = np.hstack([C @ Rt, -np.diag(u), np.eye(2)])
        J += H.T @ (H / var[:, None])
    return J


def drift(J, w):
    """Tốc độ trôi RMS [m/s] ở pha D, trung bình theo hướng bay vào: dv = dw + R(C^-1 db - diag(u/c) dc)."""
    P = np.linalg.inv(J)
    out = []
    for psi in np.linspace(0, 2 * np.pi, 16, endpoint=False):
        R = rot(psi)
        u = R.T @ (V_IN * np.array([np.cos(psi), np.sin(psi)]) - w)
        G = np.hstack([np.eye(2), R @ -np.diag(u / C_TRUE), R @ np.diag(1 / C_TRUE)])
        out.append(np.trace(G @ P @ G.T))
    return np.sqrt(np.mean(out)), np.sqrt(np.diag(P))


NAMES = ["thẳng, giữ hướng", "treo + xoay mũi", "vuông, mũi theo cạnh", "tròn, mũi giữ nguyên",
         "tròn, mũi theo tiếp tuyến", "số tám + quét mũi", "đi-về 2 đường vuông góc, 3 tốc độ"]

if __name__ == "__main__":
    w = 5.0 * np.array([np.cos(np.deg2rad(40)), np.sin(np.deg2rad(40))])   # gió nền 5 m/s
    print("Gió nền 5 m/s; cận dưới của sai số (1 sigma) sau pha C dài T, và hệ quả ở pha D (W = 100 m, 5 m/s)\n")
    print("| Hình bay | T [s] | σ gió [m/s] | σ cx/cx | σ bx [m/s²] | trôi [m/s] | L* dự đoán [m] |")
    print("|---|---|---|---|---|---|---|")
    for n in NAMES:
        for T in (30, 60, 120, 300):
            _, v, psi = pattern(n, T)
            d, s = drift(fisher(v, psi, w), w)
            print(f"| {n} | {T} | {np.hypot(s[0], s[1]):.2f} | {s[2] / C_TRUE[0]:.2f} | {s[4]:.2f} | {d:.2f} | {V_IN * W_HALF / d:.0f} |")
