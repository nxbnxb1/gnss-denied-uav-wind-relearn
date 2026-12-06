"""Kiểm tra tính nhất quán của config/uav.toml. Chỉ dùng thư viện chuẩn (Python >= 3.11)."""
import math
import pathlib
import sys
import tomllib

cfg = tomllib.loads((pathlib.Path(__file__).parent.parent / "config" / "uav.toml").read_text())
g = cfg["constants"]["g"]
m = cfg["airframe"]["mass"]
rot = cfg["rotor"]
ok = True


def check(name, cond, detail):
    global ok
    ok &= bool(cond)
    print(f"{'ĐẠT ' if cond else 'HỎNG'} {name}: {detail}")


n = len(rot["throttle"])
check("bảng rotor cùng độ dài", all(len(rot[k]) == n for k in ("thrust_gf", "torque_Nm", "rpm")), f"{n} hàng")
for k in ("throttle", "thrust_gf", "torque_Nm", "rpm"):
    check(f"{k} tăng dần", all(a < b for a, b in zip(rot[k], rot[k][1:])), "")

thrust_N = [t * 1e-3 * g for t in rot["thrust_gf"]]
hover = m * g / 4
check("lực treo nằm trong bảng", thrust_N[0] <= hover <= thrust_N[-1], f"{hover:.2f} N mỗi rotor")
i = next(j for j, t in enumerate(thrust_N) if t >= hover)
f = (hover - thrust_N[i - 1]) / (thrust_N[i] - thrust_N[i - 1])
u_hover = rot["throttle"][i - 1] + f * (rot["throttle"][i] - rot["throttle"][i - 1])
check("ga treo hợp lý (40-65 %)", 0.40 <= u_hover <= 0.65, f"{100 * u_hover:.1f} %")
twr = 4 * thrust_N[-1] / (m * g)
check("tỉ số lực đẩy / trọng lượng >= 2", twr >= 2, f"{twr:.2f}")

# kT = T / w^2 phải gần hằng nếu bảng nhất quán
kT = [t / (r * math.pi / 30) ** 2 for t, r in zip(thrust_N, rot["rpm"])]
spread = (max(kT) - min(kT)) / (sum(kT) / n)
check("T / w^2 gần hằng (lệch < 15 %)", spread < 0.15, f"lệch {100 * spread:.1f} %")

D2 = cfg["drag"]["D2"]
D1 = cfg["drag"]["D1_linear_fit"]
tilt_max = cfg["flight"]["tilt_max_deg"]
for v in (5.0, 7.0, 10.0):
    tilt = math.degrees(math.atan(D2[0] * v * v / (m * g)))
    check(f"góc nghiêng cân bằng ở gió {v:.0f} m/s dưới giới hạn", tilt < tilt_max, f"{tilt:.1f} độ")
# hai cách khớp lực cản phải cho lực gần nhau ở tốc độ hiệu chỉnh 7 m/s (CB Bảng III)
for ax, name in enumerate("xyz"):
    fq, fl = D2[ax] * 49, D1[ax] * 7
    rel = abs(fq - fl) / fq
    check(f"lực cản trục {name}: bậc hai và tuyến tính gần nhau ở 7 m/s (< 30 %)", rel < 0.30, f"{fq:.1f} N so với {fl:.1f} N")

v_lim = math.sqrt(m * g * math.tan(math.radians(tilt_max)) / D2[0])
print(f"Tốc độ khí tối đa giữ được vị trí (nghiêng {tilt_max} độ, trục x): {v_lim:.1f} m/s")
print("  Lưu ý: lực cản chỉ được hiệu chỉnh ở 6,13-8,49 m/s (CB Bảng III); ngoài khoảng đó là ngoại suy.")
sig = cfg["gnss"]["cep_m"] / math.sqrt(2 * math.log(2))
print(f"GNSS: độ lệch chuẩn mỗi trục {sig:.2f} m từ CEP {cfg['gnss']['cep_m']} m")
print(f"Thời hằng lực cản tuyến tính m/D1: {m / D1[0]:.1f} s (trục x)")
print("KẾT QUẢ:", "tất cả đạt" if ok else "có mục hỏng")
sys.exit(0 if ok else 1)
