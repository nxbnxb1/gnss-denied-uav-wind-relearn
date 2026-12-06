"""Download 3 real measured wind sets, pick some days at random (fixed seed) and store them compactly.

Sets: motus    MoTUS, EPFL Lausanne, urban, anemometer 7, 20 Hz       Zenodo 1033386
      hartheim Hartheim DE-Har, above forest canopy, 27 m, 20 Hz (2025) Zenodo 18709856
      piano    PIANO EC_Centre, Innsbruck rooftop, 42.8 m, 10 Hz      Zenodo 5795431
All CC BY 4.0. Details: docs/WIND_DATA.md.

Usage: python scripts/get_wind.py [motus hartheim piano] [--out data/wind]
Environment variable WIND_MAX_FILES=n: process only the first n source files of each day (for a quick test).

Output: <out>/<set>/<yyyy-mm-dd>.npz
  ned_cms  int16 (86400*fs, 3): wind blowing TOWARDS north, east, down [cm/s] on a uniform UTC time grid;
           missing cell = -32768
  fs       sampling rate [Hz]
The absolute direction relies on the mounting angle stated by the publisher; the experiments do not depend on the absolute direction.
"""
import argparse
import datetime as dt
import io
import json
import os
import pathlib
import random
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
import zipfile
import zlib

import numpy as np

SEED = 20261206
N_DAYS = {"motus": 10, "piano": 10, "hartheim": 10}   # hartheim: 2 months x 5 days
MISSING = -32768
MAXF = int(os.environ.get("WIND_MAX_FILES", "0"))
Z = "https://zenodo.org/api/records/{}/files/{}/content"


def fetch(url, headers=None, tries=14):
    """urlopen with retries: Zenodo occasionally returns 5xx or 429 errors."""
    import time
    for k in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=headers or {}), timeout=120)
        except Exception as e:                      # noqa: BLE001
            if k == tries - 1:
                raise
            print(f"  retry ({k + 1}) after error: {e}", flush=True)
            time.sleep(min(300, 5 * 2 ** k))


def grid(fs):
    return np.full((86400 * fs, 3), MISSING, dtype=np.int16)


def put(g, idx, ned):
    """Write samples (m/s) into the grid at indices idx; drop bad samples and samples outside the day."""
    idx = np.asarray(idx)
    ned = np.asarray(ned, dtype=float)
    ok = (idx >= 0) & (idx < len(g)) & np.isfinite(ned).all(axis=1) & (np.abs(ned) < 100).all(axis=1)
    g[idx[ok]] = np.round(ned[ok] * 100).astype(np.int16)


def csat_to_ned(u, v, w, azimuth_deg):
    """Campbell CSAT3 anemometer axes -> NED. Direction the wind blows FROM = azimuth - atan2(v, u)."""
    u, v, w = (np.asarray(x, dtype=float) for x in (u, v, w))
    toward = np.deg2rad(azimuth_deg + 180.0) - np.arctan2(v, u)
    s = np.hypot(u, v)
    return np.stack([s * np.cos(toward), s * np.sin(toward), -w], axis=1)


def save(out, name, day, g, fs):
    d = out / name
    d.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(d / f"{day}.npz", ned_cms=g, fs=fs)
    valid = (g[:, 0] != MISSING).mean()
    print(f"{name} {day}: valid {100 * valid:.1f} %", flush=True)


# ---------------------------------------------------------------- MoTUS
def motus(out, rng):
    api = "https://zenodo.org/api/records/1033386"
    keys = sorted(f["key"] for f in json.load(fetch(api))["files"])
    for key in sorted(rng.sample(keys, N_DAYS["motus"])):
        day = dt.date.fromisoformat(key[:10])
        if (out / "motus" / f"{day}.npz").exists():
            continue
        member = f"{day:%d%m%y}anem7_20Hz.txt"
        with tempfile.TemporaryDirectory() as tmp:
            arc = pathlib.Path(tmp) / "d.7z"
            with fetch(Z.format(1033386, key)) as r, open(arc, "wb") as fo:
                while chunk := r.read(1 << 22):
                    fo.write(chunk)
            if subprocess.run(["bsdtar", "-xf", str(arc), "-C", tmp, member]).returncode:
                print(f"motus {day}: missing {member}", flush=True)
                continue
            t0 = dt.datetime.combine(day, dt.time())
            idx, rows, last, k = [], [], None, 0
            with open(pathlib.Path(tmp) / member, errors="replace") as f:
                for n, line in enumerate(f):
                    if MAXF and n > MAXF * 36000:
                        break
                    p = line.split(",")
                    try:
                        d, s, w = float(p[1]), float(p[2]), float(p[3])
                        sec = int((dt.datetime.strptime(p[7], "%d.%m.%Y %H:%M:%S") - t0).total_seconds())
                    except (ValueError, IndexError):
                        continue
                    k = k + 1 if sec == last else 0      # sample index within the second
                    last = sec
                    if k < 20:
                        th = np.deg2rad(d)               # d: direction the wind blows FROM
                        idx.append(sec * 20 + k)
                        rows.append((-s * np.cos(th), -s * np.sin(th), -w))
        g = grid(20)
        put(g, idx, rows)
        save(out, "motus", day, g, 20)


# ---------------------------------------------------------------- PIANO EC_Centre
class HttpFile:
    """Read-only file over HTTP Range, to open a remote zip without downloading the whole archive."""

    def __init__(self, url):
        r = fetch(url, {"Range": "bytes=0-0"})
        self.url, self.n, self.p = r.url, int(r.headers["Content-Range"].split("/")[1]), 0

    def seekable(self):
        return True

    def tell(self):
        return self.p

    def seek(self, o, w=0):
        self.p = o if w == 0 else self.p + o if w == 1 else self.n + o
        return self.p

    def read(self, k=-1):
        if k < 0:
            k = self.n - self.p
        if k == 0 or self.p >= self.n:
            return b""
        b = fetch(self.url, {"Range": f"bytes={self.p}-{min(self.n, self.p + k) - 1}"}).read()
        self.p += len(b)
        return b


def piano(out, rng, azimuth=129.0, fs=10):
    hf = HttpFile(Z.format(5795431, "EC_Centre.zip"))
    z = zipfile.ZipFile(hf)
    info = {i.filename: i for i in z.infolist()}
    offs = sorted(i.header_offset for i in info.values()) + [hf.n]
    nxt = dict(zip(offs, offs[1:]))                     # header_offset -> start of the next file in the archive
    names = [n for n in info if n.endswith(".csv")]
    by_day = {}
    for n in names:                      # ..._yyyymmdd_HHMM.csv, the time is the END of the 30-minute interval
        end = dt.datetime.strptime(n[-17:-4], "%Y%m%d_%H%M")
        by_day.setdefault((end - dt.timedelta(minutes=15)).date(), []).append(n)
    full = sorted(d for d, v in by_day.items() if len(v) >= 46)
    for day in sorted(rng.sample(full, N_DAYS["piano"])):
        if (out / "piano" / f"{day}.npz").exists():
            continue
        g = grid(fs)
        t0 = dt.datetime.combine(day, dt.time())
        todo = sorted(by_day[day])[: MAXF or None]
        lo, hi = min(info[n].header_offset for n in todo), max(nxt[info[n].header_offset] for n in todo)
        blob = None
        if hi - lo < 80e6:                              # the files of one day are contiguous: ONE request for the whole day
            blob = fetch(hf.url, {"Range": f"bytes={lo}-{hi - 1}"}).read()
        for n in todo:
            i = info[n]
            raw = blob[i.header_offset - lo: nxt[i.header_offset] - lo] if blob is not None else \
                fetch(hf.url, {"Range": f"bytes={i.header_offset}-{nxt[i.header_offset] - 1}"}).read()
            k = 30 + int.from_bytes(raw[26:28], "little") + int.from_bytes(raw[28:30], "little")   # skip the local header
            body = raw[k: k + i.compress_size]
            lines = (zlib.decompress(body, -15) if i.compress_type == 8 else body).decode(errors="replace").splitlines()[2:]
            idx, uvw = [], []
            for ln in lines:
                p = ln.split(",")
                try:
                    t = dt.datetime.strptime(p[0], "%Y-%m-%d %H:%M:%S.%f") if "." in p[0] else dt.datetime.strptime(p[0], "%Y-%m-%d %H:%M:%S")
                    uvw.append((float(p[1]), float(p[2]), float(p[3])))
                    idx.append(round((t - t0).total_seconds() * fs))
                except (ValueError, IndexError):
                    continue
            if uvw:
                a = np.asarray(uvw)
                put(g, idx, csat_to_ned(a[:, 0], a[:, 1], a[:, 2], azimuth))
        save(out, "piano", day, g, fs)


# ---------------------------------------------------------------- Hartheim
def hartheim(out, rng, azimuth=300.0, fs=20, year=2025):
    months = sorted(rng.sample(range(1, 13), 2))
    for m in months:
        ndays = (dt.date(year + (m == 12), m % 12 + 1, 1) - dt.date(year, m, 1)).days
        days = sorted(dt.date(year, m, d) for d in rng.sample(range(1, ndays + 1), N_DAYS["hartheim"] // 2))
        todo = [d for d in days if not (out / "hartheim" / f"{d}.npz").exists()]
        if not todo:
            continue
        grids = {d: grid(fs) for d in todo}
        seen = {d: 0 for d in todo}
        resp = fetch(Z.format(18709856, f"{year}-{m:02d}.tar.gz"))
        with tarfile.open(fileobj=resp, mode="r|gz") as tf:    # read as a stream, archive not stored
            for mem in tf:
                base = os.path.basename(mem.name)
                if not base.endswith(".ghg"):
                    continue
                try:
                    start = dt.datetime.strptime(base[:17], "%Y-%m-%dT%H%M%S")
                except ValueError:
                    continue
                day = start.date()
                if day > todo[-1]:
                    break
                if day not in grids or (MAXF and seen[day] >= MAXF):
                    if MAXF and all(v >= MAXF for v in seen.values()):
                        break
                    continue
                seen[day] += 1
                zz = zipfile.ZipFile(io.BytesIO(tf.extractfile(mem).read()))
                data = next(n for n in zz.namelist() if n.endswith(".data") and "biomet" not in n)
                t0 = dt.datetime.combine(day, dt.time(), dt.timezone.utc).timestamp()
                cols, idx, uvw = None, [], []
                for ln in zz.read(data).decode(errors="replace").splitlines():
                    p = ln.split("\t")
                    if p[0] == "DATAH":
                        cols = [p.index(c) for c in ("Seconds", "Nanoseconds", "U (m/s)", "V (m/s)", "W (m/s)")]
                    elif p[0] == "DATA" and cols:
                        try:
                            t = int(p[cols[0]]) + int(p[cols[1]]) * 1e-9
                            uvw.append((float(p[cols[2]]), float(p[cols[3]]), float(p[cols[4]])))
                            idx.append(round((t - t0) * fs))
                        except (ValueError, IndexError):
                            continue
                if uvw:
                    a = np.asarray(uvw)
                    put(grids[day], idx, csat_to_ned(a[:, 0], a[:, 1], a[:, 2], azimuth))
        for d in todo:
            save(out, "hartheim", d, grids[d], fs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sets", nargs="*", default=["motus", "piano", "hartheim"])
    ap.add_argument("--out", default="data/wind")
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    for name in a.sets:
        rng = random.Random(f"{SEED}-{name}")       # a separate random stream per set, reproducible
        {"motus": motus, "piano": piano, "hartheim": hartheim}[name](out, rng)


if __name__ == "__main__":
    sys.exit(main())
