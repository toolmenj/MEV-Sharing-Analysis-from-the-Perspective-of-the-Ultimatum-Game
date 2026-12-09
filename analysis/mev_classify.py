"""把 50_fetch_block_txs.py 的精簡交易紀錄分成 MEV 種類（51_mev_types.py 用）。

類別（優先順序由上而下，一筆交易只屬於一類）：
  sandwich    三明治攻擊：同一個操作者在同一個交易池，前一筆與後一筆方向相反，中間夾著別人同方向的兌換
  liquidation 清算：有借貸協議的清算事件
  intent      意圖結算：CoW、UniswapX 等由解算者代使用者成交的合約（會被誤判成套利，所以先分出來）
  atomic_arb  原子套利：一筆交易碰到兩個以上交易池，交易池合計每種資產都只出不進、至少一種淨流出（＝繞一圈賺到錢）
  nonatomic   疑似非原子套利（多為 CEX-DEX）：私有合約只做單向兌換（交易池合計收一種、付另一種），另一邊在鏈外看不到
  other       其他（一般使用者交易、轉帳等）
三明治中被夾的交易另外標 victim=True，但類別仍是 other（它們是使用者）。
"""
from collections import defaultdict

# 意圖結算合約（地址取自各協議官方文件；遇到這些合約一律歸 intent）
INTENT_CONTRACTS = {
    "0x9008d19f58aabd9ed0d60971565aa8510560ab41": "CoW Protocol",
    "0x00000011f84b9aa48e5f8aa8b9897600006289be": "UniswapX V2 Dutch",
    "0x6000da47483062a0d734ba3dc7576ce6a0b645c4": "UniswapX Exclusive Dutch",
}
PUBLIC_MIN_SENDERS = 10  # 一個合約被 ≥10 個不同位址呼叫 → 視為公開合約（路由器、聚合器），不當成 Searcher 的私有合約
PM = "0x000000000004444c5dc75cb358380d2e3de08a90"
VAULT = "0xba12222222228d8ba445958a75a0704d566bf2c8"


def n_pools(tx):
    n = len(tx["venues"])
    if PM in tx["venues"] and tx["v4"] > 1:
        n += tx["v4"] - 1
    if VAULT in tx["venues"] and tx["bal"] > 1:
        n += tx["bal"] - 1
    return n


def deltas(tx, add_cb=True):
    g = {k: int(v) for k, v in tx["sd"].items()}
    if add_cb:
        g["ETH"] = g.get("ETH", 0) + int(tx["cb"])
    return {k: v for k, v in g.items() if v != 0}


def venue_loss(tx):
    """交易池合計的資產淨流出（正＝交易池付出去）。用交易池這一邊量 Searcher 的毛利：
    Searcher 在自己多個地址間搬錢（例如從金庫調資金）會互相抵銷，不會被誤算成獲利。
    直接付給 Builder 的錢也來自這裡，所以這已經是「付給 Builder 之前」的毛利。"""
    g = defaultdict(int)
    for vd in tx["venues"].values():
        for k, v in vd.items():
            g[k] -= int(v)
    return {k: v for k, v in g.items() if v != 0}


def direction(vd):
    """交易池收進哪些資產（排序後的 tuple）。"""
    return tuple(sorted(k for k, v in vd.items() if int(v) > 0)), tuple(sorted(k for k, v in vd.items() if int(v) < 0))


def public_contracts(blocks):
    senders = defaultdict(set)
    for b in blocks:
        for t in b["txs"]:
            senders[t["to"]].add(t["from"])
    return {a for a, s in senders.items() if len(s) >= PUBLIC_MIN_SENDERS}


NONATOMIC_MIN_BLOCK_FRAC = 0.01  # CEX-DEX 機器人幾乎每個區塊都在做；同一合約出現在 ≥1% 的抽樣區塊才算


def finalize_nonatomic(blocks):
    """單向兌換的私有合約很多是一般使用者的錢包合約；只保留「高頻出現」的合約，其餘改回 other。"""
    seen = defaultdict(set)
    for b in blocks:
        for t in b["txs"]:
            if t.get("cat") == "nonatomic":
                seen[t["to"]].add(b["block_number"])
    need = max(3, NONATOMIC_MIN_BLOCK_FRAC * len(blocks))
    keep = {a for a, s in seen.items() if len(s) >= need}
    for b in blocks:
        for t in b["txs"]:
            if t.get("cat") == "nonatomic" and t["to"] not in keep:
                t["cat"] = "other"
    return keep


def classify_block(b, public):
    txs = [t for t in b["txs"] if t["ok"]]
    for t in b["txs"]:
        t["cat"] = "other"
        t["victim"] = False
        t["pair"] = None
    actor = {}
    for t in txs:
        a = {t["from"]}
        if t["to"] and t["to"] not in public and t["to"] not in INTENT_CONTRACTS:
            a.add(t["to"])
        actor[t["i"]] = a
    # 1. 三明治
    by_venue = defaultdict(list)
    for t in txs:
        for v, vd in t["venues"].items():
            by_venue[v].append((t, direction(vd)))
    used = set()
    for v, lst in by_venue.items():
        for x in range(len(lst)):
            f, (fin, fout) = lst[x]
            if f["i"] in used or not fin or not fout:
                continue
            for y in range(x + 2, len(lst)):
                k, (kin, kout) = lst[y]
                if k["i"] in used or not (actor[f["i"]] & actor[k["i"]]):
                    continue
                if kin != fout or kout != fin:
                    continue
                vic = [t for t, d in lst[x + 1:y] if d == (fin, fout) and not (actor[t["i"]] & actor[f["i"]])]
                if vic:
                    f["cat"] = k["cat"] = "sandwich"
                    f["pair"] = k["pair"] = f["i"]
                    for t in vic:
                        t["victim"] = True
                    used.update({f["i"], k["i"]})
                    break
    # 2–5
    for t in txs:
        if t["cat"] == "sandwich":
            continue
        g = venue_loss(t)
        np_ = n_pools(t)
        private = t["to"] and t["to"] not in public
        if t["liq"]:
            t["cat"] = "liquidation"
        elif t["to"] in INTENT_CONTRACTS:
            t["cat"] = "intent"
        elif np_ >= 2 and g and all(v >= 0 for v in g.values()):
            t["cat"] = "atomic_arb"
        elif np_ >= 1 and private and any(v > 0 for v in g.values()) and any(v < 0 for v in g.values()):
            t["cat"] = "nonatomic"
    return b
