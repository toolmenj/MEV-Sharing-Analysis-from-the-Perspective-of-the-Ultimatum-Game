"""擴展分析 方向 1：出價資料從 1,000 個 slot 擴大到 10,000 個。

用另一個種子重新抽 10,000 個 slot（原本的 1,000 個若被抽到就直接沿用已下載的檔案）。
抓法、存檔格式與 02 完全相同，存在同一個 data/raw/bids/ 資料夾。
輸出：data/raw/sample_slots_10k.json、data/raw/bids/<slot>.json.gz
用法：python analysis/11_fetch_bids_10k.py   （可中斷後續跑）
"""
import importlib.util
import json
import random
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
spec = importlib.util.spec_from_file_location("fb", Path(__file__).with_name("02_fetch_bids.py"))
fb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fb)
SEED = 20261123
N = 10000


def main():
    slots = fb.load_delivered_slots()
    sample = sorted(random.Random(SEED).sample(slots, N))
    (RAW / "sample_slots_10k.json").write_text(json.dumps(sample), encoding="utf-8", newline="\n")
    print(f"有交付紀錄的 slot 共 {len(slots)} 個，抽 {N} 個", flush=True)
    t0, done = time.time(), 0
    with ThreadPoolExecutor(max_workers=6) as ex:
        for _ in ex.map(fb.do_slot, sample):
            done += 1
            if done % 200 == 0:
                print(f"出價 {done}/{N} {time.time() - t0:.0f}s", flush=True)
    print("出價 完成", flush=True)


if __name__ == "__main__":
    main()
