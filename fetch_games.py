#!/usr/bin/env python3
"""按 games.json 下载游戏 zip 到 bin 目录。

支持按体积过滤与分批下载，便于在 Dockerfile 里切成多个镜像层。
"""
import argparse
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

BASE = "https://dos-bin.zczc.cz/"


def load_games(path):
    with open(path, encoding="utf8") as f:
        return json.load(f)["games"]


def pick_ids(games, max_mb):
    limit = max_mb * 1024 * 1024
    ids = [gid for gid, info in games.items() if (info.get("filesize") or 0) <= limit]
    ids.sort()
    return ids


def download(gid, outdir, retries=4):
    dst = os.path.join(outdir, gid + ".zip")
    if os.path.exists(dst) and os.path.getsize(dst) > 0:
        return gid, "skip"
    url = BASE + urllib.parse.quote(gid) + ".zip"
    tmp = dst + ".part"
    for attempt in range(1, retries + 1):
        try:
            with urllib.request.urlopen(url, timeout=180) as resp, open(tmp, "wb") as fh:
                while True:
                    chunk = resp.read(1 << 16)
                    if not chunk:
                        break
                    fh.write(chunk)
            if os.path.getsize(tmp) == 0:
                raise IOError("empty file")
            os.replace(tmp, dst)
            return gid, "ok"
        except Exception as exc:  # noqa: BLE001
            print("[warn] %s attempt %d: %s" % (gid, attempt, exc), flush=True)
            if os.path.exists(tmp):
                os.remove(tmp)
            time.sleep(2 * attempt)
    return gid, "fail"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--games", default="static/games/games.json")
    ap.add_argument("--max-mb", type=int, default=20)
    ap.add_argument("--batch", type=int, default=0)
    ap.add_argument("--batches", type=int, default=1)
    ap.add_argument("--out", default="static/games/bin")
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    ids = pick_ids(load_games(args.games), args.max_mb)
    mine = ids[args.batch::args.batches]
    print(
        "games<=%dMB: %d total | batch %d/%d -> %d files"
        % (args.max_mb, len(ids), args.batch, args.batches, len(mine)),
        flush=True,
    )

    ok = skip = 0
    failed = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(download, gid, args.out): gid for gid in mine}
        for fut in as_completed(futures):
            gid, state = fut.result()
            if state == "ok":
                ok += 1
            elif state == "skip":
                skip += 1
            else:
                failed.append(gid)

    print("batch %d done: ok=%d skip=%d fail=%d" % (args.batch, ok, skip, len(failed)), flush=True)
    if failed:
        print("failed ids: " + ", ".join(failed[:80]), flush=True)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
