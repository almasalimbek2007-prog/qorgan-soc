#!/usr/bin/env python3
"""QORǴAN log collector (stdlib only).

Tails log files and ships them to the QORǴAN ingest API in batches.

  Linux auth log:   qorgan_collector.py --mode linux --file /var/log/auth.log
  Wazuh alerts:     qorgan_collector.py --mode wazuh --file /var/ossec/logs/alerts/alerts.json
  One-shot import:  qorgan_collector.py --mode linux --file sample.log --once

Config via env: QORGAN_URL (e.g. http://backend:8000), QORGAN_API_KEY (never on the command line).
Offsets are kept in a state file, so restarts do not resend old lines; log rotation is detected by inode.
"""
import argparse
import json
import os
import socket
import sys
import time
import urllib.error
import urllib.request

BATCH = 500


def post(url: str, key: str, path: str, payload: object) -> dict:
    req = urllib.request.Request(url.rstrip("/") + path, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json", "X-API-Key": key}, method="POST")
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code in (400, 401, 403, 422):  # not retryable
                raise SystemExit(f"ingest rejected ({e.code}): {e.read()[:300]!r}")
            err = e
        except (urllib.error.URLError, TimeoutError) as e:
            err = e
        time.sleep(2 ** attempt)
    raise SystemExit(f"ingest failed after retries: {err}")


def send(args, url: str, key: str, lines: list[str]) -> None:
    for i in range(0, len(lines), BATCH):
        chunk = lines[i:i + BATCH]
        if args.mode == "linux":
            res = post(url, key, "/api/v1/ingest/linux", {"host": args.host, "lines": chunk})
        else:
            alerts = []
            for line in chunk:
                try:
                    alerts.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
            if not alerts:
                continue
            res = post(url, key, "/api/v1/ingest/wazuh", alerts)
        print(f"[collector] sent {len(chunk)}: {res}", flush=True)


def load_state(path: str) -> dict:
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mode", choices=["linux", "wazuh"], required=True)
    ap.add_argument("--file", required=True)
    ap.add_argument("--host", default=socket.gethostname(), help="hostname for lines without one")
    ap.add_argument("--interval", type=float, default=3.0)
    ap.add_argument("--state", default=None, help="offset state file (default: <file>.qorgan-offset in /tmp)")
    ap.add_argument("--once", action="store_true", help="send the whole file and exit")
    args = ap.parse_args()

    url, key = os.environ.get("QORGAN_URL"), os.environ.get("QORGAN_API_KEY")
    if not url or not key:
        print("set QORGAN_URL and QORGAN_API_KEY", file=sys.stderr)
        return 2

    if args.once:
        with open(args.file, errors="replace") as f:
            send(args, url, key, [line.rstrip("\n") for line in f if line.strip()])
        return 0

    state_path = args.state or f"/tmp/{os.path.basename(args.file)}.qorgan-offset"
    st = load_state(state_path)
    while True:
        try:
            info = os.stat(args.file)
        except FileNotFoundError:
            time.sleep(args.interval)
            continue
        if st.get("inode") != info.st_ino or st.get("offset", 0) > info.st_size:
            st = {"inode": info.st_ino, "offset": 0}  # new or rotated/truncated file
        if info.st_size > st["offset"]:
            with open(args.file, errors="replace") as f:
                f.seek(st["offset"])
                data = f.read()
            complete, _, partial = data.rpartition("\n")  # keep an unfinished last line for later
            if complete:
                send(args, url, key, [line for line in complete.split("\n") if line.strip()])
                st["offset"] += len(complete.encode()) + 1
                with open(state_path, "w") as f:
                    json.dump(st, f)
        time.sleep(args.interval)


if __name__ == "__main__":
    sys.exit(main())
