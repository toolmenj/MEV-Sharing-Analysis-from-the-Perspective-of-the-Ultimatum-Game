"""擴展分析 方向 5：把 5.1 節的 10,000 個抽樣區塊逐筆交易抓下來，供 51_mev_types.py 依 MEV 種類分類。

每個區塊抓三樣（公開節點 drpc，免金鑰）：
  eth_getBlockByNumber（含交易）、eth_getBlockReceipts（收據與事件）、trace_block（內部呼叫，用來看直接轉給 Builder 的 ETH）
原始資料一個區塊約 4 MB，不落地；用 mev_txlib.extract_block() 壓成每筆交易的精簡紀錄（約 20 KB／區塊）。

輸出：data/raw/block_txs_10k.jsonl（可中斷後續跑，已抓過的區塊會跳過）
用法：python analysis/50_fetch_block_txs.py [最多幾個區塊]
"""
import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).parent))
import mev_txlib as L  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = RAW / "block_txs_10k.jsonl"
RPC = "https://eth.drpc.org"  # 2026-12-09 實測：publicnode 的 trace 要金鑰、blastapi 不給 trace
WORKERS = 4
_lock = threading.Lock()
_stat = {"fail": 0}
_sess = threading.local()


def rpc(method, params, tries=8):
    if not hasattr(_sess, "s"):
        _sess.s = requests.Session()
    for i in range(tries):
        try:
            r = _sess.s.post(RPC, json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params}, timeout=90)
            j = r.json()
            if j.get("result") is not None:
                return j["result"]
        except Exception:
            pass
        with _lock:
            _stat["fail"] += 1
        time.sleep(1 + 1.5 * i)
    return None


def one(item):
    slot, n = item
    h = hex(n)
    b = rpc("eth_getBlockByNumber", [h, True])
    rc = rpc("eth_getBlockReceipts", [h])
    tr = rpc("trace_block", [h])
    if b is None or rc is None or tr is None or len(rc) != len(b["transactions"]):
        return None
    res = L.extract_block(b, rc, tr)
    res["slot"] = slot
    return res


def main():
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else None
    sample = json.loads((RAW / "sample_slots_10k.json").read_text(encoding="utf-8"))
    bn = {}
    with (RAW / "chain_all.jsonl").open(encoding="utf-8") as f:
        for line in f:
            x = json.loads(line)
            bn[x["slot"]] = x["block_number"]
    items = [(s, bn[s]) for s in sample if s in bn]
    print(f"抽樣 slot {len(sample)}，有區塊高度 {len(items)}", flush=True)
    done = set()
    if OUT.exists():
        with OUT.open(encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    done.add(json.loads(line)["slot"])
    todo = [it for it in items if it[0] not in done]
    if limit:
        todo = todo[:limit]
    print(f"待抓 {len(todo)}（已有 {len(done)}）", flush=True)
    t0 = time.time()
    ok = 0
    with OUT.open("a", encoding="utf-8", newline="\n") as f, ThreadPoolExecutor(max_workers=WORKERS) as ex:
        for i, res in enumerate(ex.map(one, todo), 1):
            if res is not None:
                f.write(json.dumps(res, separators=(",", ":")) + "\n")
                ok += 1
            if i % 100 == 0:
                f.flush()
                el = time.time() - t0
                print(f"{i}/{len(todo)} 成功 {ok} {el:.0f}s 預估剩 {el / i * (len(todo) - i) / 60:.0f} 分 "
                      f"RPC 失敗累計 {_stat['fail']}", flush=True)
    print(f"完成，成功 {ok}/{len(todo)}", flush=True)


if __name__ == "__main__":
    main()
