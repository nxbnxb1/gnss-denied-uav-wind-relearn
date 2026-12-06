"""Tải gió đo MoTUS (EPFL, Zenodo 10.5281/zenodo.1033386, CC BY 4.0) và nén gọn.

Mỗi ngày là một file .7z khoảng 120 MB chứa 13 máy đo gió. Script tải từng ngày vào thư mục tạm,
chỉ lấy một máy đo, lưu thành data/wind/motus/<yyyy-mm-dd>.npz rồi xoá file gốc.

Dùng:  python3 scripts/get_motus.py [--anem 7] [--days N] [--out data/wind/motus]
Cần: numpy, bsdtar (có sẵn trên macOS; Linux: gói libarchive-tools).

File .npz: ned_cms (int16, n x 3): gió thổi VỀ hướng bắc, đông, xuống [cm/s], 20 Hz danh định;
           sec (int32, n): giây kể từ 00:00 của ngày ghi trong tên file; bad (số dòng bị bỏ).
Hướng gió lấy theo quy ước của máy đo (hướng gió thổi TỚI, độ); việc trục bắc của máy đo có trùng
bắc thật hay không chưa được kiểm (xem docs/WIND_DATA.md).
"""
import argparse
import datetime as dt
import json
import pathlib
import subprocess
import tempfile
import urllib.request

import numpy as np

API = "https://zenodo.org/api/records/1033386"


def convert(txt: pathlib.Path, day: dt.date):
    rows, sec, bad = [], [], 0
    t0 = dt.datetime.combine(day, dt.time())
    with open(txt, errors="replace") as f:
        for line in f:
            p = line.strip().split(",")
            try:
                d, s, w = float(p[1]), float(p[2]), float(p[3])
                t = dt.datetime.strptime(p[7], "%d.%m.%Y %H:%M:%S")
            except (ValueError, IndexError):
                bad += 1
                continue
            rows.append((d, s, w))
            sec.append(int((t - t0).total_seconds()))
    a = np.asarray(rows)
    th = np.deg2rad(a[:, 0])
    ned = np.stack([-a[:, 1] * np.cos(th), -a[:, 1] * np.sin(th), -a[:, 2]], axis=1)
    return np.round(ned * 100).astype(np.int16), np.asarray(sec, dtype=np.int32), bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--anem", type=int, default=7)
    ap.add_argument("--days", type=int, default=0, help="số ngày tối đa (0 = tất cả)")
    ap.add_argument("--out", default="data/wind/motus")
    args = ap.parse_args()
    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    files = sorted(json.load(urllib.request.urlopen(API))["files"], key=lambda f: f["key"])
    done = 0
    for f in files:
        day = dt.date.fromisoformat(f["key"][:10])
        dst = out / f"{day}.npz"
        if dst.exists():
            continue
        if args.days and done >= args.days:
            break
        member = f"{day:%d%m%y}anem{args.anem}_20Hz.txt"
        with tempfile.TemporaryDirectory() as tmp:
            arc = pathlib.Path(tmp) / "d.7z"
            urllib.request.urlretrieve(f"{API}/files/{f['key']}/content", arc)
            r = subprocess.run(["bsdtar", "-xf", str(arc), "-C", tmp, member], capture_output=True)
            if r.returncode != 0:
                print(f"{day}: không có {member}", flush=True)
                continue
            ned, sec, bad = convert(pathlib.Path(tmp) / member, day)
        np.savez_compressed(dst, ned_cms=ned, sec=sec, bad=bad, anem=args.anem)
        sp = np.hypot(ned[:, 0], ned[:, 1]) / 100
        print(f"{day}: {len(ned)} mẫu, bỏ {bad} dòng, tốc độ ngang trung bình {sp.mean():.2f} m/s, "
              f"lớn nhất {sp.max():.2f} m/s, {dst.stat().st_size / 1e6:.1f} MB", flush=True)
        done += 1


if __name__ == "__main__":
    main()
