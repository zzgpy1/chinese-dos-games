#!/usr/bin/env python3
"""按清单从上游下载 DOS 游戏 zip，供模拟器直接加载。

下载走 curl（兼容性比 urllib 好，源站对 python-urllib 的 UA 不友好）。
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


def fetch(name, outdir, retries=3):
    dst = os.path.join(outdir, name + ".zip")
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
        if code == "200" and size > 1024:
            return size
        print("[warn] %s attempt %d: http=%s size=%d stderr=%s" % (name, attempt, code, size, (proc.stderr or "").strip()[:200]), flush=True)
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
    print("queue: %d games" % len(names), flush=True)

    ok, fail = 0, 0
    rows, bad = [], []
    for name in names:
        size = fetch(name, args.out)
        if size:
            ok += 1
            rows.append((name, size / 1024 / 1024))
            print("[ok] %s  %.1f MB" % (name, size / 1024 / 1024), flush=True)
        else:
            fail += 1
            bad.append(name)
            print("[fail] %s" % name, flush=True)

    print("done: ok=%d fail=%d" % (ok, fail), flush=True)

    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as fh:
            fh.write("## 已打包游戏\n\n| 游戏 | 体积 |\n| --- | --- |\n")
            for name, size in rows:
                fh.write("| %s | %.1f MB |\n" % (name, size))
            if bad:
                fh.write("\n**失败**：%s\n" % "、".join(bad))

    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
