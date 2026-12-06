"""Sinh hình kiến trúc mô-đun AI: docs/figures/ai_architecture.drawio (mở bằng draw.io) và .svg (xem nhanh).
Dùng: python scripts/make_fig_ai.py"""
import html
import pathlib

OUT = pathlib.Path(__file__).parent.parent / "docs" / "figures"
BLUE, GREEN, ORANGE, GREY, YELLOW, PURPLE = ("#dae8fc", "#6c8ebf"), ("#d5e8d4", "#82b366"), ("#ffe6cc", "#d79b00"), ("#f5f5f5", "#999999"), ("#fff2cc", "#d6b656"), ("#e1d5e7", "#9673a6")

# id: (x, y, w, h, màu, chữ)   None = chỉ có chữ
B = {
    "t_in": (20, 20, 250, 30, None, "<b>VÀO (từ Khối 1, cuối lúc bay hình)</b>"),
    "t_tr": (320, 20, 220, 30, None, "<b>THÂN CHUNG</b> (6 504 tham số)"),
    "t_br": (590, 20, 210, 30, None, "<b>9 NHÁNH theo dải gió</b><br>(mỗi nhánh 2 957 tham số)"),
    "t_out": (1080, 20, 280, 30, None, "<b>RA (13 số)</b>"),
    "seq": (20, 70, 250, 130, BLUE, "<b>Chuỗi 5 Hz, n × 6</b><br>phần dư r_x, r_y<br>tốc độ khí û_x, û_y<br>sin ψ, cos ψ<br>(n = 150…1500 mẫu)"),
    "vec": (20, 330, 250, 110, BLUE, "<b>Vectơ tổng, 14 số</b><br>6 số của Khối 1 (gió, cản, lệch)<br>độ bất định của 6 số đó<br>thời lượng bay hình, RMS phần dư"),
    "W": (850, 320, 180, 80, BLUE, "<b>Tốc độ gió W</b><br>do Khối 1 suy ra<br>(ví dụ 4,3 m/s)"),
    "c1": (320, 70, 220, 50, GREEN, "Tích chập 1 chiều, cửa sổ 7, bước 2<br>6 → 16 kênh, ReLU"),
    "c2": (320, 140, 220, 50, GREEN, "Tích chập 1 chiều, cửa sổ 5, bước 2<br>16 → 24 kênh, ReLU"),
    "c3": (320, 210, 220, 50, GREEN, "Tích chập 1 chiều, cửa sổ 5, bước 2<br>24 → 32 kênh, ReLU"),
    "pool": (320, 280, 220, 50, GREEN, "Gộp theo thời gian<br>trung bình + lớn nhất → 64 số"),
    "cat": (320, 360, 220, 50, GREEN, "Ghép với vectơ tổng → 78 số"),
    "b1": (590, 70, 210, 46, GREY, "Nhánh 1: gió 0–2 m/s<br>78 → 32 → 13"),
    "d1": (590, 120, 210, 24, None, "⋮  (nhánh 2, 3)"),
    "b4": (590, 150, 210, 46, ORANGE, "<b>Nhánh 4: gió 3–5 m/s</b><br>78 → 32 → 13"),
    "b5": (590, 215, 210, 46, ORANGE, "<b>Nhánh 5: gió 4–6 m/s</b><br>78 → 32 → 13"),
    "d2": (590, 265, 210, 24, None, "⋮  (nhánh 6, 7, 8)"),
    "b9": (590, 295, 210, 46, GREY, "Nhánh 9: gió 8–10 m/s<br>78 → 32 → 13"),
    "mix": (850, 160, 180, 100, YELLOW, "<b>Trộn 2 nhánh kề</b><br>y = α₄·y₄ + α₅·y₅<br>α = 1 − |W − tâm dải|<br>(ví dụ 0,7 và 0,3)"),
    "o1": (1080, 70, 280, 90, PURPLE, "<b>Độ dịch Δ (6 số)</b><br>θ = θ_K1 + 2·σ_K1·tanh(Δ)<br>dịch tối đa 2 lần độ bất định của Khối 1"),
    "o2": (1080, 180, 280, 90, PURPLE, "<b>Hệ số nới s (6 số)</b><br>Σ = D·P_K1·D,  D = diag(eˢ)<br>nới từ 0,5 đến 8 lần"),
    "o3": (1080, 290, 280, 90, PURPLE, "<b>Tốc độ đổi của gió q (1 số)</b><br>q = 0,01 + softplus(·)<br>tối đa 0,5 m/s/√s"),
    "k3": (1410, 170, 160, 110, BLUE, "<b>Khối 3</b><br>nạp θ, Σ, q<br>vào bộ lọc nền<br>trước khi bay mù"),
    "note": (320, 440, 720, 50, None, "<i>Màu cam: hai nhánh đang dùng khi W = 4,3 m/s.<br>Nhánh khác (xám) không chạy. Mạng trả về 0 ⇒ kết quả đúng bằng Khối 1.</i>"),
}
# (nguồn, đích, nhãn, nét đứt)
E = [("seq", "c1", "", 0), ("c1", "c2", "", 0), ("c2", "c3", "", 0), ("c3", "pool", "", 0), ("pool", "cat", "", 0), ("vec", "cat", "", 0),
     ("cat", "b1", "", 1), ("cat", "b4", "", 0), ("cat", "b5", "", 0), ("cat", "b9", "", 1),
     ("b4", "mix", "0,7", 0), ("b5", "mix", "0,3", 0), ("W", "mix", "chọn nhánh", 0),
     ("mix", "o1", "", 0), ("mix", "o2", "", 0), ("mix", "o3", "", 0), ("o1", "k3", "", 0), ("o2", "k3", "", 0), ("o3", "k3", "", 0)]


def drawio():
    c = ['<mxfile host="app.diagrams.net"><diagram name="Mô-đun AI" id="ai"><mxGraphModel dx="1600" dy="700" grid="1" gridSize="10" page="1" pageWidth="1600" pageHeight="520"><root><mxCell id="0"/><mxCell id="1" parent="0"/>']
    for k, (x, y, w, h, col, txt) in B.items():
        st = "text;html=1;align=center;verticalAlign=middle;whiteSpace=wrap;fontSize=12;" if col is None else \
            f"rounded=1;whiteSpace=wrap;html=1;fontSize=12;fillColor={col[0]};strokeColor={col[1]};"
        c.append(f'<mxCell id="{k}" value="{html.escape(txt)}" style="{st}" vertex="1" parent="1"><mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
    for i, (s, t, lab, dash) in enumerate(E):
        st = "edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;endArrow=block;endFill=1;fontSize=11;" + ("dashed=1;strokeColor=#999999;" if dash else "")
        c.append(f'<mxCell id="e{i}" value="{html.escape(lab)}" style="{st}" edge="1" parent="1" source="{s}" target="{t}"><mxGeometry relative="1" as="geometry"/></mxCell>')
    c.append("</root></mxGraphModel></diagram></mxfile>")
    (OUT / "ai_architecture.drawio").write_text("\n".join(c), encoding="utf-8")


def svg():
    import re
    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 520" font-family="Helvetica, Arial, sans-serif" font-size="12">',
         '<defs><marker id="a" markerWidth="9" markerHeight="7" refX="8" refY="3.5" orient="auto"><path d="M0,0 L9,3.5 L0,7 z" fill="#333"/></marker></defs><rect width="1600" height="520" fill="white"/>']
    for s, t, lab, dash in E:
        xs, ys, ws, hs = B[s][:4]; xt, yt, wt, ht = B[t][:4]
        if abs((xs + ws / 2) - (xt + wt / 2)) < 5:                         # cùng cột: nối dọc
            p = (xs + ws / 2, ys + hs, xt + wt / 2, yt) if ys < yt else (xs + ws / 2, ys, xt + wt / 2, yt + ht)
        else:
            p = (xs + ws, ys + hs / 2, xt, yt + ht / 2)
        o.append(f'<line x1="{p[0]}" y1="{p[1]}" x2="{p[2]}" y2="{p[3]}" stroke="{"#999" if dash else "#333"}" stroke-width="1.3" {"stroke-dasharray=\'5,4\'" if dash else ""} marker-end="url(#a)"/>')
        if lab:
            o.append(f'<text x="{(p[0] + p[2]) / 2 + (38 if p[0] == p[2] else 0)}" y="{(p[1] + p[3]) / 2 + (4 if p[0] == p[2] else -5)}" text-anchor="middle" font-size="11" fill="#333">{lab}</text>')
    for x, y, w, h, col, txt in B.values():
        if col:
            o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{col[0]}" stroke="{col[1]}" stroke-width="1.3"/>')
        lines = txt.split("<br>")
        y0 = y + h / 2 - (len(lines) - 1) * 8 + 4
        for i, ln in enumerate(lines):
            bold, ital = "<b>" in ln, "<i>" in txt
            ln = html.escape(re.sub(r"</?[bi]>", "", ln))
            o.append(f'<text x="{x + w / 2}" y="{y0 + 16 * i}" text-anchor="middle" {"font-weight=\'bold\'" if bold else ""} {"font-style=\'italic\'" if ital else ""}>{ln}</text>')
    o.append("</svg>")
    (OUT / "ai_architecture.svg").write_text("\n".join(o), encoding="utf-8")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    drawio(); svg()
    print("đã ghi", OUT)
