"""擴展分析 方向 4：Arbitrum Timeboost 快速通道拍賣的全部出價（公開 S3，不需登入）。

來源：https://timeboost-auctioneer-arb1.s3.amazonaws.com/ ，前綴 ue2/validated-timeboost-bids/
每個檔約 15 分鐘（約 15 輪，一輪 60 秒），包含所有通過驗證的出價（含落選者）。
輸出：data/raw/timeboost/bids.csv（合併後，每列一筆出價，加上 file 欄）、data/raw/timeboost/keys.json
用法：python analysis/20_fetch_timeboost.py   （可中斷後續跑）
"""
import gzip
import io
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "raw" / "timeboost"
PART = OUT / "parts"
PART.mkdir(parents=True, exist_ok=True)
BUCKET = "https://timeboost-auctioneer-arb1.s3.amazonaws.com/"
PREFIX = "ue2/validated-timeboost-bids/"
S = requests.Session()


def list_keys():
    cache = OUT / "keys.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    keys, token = [], None
    while True:
        params = {"list-type": "2", "prefix": PREFIX, "max-keys": "1000"}
        if token:
            params["continuation-token"] = token
        r = S.get(BUCKET, params=params, timeout=60)
        r.raise_for_status()
        keys += re.findall(r"<Key>([^<]+)</Key>", r.text)
        m = re.search(r"<NextContinuationToken>([^<]+)</NextContinuationToken>", r.text)
        print(f"列目錄 {len(keys)}", flush=True)
        if not m:
            break
        token = m.group(1).replace("&amp;", "&")
    keys = [k for k in keys if k.endswith(".csv.gzip")]
    cache.write_text(json.dumps(keys), encoding="utf-8", newline="\n")
    return keys


def get(key):
    dest = PART / (key[len(PREFIX):].replace("/", "_") + ".csv")
    if dest.exists():
        return True
    for i in range(5):
        try:
            r = S.get(BUCKET + key, timeout=60)
            if r.status_code == 200:
                raw = r.content
                try:
                    text = gzip.decompress(raw).decode("utf-8")
                except OSError:
                    text = raw.decode("utf-8")
                dest.write_text(text, encoding="utf-8", newline="\n")
                return True
        except Exception:
            pass
        time.sleep(1 + 2 * i)
    return False


def main():
    keys = list_keys()
    print(f"共 {len(keys)} 個檔；第一個 {keys[0]}；最後一個 {keys[-1]}", flush=True)
    t0, ok = time.time(), 0
    with ThreadPoolExecutor(max_workers=12) as ex:
        for i, res in enumerate(ex.map(get, keys), 1):
            ok += res
            if i % 2000 == 0:
                print(f"下載 {i}/{len(keys)} 成功 {ok} {time.time() - t0:.0f}s", flush=True)
    print(f"下載完成 成功 {ok}/{len(keys)}", flush=True)
    # 合併
    header = None
    with (OUT / "bids.csv").open("w", encoding="utf-8", newline="\n") as f:
        for p in sorted(PART.glob("*.csv")):
            lines = p.read_text(encoding="utf-8").splitlines()
            if not lines:
                continue
            if header is None:
                header = lines[0]
                f.write("file," + header + "\n")
            for ln in lines[1:]:
                if ln.strip():
                    f.write(p.stem + "," + ln + "\n")
    print("合併完成", flush=True)


if __name__ == "__main__":
    main()
