"""交易層級 MEV 分類用的共用函式（50_fetch_block_txs.py、51_mev_types.py 共用）。

做兩件事：
1. extract_block()：把一個區塊的「交易收據＋內部呼叫追蹤」壓成每筆交易的精簡紀錄
   - 付給 Builder 的錢：優先費（(實付 gas 價 − base fee) × gas 用量）＋ 直接轉給 Builder 位址的 ETH
   - 每個位址在這筆交易中各種資產的淨變化（ERC-20 Transfer 事件＋內部呼叫的 ETH 轉帳；ETH 與 WETH 視為同一種資產 "ETH"）
   - 交易池：在這筆交易中「至少一種資產淨增加、另一種淨減少」的位址（不含交易發起人、被呼叫的合約、Builder）
   - 清算事件：Aave/Spark、Compound v2/v3、Morpho、Euler、Liquity 等
2. 分類規則在 51_mev_types.py，這裡只放抽取。

不依賴任何協議清單判斷「兌換」，所以 Uniswap v2/v3、Curve、Balancer、各種 DEX 都會被當成交易池；
Uniswap v4 與 Balancer 把所有池子放在同一個合約，另外用 Swap 事件的池子 id 數有幾個池子。
"""

ZERO = "0x0000000000000000000000000000000000000000"
WETH = "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2"
UNIV4_PM = "0x000000000004444c5dc75cb358380d2e3de08a90"
BAL_V2_VAULT = "0xba12222222228d8ba445958a75a0704d566bf2c8"

# ---------- keccak-256（不另外安裝套件） ----------
_RC = [0x0000000000000001, 0x0000000000008082, 0x800000000000808A, 0x8000000080008000, 0x000000000000808B,
       0x0000000080000001, 0x8000000080008081, 0x8000000000008009, 0x000000000000008A, 0x0000000000000088,
       0x0000000080008009, 0x000000008000000A, 0x000000008000808B, 0x800000000000008B, 0x8000000000008089,
       0x8000000000008003, 0x8000000000008002, 0x8000000000000080, 0x000000000000800A, 0x800000008000000A,
       0x8000000080008081, 0x8000000000008080, 0x0000000080000001, 0x8000000080008008]
_ROT = [[0, 36, 3, 41, 18], [1, 44, 10, 45, 2], [62, 6, 43, 15, 61], [28, 55, 25, 21, 56], [27, 20, 39, 8, 14]]
_M = (1 << 64) - 1


def _rol(x, n):
    return ((x << n) | (x >> (64 - n))) & _M if n else x


def _f(A):
    for rc in _RC:
        C = [A[x][0] ^ A[x][1] ^ A[x][2] ^ A[x][3] ^ A[x][4] for x in range(5)]
        D = [C[(x - 1) % 5] ^ _rol(C[(x + 1) % 5], 1) for x in range(5)]
        A = [[A[x][y] ^ D[x] for y in range(5)] for x in range(5)]
        B = [[0] * 5 for _ in range(5)]
        for x in range(5):
            for y in range(5):
                B[y][(2 * x + 3 * y) % 5] = _rol(A[x][y], _ROT[x][y])
        A = [[B[x][y] ^ ((~B[(x + 1) % 5][y]) & B[(x + 2) % 5][y]) for y in range(5)] for x in range(5)]
        A[0][0] ^= rc
    return A


def keccak256(data: bytes) -> bytes:
    rate = 136
    p = bytearray(data) + b"\x01" + b"\x00" * ((rate - (len(data) + 1) % rate) % rate)
    p[-1] |= 0x80
    A = [[0] * 5 for _ in range(5)]
    for off in range(0, len(p), rate):
        blk = p[off:off + rate]
        for i in range(rate // 8):
            x, y = i % 5, i // 5
            A[x][y] ^= int.from_bytes(blk[8 * i:8 * i + 8], "little")
        A = _f(A)
    out = b"".join(A[i % 5][i // 5].to_bytes(8, "little") for i in range(4))
    return out


def topic(sig: str) -> str:
    return "0x" + keccak256(sig.encode()).hex()


T_TRANSFER = topic("Transfer(address,address,uint256)")
T_DEPOSIT = topic("Deposit(address,uint256)")
T_WITHDRAWAL = topic("Withdrawal(address,uint256)")
T_V4_SWAP = topic("Swap(bytes32,address,int128,int128,uint160,uint128,int24,uint24)")
T_BAL_SWAP = topic("Swap(bytes32,address,address,uint256,uint256)")
LIQ_TOPICS = {
    topic("LiquidationCall(address,address,address,uint256,uint256,address,bool)"): "aave_spark",
    topic("LiquidateBorrow(address,address,uint256,address,uint256)"): "compound_v2",
    topic("AbsorbCollateral(address,address,address,uint256,uint256)"): "compound_v3",
    topic("Liquidate(bytes32,address,address,uint256,uint256,uint256,uint256,uint256)"): "morpho_blue",
    topic("Liquidate(address,address,address,address,uint256,uint256,uint256)"): "euler_v2",
    topic("Liquidation(uint256,uint256,uint256,uint256)"): "liquity_v1",
    topic("Bark(bytes32,address,uint256,uint256,uint256,address,uint256)"): "maker",
}


def _addr(t):
    return "0x" + t[-40:].lower()


def extract_block(block, receipts, traces):
    """回傳區塊層級資訊與每筆交易的精簡紀錄。只存「有交易池、清算或直接付錢給 Builder」的交易，其餘加總。"""
    miner = block["miner"].lower()
    base = int(block["baseFeePerGas"], 16)
    txs = block["transactions"]
    # 內部呼叫：只取成功的 call / create 的 ETH 轉帳（父呼叫失敗的子呼叫也跳過）
    eth_moves = {}
    failed = {}
    for tr in traces:
        pos = tr.get("transactionPosition")
        if pos is None:
            continue
        ta = tuple(tr.get("traceAddress", []))
        fl = failed.setdefault(pos, [])
        if tr.get("error"):
            fl.append(ta)
            continue
        if any(ta[:len(f)] == f for f in fl):
            continue
        a = tr.get("action", {})
        typ = tr.get("type")
        if typ == "call" and a.get("callType") not in ("call",):
            continue
        if typ not in ("call", "create"):
            continue
        v = int(a.get("value", "0x0"), 16)
        if v == 0:
            continue
        frm = a["from"].lower()
        to = (a.get("to") or (tr.get("result") or {}).get("address") or "").lower()
        if not to:
            continue
        eth_moves.setdefault(pos, []).append((frm, to, v))

    out_txs = []
    rest_prio = 0
    rest_n = 0
    builder_out = 0  # Builder 自己發的交易（付 Proposer、退款）的金額
    builder_out_n = 0
    tot_prio = 0
    tot_cb = 0
    for i, (t, r) in enumerate(zip(txs, receipts)):
        frm = t["from"].lower()
        to = (t.get("to") or "").lower()
        gas = int(r["gasUsed"], 16)
        egp = int(r["effectiveGasPrice"], 16)
        prio = (egp - base) * gas
        tot_prio += prio
        if frm == miner:
            builder_out += int(t["value"], 16)
            builder_out_n += 1
            continue
        d = {}

        def add(addr, asset, amt):
            if amt == 0:
                return
            x = d.setdefault(addr, {})
            x[asset] = x.get(asset, 0) + amt

        for (a, b, v) in eth_moves.get(i, []):
            add(a, "ETH", -v)
            add(b, "ETH", v)
        liq = []
        v4_pools = set()
        bal_pools = set()
        ok = r["status"] == "0x1"
        for lg in (r["logs"] if ok else []):
            tp = lg["topics"]
            if not tp:
                continue
            t0 = tp[0]
            la = lg["address"].lower()
            if t0 == T_TRANSFER and len(tp) == 3 and len(lg["data"]) == 66:
                amt = int(lg["data"], 16)
                asset = "ETH" if la == WETH else la
                add(_addr(tp[1]), asset, -amt)
                add(_addr(tp[2]), asset, amt)
            elif la == WETH and t0 == T_DEPOSIT and len(tp) == 2:
                # WETH 合約收了 ETH（內部呼叫已記），鑄 WETH 給 dst：視為 WETH 合約把同額「ETH 資產」付給 dst
                amt = int(lg["data"], 16)
                add(WETH, "ETH", -amt)
                add(_addr(tp[1]), "ETH", amt)
            elif la == WETH and t0 == T_WITHDRAWAL and len(tp) == 2:
                amt = int(lg["data"], 16)
                add(_addr(tp[1]), "ETH", -amt)
                add(WETH, "ETH", amt)
            elif t0 == T_V4_SWAP and la == UNIV4_PM:
                v4_pools.add(tp[1])
            elif t0 == T_BAL_SWAP and la == BAL_V2_VAULT:
                bal_pools.add(tp[1])
            elif t0 in LIQ_TOPICS:
                liq.append(LIQ_TOPICS[t0])
        d = {a: {k: v for k, v in x.items() if v != 0} for a, x in d.items()}
        d = {a: x for a, x in d.items() if x}
        cb = max(d.get(miner, {}).get("ETH", 0), 0)
        tot_cb += cb
        venues = {}
        for a, x in d.items():
            if a in (frm, to, miner, ZERO, WETH):
                continue
            if any(v > 0 for v in x.values()) and any(v < 0 for v in x.values()):
                venues[a] = {k: str(v) for k, v in x.items()}
        if not venues and not liq and cb == 0:
            rest_prio += prio
            rest_n += 1
            continue
        # 交易發起人＋被呼叫合約（若被呼叫的就是交易池，不算進去）的資產淨變化
        sd = {}
        for a in {frm, to} - set(venues) - {miner, ""}:
            for k, v in d.get(a, {}).items():
                sd[k] = sd.get(k, 0) + v
        sd = {k: str(v) for k, v in sd.items() if v != 0}
        out_txs.append({
            "i": i, "h": t["hash"], "from": frm, "to": to, "ok": ok, "gas": gas, "prio": str(prio), "cb": str(cb),
            "venues": venues, "v4": len(v4_pools), "bal": len(bal_pools), "liq": liq, "sd": sd,
        })
    return {
        "block_number": int(block["number"], 16), "miner": miner, "base_fee": base, "n_tx": len(txs),
        "tot_prio": str(tot_prio), "tot_cb": str(tot_cb), "rest_prio": str(rest_prio), "rest_n": rest_n,
        "builder_out": str(builder_out), "builder_out_n": builder_out_n, "txs": out_txs,
    }
