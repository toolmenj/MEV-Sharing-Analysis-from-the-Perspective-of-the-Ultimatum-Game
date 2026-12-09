"""擴展分析 方向 1：14 天內「所有」有 relay 交付紀錄的區塊，都抓鏈上資料來算區塊總價值。

和 03 + 03b 的算法相同，只是一次做完：
  1. 讀整個區塊，找「金額等於得標價」的付款交易
  2. miner 位址付款 → kind=miner；其他位址付款 → kind=other，另外查付款位址前後餘額；找不到 → kind=none
  3. 查 miner 位址在該區塊前後的餘額
輸出：data/raw/chain_all.jsonl（可中斷後續跑，已抓過的 slot 會跳過）
用法：python analysis/10_fetch_chain_all.py
"""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
spec = importlib.util.spec_from_file_location("fc", Path(__file__).with_name("03_fetch_chain.py"))
fc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fc)
# mevblocker 的節點約一半的歷史餘額查詢會失敗（2026-11-23 實測 2/5 成功）→ 換成 blastapi（5/5 成功）
fc.RPCS = ["https://eth.drpc.org", "https://eth-mainnet.public.blastapi.io"]
fc._fail = {r: 0 for r in fc.RPCS}


def one(d):
    n = int(d["block_number"])
    v = int(d["value"])
    b = fc.rpc("eth_getBlockByNumber", [hex(n), True])
    if b is None:
        return None
    miner = b["miner"].lower()
    txs = b["transactions"]
    match = [t for t in txs if int(t["value"], 16) == v]
    res = {
        "slot": int(d["slot"]), "block_number": n,
        "hash_matches_relay": b["hash"].lower() == d["block_hash"].lower(),
        "miner": miner, "extra_data": b["extraData"],
        "base_fee": int(b["baseFeePerGas"], 16), "gas_used": int(b["gasUsed"], 16), "n_tx": len(txs),
    }
    if any(t["from"].lower() == miner for t in match):
        res["kind"] = "miner"
    elif match:
        payer = match[-1]["from"].lower()
        p1, p0 = fc.bal(payer, n), fc.bal(payer, n - 1)
        if p1 is None or p0 is None:
            return None
        res.update({"kind": "other", "payer": payer, "payer_balance_after": p1, "payer_balance_before": p0})
    else:
        res["kind"] = "none"
    b1, b0 = fc.bal(miner, n), fc.bal(miner, n - 1)
    if b1 is None or b0 is None:
        return None
    res["miner_balance_after"], res["miner_balance_before"] = b1, b0
    return res


def main():
    delivered = fc.load_delivered()
    items = [(str(s), d) for s, d in sorted(delivered.items())]
    fc.run(one, items, RAW / "chain_all.jsonl", "全部區塊")
    print("RPC 失敗累計", fc._fail, flush=True)


if __name__ == "__main__":
    main()
