#!/usr/bin/env python3
"""按清单下载 DOS 游戏 zip。

输出文件用 ASCII 序号命名（01.zip、02.zip…），避免中文文件名在各环节被破坏；
同时生成 manifest.txt（序号与游戏名对照）供模拟器里辨认。
"""
import argparse
import os
import subprocess
import sys
import time
import urllib.parse

BASE = "https://dos-bin.zczc.cz/"


def read_list(path):
    names = []
    with open(path, encoding="utf-8-sig") as fh:
        for line in fh:
            name = line.strip()
            if not name or name.startswith("#"):
                continue
            names.append(name)
    return names


def fetch(name, outdir, fname, diag, retries=3):
    dst = os.path.join(outdir, fname)
    url = BASE + urllib.parse.quote(name) + ".zip"
    for attempt in range(1, retries + 1):
        proc = subprocess.run(
            [
                "curl", "-sSL", "--max-time", "600",
                "-A", "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
                "-o", dst, "-w", "%{http_code}", url,
            ],
            capture_output=True, text=True,
        )
        code = (proc.stdout or "").strip()
        size = os.path.getsize(dst) if os.path.exists(dst) else 0
        diag.append("%s | %s | attempt=%d | http=%s | size=%d | err=%s" % (
            fname, name, attempt, code, size, (proc.stderr or "").strip()[:160]))
        if code == "200" and size > 1024:
            return size
        if os.path.exists(dst):
            os.remove(dst)
        time.sleep(3 * attempt)
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", default="pack-list.txt")
    ap.add_argument("--out", default="out")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    names = read_list(args.list)
    diag = ["queue=%d" % len(names), "list=%r" % names]

    rows = []
    ok, fail = 0, 0
    for idx, name in enumerate(names, start=1):
        fname = "%02d.zip" % idx
        size = fetch(name, args.out, fname, diag)
        if size:
            ok += 1
            rows.append((fname, name, size / 1024 / 1024))
        else:
            fail += 1

    with open(os.path.join(args.out, "manifest.txt"), "w", encoding="utf-8") as fh:
        fh.write("文件名\t游戏\t体积\n")
        for fname, name, size in rows:
            fh.write("%s\t%s\t%.1f MB\n" % (fname, name, size))
        if fail:
            fh.write("\n失败 %d 个，见 diagnostics.txt\n" % fail)

    with open(os.path.join(args.out, "diagnostics.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(diag))
        fh.write("\nok=%d fail=%d\n" % (ok, fail))

    print("\n".join(diag), flush=True)
    print("done: ok=%d fail=%d" % (ok, fail), flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
