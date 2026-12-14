"""產生 slides/demo.ipynb（分段式 DEMO），並實際執行一次存下輸出。
用法：python slides/make_demo_nb.py slides/demo.ipynb
"""
import base64, os, sys
import nbformat as nbf
from nbclient import NotebookClient

out = sys.argv[1]
nb = nbf.v4.new_notebook()
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
C = []

C.append(md("""# 鏈上資料 DEMO

**用法：先執行「0. 準備」，之後每一段都可以單獨執行**（點那一格左邊的 ▶），挑想 DEMO 的段落跑就好，不用照順序。

| 段落 | 內容 | 資料 | 執行時間 |
|---|---|---|---|
| A | 最新 200 個區塊由誰得標 | **現場抓** | 約 5 秒 |
| B | 完整分析一個剛成交的區塊（出價過程、對手出價、區塊價值、分潤） | **現場抓** | 約 15 秒 |
| C | 資料規模：14 天、7 個 relay、九萬多個區塊 | 11 月資料 | 約 20 秒 |
| D | 市場集中度：誰贏最多、每日 HHI | 11 月資料 | 約 20 秒（和 C 共用） |
| E | 結果一：得標價貼著第二名（0.9997） | 11 月資料 | 幾秒 |
| F | 結果二：Proposer 只拿六成多（64%） | 11 月資料 | 約 10 秒 |
| G | 結果三：差別在誰得標，不在有幾家（含迴歸） | 11 月資料 | 幾秒 |
| H | 外部選項：自己建塊能賺多少 | 11 月資料 | 幾秒 |
| I | 公平偏好：分潤很低的區塊照樣被採用 | 11 月資料 | 幾秒 |
| J | 第四部分：Builder 收入來自哪幾種 MEV；只看 Titan，各類區塊的分潤與 Builder 留多少 | 11 月資料（一萬個區塊逐筆分類） | 約 10 秒 |
| K | 第四部分：現場把一個剛成交區塊的每筆交易分類（三明治、原子套利…） | **現場抓** | 約 10 秒 |

現場段落（A、B、K）沒有網路時會自動改用 11 月抓好的資料，圖的標題會註明。"""))

C.append(md("## 0. 準備（每次打開先跑這一格）"))
C.append(code(r'''import json, gzip, pathlib, collections, functools, time, warnings
import requests, numpy as np, pandas as pd, matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, LogLocator
from scipy import stats
warnings.filterwarnings("ignore")
plt.rcParams["font.sans-serif"] = ["Microsoft JhengHei", "PingFang TC", "Noto Sans CJK TC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 13

ROOT = pathlib.Path.cwd()
while not (ROOT / "data" / "processed").exists() and ROOT != ROOT.parent:
    ROOT = ROOT.parent
RAW, PROC, RES = ROOT / "data" / "raw", ROOT / "data" / "processed", ROOT / "results"
ETH, GENESIS = 1e18, 1606824023
NAVY, RED, GREEN, GREY = "#1f3a5f", "#c0392b", "#2e7d32", "#888888"

def jl(p):
    with open(p, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]

def decode_extra(h):
    try:
        s = bytes.fromhex(h[2:]).decode("utf-8", "ignore")
    except Exception:
        return ""
    return "".join(ch for ch in s if ch.isprintable() and ord(ch) < 0x2000).strip()

def clean(name):
    return "".join(ch for ch in str(name) if ord(ch) < 0x2000).strip() or "（未標名）"

# Builder 金鑰 → 同一家（用收款位址歸併）→ 名稱
pk = pd.DataFrame(jl(RAW / "builder_pubkeys.jsonl"))
pk["_key"] = pk["_key"].str.lower()
pk["extra"] = pk["extra_data"].map(decode_extra)
entity_of_key = dict(zip(pk["_key"], pk["miner"]))
label_of_entity = pk.groupby("miner")["extra"].agg(lambda s: collections.Counter(s).most_common(1)[0][0]).to_dict()
def entity(key):
    return entity_of_key.get(key.lower(), key.lower())
def name(ent):
    return clean(label_of_entity.get(ent, "")) if ent in label_of_entity else "（對照表以外）"

@functools.cache
def delivered():
    """11/4–11/18 全部 relay 的成交紀錄，同一個 slot 只留一筆"""
    rows = []
    for p in sorted(RAW.glob("delivered_*.jsonl")):
        relay = p.stem.replace("delivered_", "")
        for x in jl(p):
            rows.append((int(x["slot"]), relay, x["builder_pubkey"].lower(), int(x["value"]), x["proposer_fee_recipient"].lower()))
    dl = pd.DataFrame(rows, columns=["slot", "relay", "builder_pubkey", "value_wei", "fee_recipient"])
    win = dl.sort_values(["slot", "relay"]).drop_duplicates("slot").set_index("slot")
    win["entity"] = win["builder_pubkey"].map(entity)
    win["day"] = pd.to_datetime(GENESIS + win.index.to_series() * 12, unit="s").dt.strftime("%m-%d")
    return dl, win

@functools.cache
def slots(n="1000"):
    """抽樣區塊的分析表（04_analyze.py 的產物）：n="1000" 第一輪抽樣、n="10k" 一萬個區塊"""
    df = pd.read_csv(PROC / ("slots.csv" if n == "1000" else "slots_10k.csv"))
    df["ratio"] = df["rival_best_before_eth"] / df["winning_bid_eth"]
    ok = df["chain_ok"].astype(bool) & ~df["miner_is_proposer"].fillna(False).astype(bool)
    df["share"] = np.where(ok, df["winning_bid_eth"] / df["block_value_eth"], np.nan)
    df["share_ok"] = ok & (df["block_value_eth"] > 0) & df["payment_tx_from_miner"].fillna(False).astype(bool)
    return df

def ols(y, X, names):
    """最小平方法，異質變異穩健標準誤（HC1），與 04_analyze.py 相同"""
    X = np.column_stack([np.ones(len(y))] + list(X)); names = ["常數"] + names
    XtX = np.linalg.inv(X.T @ X); b = XtX @ X.T @ y; e = y - X @ b
    n, k = X.shape
    V = XtX @ ((X * e[:, None]).T @ (X * e[:, None])) @ XtX * n / (n - k)
    se = np.sqrt(np.diag(V)); p = 2 * (1 - stats.t.cdf(np.abs(b / se), n - k))
    return pd.DataFrame({"係數": b, "標準誤": se, "p 值": p}, index=names).round(4), n

def eth_axis(ax, axis="y"):
    a = ax.yaxis if axis == "y" else ax.xaxis
    a.set_major_locator(LogLocator(subs=(1, 2, 5)))
    a.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    a.set_minor_formatter(FuncFormatter(lambda v, _: ""))

import sys
sys.path.insert(0, str(ROOT / "analysis"))
import mev_classify as MC, mev_txlib as MT   # 第四部分的分類規則（analysis/mev_classify.py）
CATS = ["sandwich", "nonatomic", "atomic_arb", "liquidation", "intent", "other"]
MEV = CATS[:-1]
CAT_ZH = {"sandwich": "三明治", "nonatomic": "疑似 CEX-DEX", "atomic_arb": "原子套利", "liquidation": "清算",
          "intent": "意圖結算", "other": "一般交易"}
DOM_ZH = {"mostly_non_mev": "一般手續費為主", **{c: CAT_ZH[c] + "為主" for c in MEV}}

@functools.cache
def mev_blocks():
    """一萬個區塊逐筆分類（和 51_mev_types.py 相同）。回傳：區塊、公開合約清單、CEX-DEX 合約清單"""
    blocks = jl(RAW / "block_txs_10k.jsonl")
    public = MC.public_contracts(blocks)
    for b in blocks:
        MC.classify_block(b, public)
    keep = MC.finalize_nonatomic(blocks)
    return blocks, public, keep

def revenue_by_cat(b):
    """一個區塊付給 Builder 的錢（優先費 + 直接轉給 Builder 的 ETH），依交易種類加總"""
    r = dict.fromkeys(CATS, 0.0)
    r["other"] += int(b["rest_prio"]) / ETH
    for t in b["txs"]:
        r[t["cat"]] += (int(t["prio"]) + int(t["cb"])) / ETH
    return r

def dominant(r):
    mev = sum(r[c] for c in MEV); rev = mev + r["other"]
    if mev <= 0 or rev <= 0 or mev / rev < 0.5:
        return "mostly_non_mev"
    return max(MEV, key=lambda c: r[c])

print("專案資料夾：", ROOT.name)
print("認得的 Builder 金鑰：", len(entity_of_key), "把，歸成", len(label_of_entity), "家")'''))

# ---------------- A
C.append(md("## A. 現場：最新 200 個區塊由誰得標\n\nrelay 的成交紀錄是公開的，不用帳號。現場向三個 relay 抓最新紀錄。"))
C.append(code(r'''RELAYS = {"ultrasound": "https://relay.ultrasound.money",
          "titan": "https://titanrelay.xyz",
          "flashbots": "https://boost-relay.flashbots.net"}
DELIVERED = "/relay/v1/data/bidtraces/proposer_payload_delivered"

rows, source = [], "現場抓取"
for r_name, base in RELAYS.items():
    try:
        got = requests.get(base + DELIVERED, params={"limit": 200}, timeout=15).json()
        rows += got
        print(f"{r_name:11s} 抓到 {len(got)} 筆")
    except Exception as e:
        print(f"{r_name:11s} 連不上（{type(e).__name__}）")
if not rows:
    source = "離線資料：11 月抓的"
    for f in ["delivered_ultrasound.jsonl", "delivered_titan.jsonl", "delivered_flashbots.jsonl"]:
        rows += jl(RAW / f)[-200:]

live = pd.DataFrame(rows)
live["slot"] = live["slot"].astype(int)
live = live.drop_duplicates("slot").sort_values("slot").tail(200)
live["得標價_ETH"] = live["value"].astype(float) / ETH
live["Builder"] = live["builder_pubkey"].map(lambda k: name(entity(k)))
print(f"\n資料來源：{source}，共 {len(live)} 個區塊，slot {live.slot.min()} – {live.slot.max()}")

share = live["Builder"].value_counts(normalize=True) * 100
share = share[share >= 1].head(8)[::-1]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(14, 5))
a1.barh(share.index, share.values, color=NAVY)
for y, v in enumerate(share.values):
    a1.text(v + 0.5, y, f"{v:.0f}%", va="center")
a1.set_xlabel("得標區塊占比（%）"); a1.set_title(f"最新 {len(live)} 個區塊由誰得標（{source}）")
a2.plot(live["slot"], live["得標價_ETH"], ".", color=RED)
a2.set_yscale("log"); eth_axis(a2)
a2.set_xlabel("slot"); a2.set_ylabel("得標價（ETH，對數刻度）")
a2.set_title(f"每個區塊付給 Proposer 的錢（中位數 {live['得標價_ETH'].median():.4f} ETH）")
a2.ticklabel_format(axis="x", style="plain", useOffset=False)
plt.tight_layout(); plt.show()
live[["slot", "block_number", "Builder", "得標價_ETH", "num_tx"]].tail(5)'''))

# ---------------- B
C.append(md("""## B. 現場：完整分析一個剛成交的區塊

研究裡對每個抽樣區塊做的事，在這裡現場對一個區塊做一次：
1. 向 relay 抓這個 slot **所有 Builder 的出價**（flashbots relay 的出價清單是完整的，不會被截斷）
2. 找出得標那筆出價送達的時間，算「**得標當下，其他 Builder 還有效的最高出價**」
3. 向以太坊節點查 Builder 收款位址在這個區塊前後的餘額，算出**區塊價值**
4. 算出兩個比值：對手最高出價 ÷ 得標價（結果一）、得標價 ÷ 區塊價值（結果二）"""))
C.append(code(r'''FB = "https://boost-relay.flashbots.net"
RPCS = ["https://eth.drpc.org", "https://ethereum-rpc.publicnode.com", "https://rpc.mevblocker.io"]

def rpc(method, params):
    for url in RPCS:
        try:
            r = requests.post(url, json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params}, timeout=20).json()
            if "result" in r:
                return r["result"]
        except Exception:
            pass
    raise RuntimeError("以太坊節點都連不上")

source = "現場抓取"
try:
    # 1. 最新一個由 flashbots relay 交付的區塊，以及這個 slot 的全部出價
    #    最新的區塊出價紀錄可能還沒整理好 → 從最近 10 個往前找，挑第一個找得到得標那筆出價的
    for w in requests.get(FB + DELIVERED, params={"limit": 10}, timeout=15).json():
        bids = requests.get(FB + "/relay/v1/data/bidtraces/builder_blocks_received", params={"slot": w["slot"]}, timeout=30).json()
        if any(b["block_hash"] == w["block_hash"] for b in bids):
            break
    else:
        raise RuntimeError("最近 10 個區塊都抓不到完整的出價清單")
    bids = pd.DataFrame([{"key": b["builder_pubkey"].lower(), "eth": int(b["value"]) / ETH,
                          "ts": int(b["timestamp_ms"]), "hash": b["block_hash"]} for b in bids])
    slot, win_key, win_eth, block_no = int(w["slot"]), w["builder_pubkey"].lower(), int(w["value"]) / ETH, int(w["block_number"])
    fee_recipient = w["proposer_fee_recipient"].lower()
    # 3. 區塊價值：Builder 收款位址（miner）的餘額變化 + 付給 Proposer 的錢
    blk = rpc("eth_getBlockByNumber", [hex(block_no), True])
    miner = blk["miner"].lower()
    after, before = int(rpc("eth_getBalance", [miner, hex(block_no)]), 16), int(rpc("eth_getBalance", [miner, hex(block_no - 1)]), 16)
    last = blk["transactions"][-1]
    pay_ok = last["from"].lower() == miner and abs(int(last["value"], 16) / ETH - win_eth) < 1e-12 and miner != fee_recipient
    builder_keep = (after - before) / ETH
    value_eth = builder_keep + win_eth if pay_ok else np.nan
    n_tx = len(blk["transactions"])
except Exception as e:
    # 沒有網路：改用 11 月抓好的一個抽樣區塊
    print("現場抓取失敗（", type(e).__name__, "），改用 11 月的資料")
    source = "離線資料：11 月抓的"
    df1 = slots("1000")
    row = df1[df1["winning_bid_found"] & df1["has_rival_before"] & df1["share_ok"] & (df1["ratio_single_complete_relay"].notna())].iloc[0]
    slot = int(row["slot"])
    rec = json.load(gzip.open(RAW / "bids" / f"{slot}.json.gz", "rt", encoding="utf-8"))
    _, win_all = delivered()
    wr = win_all.loc[slot]
    win_key, win_eth = wr["builder_pubkey"], wr["value_wei"] / ETH
    lst = next(l for r_, l in rec["relays"].items() if r_ in ("flashbots", "bloxroute_regulated", "agnostic") and l)
    bids = pd.DataFrame([{"key": k.lower(), "eth": int(v) / ETH, "ts": int(t), "hash": h} for k, v, t, h in lst])
    block_no, n_tx = "（離線）", "（離線）"
    builder_keep, value_eth, pay_ok = row["builder_net_eth"], row["block_value_eth"], True

# 2. 得標那筆出價送達的時間；每個（對手）金鑰在那之前的「最後一筆」才是有效出價
win_ent = entity(win_key)
bids["entity"] = bids["key"].map(entity)
bids["Builder"] = bids["entity"].map(name)
slot_start = (GENESIS + slot * 12) * 1000
bids["秒"] = (bids["ts"] - slot_start) / 1000
win_row = bids[bids["eth"].sub(win_eth).abs() < 1e-12].sort_values("ts")
t_win = win_row["ts"].min() if len(win_row) else bids["ts"].max()
rivals = bids[(bids["entity"] != win_ent) & (bids["ts"] <= t_win)].sort_values("ts").groupby("key").tail(1)
rival_best = rivals["eth"].max() if len(rivals) else np.nan
rival_name = rivals.loc[rivals["eth"].idxmax(), "Builder"] if len(rivals) else "（無）"

print(f"資料來源：{source}")
print(f"slot {slot}，區塊 {block_no}，{n_tx} 筆交易")
print(f"這個 slot 共收到 {len(bids)} 筆出價，來自 {bids['entity'].nunique()} 家 Builder")
print(f"得標：{name(win_ent)}，出價 {win_eth:.5f} ETH")
print(f"得標當下對手最高有效出價：{rival_name}，{rival_best:.5f} ETH")
print(f"  → 對手最高出價 ÷ 得標價 = {rival_best / win_eth:.4f}　（模型預測 1；研究中位數 0.9997）")
if pay_ok:
    print(f"Builder 收款位址在這個區塊的餘額變化（已付完 Proposer）：{builder_keep:+.5f} ETH")
    print(f"區塊價值 = {builder_keep:.5f} + {win_eth:.5f} = {value_eth:.5f} ETH")
    print(f"  → Proposer 分潤 = 得標價 ÷ 區塊價值 = {win_eth / value_eth:.1%}　（研究中位數 64%）")
else:
    print("這個區塊的付款方式不是「Builder 位址最後一筆直接付給 Proposer」，研究裡也會排除，算不出區塊價值。")

# 圖：出價隨時間上升
top = bids.groupby("Builder")["eth"].max().sort_values(ascending=False).head(6).index
fig, ax = plt.subplots(figsize=(12, 5.5))
for i, b in enumerate(top):
    g = bids[bids["Builder"] == b].sort_values("秒")
    ax.plot(g["秒"], g["eth"], ".-", ms=4, lw=0.8, label=b, color=plt.cm.tab10(i))
ax.scatter([(t_win - slot_start) / 1000], [win_eth], s=250, marker="*", color=RED, zorder=5, label="得標出價")
ax.axhline(rival_best, color=GREY, ls="--", lw=1, label=f"得標當下對手最高出價 {rival_best:.4f}")
if pay_ok:
    ax.axhline(value_eth, color=GREEN, ls=":", lw=1.5, label=f"區塊價值 {value_eth:.4f}")
ax.set_xlabel("slot 開始後幾秒（負數 = 上一個 slot 期間就在出價）"); ax.set_ylabel("出價（ETH）")
ax.set_title(f"slot {slot}：{bids['entity'].nunique()} 家 Builder 的出價過程（{source}）")
ax.legend(fontsize=10, loc="upper left"); plt.tight_layout(); plt.show()'''))

# ---------------- C
C.append(md("## C. 資料規模\n\n11/4–11/18 共 14 天，7 個 relay 的全部成交紀錄。"))
C.append(code(r'''dl, win = delivered()
meta = json.loads((RAW / "delivered_meta.json").read_text(encoding="utf-8"))
n_range = meta["slot_hi"] - meta["slot_lo"] + 1
d1000, d10k = slots("1000"), slots("10k")
print(f"期間：{pd.to_datetime(GENESIS + meta['slot_lo'] * 12, unit='s'):%Y-%m-%d} 到 {pd.to_datetime(GENESIS + meta['slot_hi'] * 12, unit='s'):%Y-%m-%d}（UTC）")
print(f"這段期間共 {n_range:,} 個 slot，其中 {len(win):,} 個經 relay 成交（{len(win) / n_range:.1%}）")
print(f"第一輪抽樣 {len(d1000):,} 個區塊、擴大抽樣 {len(d10k):,} 個區塊，抓下所有 Builder 的出價")
print(f"每個區塊有出價的 Builder：中位數 {d1000['n_entities'].median():.0f} 家（最少 {d1000['n_entities'].min()}、最多 {d1000['n_entities'].max()}）")

cnt = dl.groupby("relay").size().sort_values()
fig, (a1, a2) = plt.subplots(1, 2, figsize=(14, 4.5))
a1.barh(cnt.index, cnt.values, color=NAVY)
for y, v in enumerate(cnt.values):
    a1.text(v, y, f" {v:,}", va="center")
a1.set_xlabel("成交紀錄筆數（同一個區塊可能出現在好幾個 relay）"); a1.set_title("7 個 relay 的成交紀錄")
a1.set_xlim(0, cnt.max() * 1.25)
a2.hist(d1000["n_entities"], bins=range(0, int(d1000["n_entities"].max()) + 2), color=NAVY)
a2.axvline(d1000["n_entities"].median(), color=RED, ls="--", label=f"中位數 {d1000['n_entities'].median():.0f} 家")
a2.set_xlabel("一個區塊有幾家 Builder 出價"); a2.set_ylabel("區塊數"); a2.set_title("每個區塊都有很多家在搶"); a2.legend()
plt.tight_layout(); plt.show()'''))

# ---------------- D
C.append(md("## D. 市場集中度：誰贏最多\n\nHHI = 各家市占的平方加總；一般把 0.25 以上視為高度集中。"))
C.append(code(r'''dl, win = delivered()
mkt = win["entity"].value_counts(normalize=True)
hhi_all = (mkt ** 2).sum()
print(f"整體 HHI：{hhi_all:.3f}；第一名 {mkt.iloc[0]:.1%}、前三名合計 {mkt.iloc[:3].sum():.1%}、得標過的 Builder 共 {len(mkt)} 家")
daily = win.groupby("day")["entity"].apply(lambda s: (s.value_counts(normalize=True) ** 2).sum())
cnt_day = win.groupby("day").size()

top = (mkt.head(8) * 100)[::-1]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(14, 4.8))
ys = list(range(len(top)))
a1.barh(ys, top.values, color=NAVY)
labs = [name(e) for e in top.index]
labs = [f"{l}（{e[:6]}）" if labs.count(l) > 1 else l for l, e in zip(labs, top.index)]
a1.set_yticks(ys); a1.set_yticklabels(labs)
for y, v in enumerate(top.values):
    a1.text(v + 0.5, y, f"{v:.1f}%", va="center")
a1.set_xlabel("得標區塊占比（%）；同名的是同一家用不同收款位址，研究中分開算"); a1.set_title(f"14 天得標市占（{len(win):,} 個區塊）")
a2.plot(daily.index, daily.values, "o-", color=NAVY)
a2.axhline(0.25, color=RED, ls="--", label="高度集中門檻 0.25")
a2.set_ylim(0, 0.6); a2.set_ylabel("HHI"); a2.set_title("每日 HHI（頭尾兩天資料不完整）")
a2.tick_params(axis="x", rotation=60); a2.legend()
plt.tight_layout(); plt.show()'''))

# ---------------- E
C.append(md("## E. 結果一：得標價貼著第二名\n\n對手最高出價 ÷ 得標價。對手出價 = 得標那筆出價送達時，其他 Builder 還有效的最高出價。模型預測是 1。"))
C.append(code(r'''fig, axes = plt.subplots(1, 3, figsize=(17, 4.6))
for ax, (lab, df) in zip(axes[:2], [("第一輪抽樣", slots("1000")), ("一萬個區塊", slots("10k"))]):
    a = df[df["winning_bid_found"] & df["has_rival_before"]]
    r = a["ratio"]
    ax.hist(r.clip(0, 1.2), bins=60, color=NAVY)
    ax.axvline(1, color=RED, ls="--", label="模型預測 = 1")
    ax.set_xlabel("對手最高出價 ÷ 得標價"); ax.set_ylabel("區塊數"); ax.legend()
    ax.set_title(f"{lab}：中位數 {r.median():.4f}（{len(a):,} 個）")
    print(f"{lab}：中位數 {r.median():.4f}，差距在 5% 以內 {((r - 1).abs() <= 0.05).mean():.1%}，"
          f"對手出價不到一半（接近最後通牒）{(r < 0.5).mean():.1%}")
d = slots("1000")
s = d["ratio_single_complete_relay"].dropna()
print(f"穩健性：只用出價清單完整的 relay（不會被 500 筆截斷）重算，中位數 {s.median():.4f}（{len(s)} 個）")
a = d[d["winning_bid_found"] & d["has_rival_before"] & (d["rival_best_before_eth"] > 0)]
ax = axes[2]
ax.loglog(a["rival_best_before_eth"], a["winning_bid_eth"], ".", ms=4, alpha=0.5, color=NAVY)
lim = [a[["rival_best_before_eth", "winning_bid_eth"]].min().min(), a[["rival_best_before_eth", "winning_bid_eth"]].max().max()]
ax.plot(lim, lim, color=RED, ls="--", label="得標價 = 對手出價")
eth_axis(ax, "x"); eth_axis(ax, "y")
ax.set_xlabel("對手最高出價（ETH）"); ax.set_ylabel("得標價（ETH）"); ax.set_title("每個點是一個區塊"); ax.legend()
plt.tight_layout(); plt.show()'''))

# ---------------- F
C.append(md("## F. 結果二：但 Proposer 只拿到六成多\n\n分潤 = 得標價 ÷ 區塊價值。區塊價值 = Builder 收款位址的餘額變化 + 付給 Proposer 的錢（毛額：Builder 事後的退款量不到）。"))
C.append(code(r'''# 全部區塊：每個成交區塊都查了鏈上餘額（chain_all.jsonl），算法和 12_full_share.py 相同
dl, win = delivered()
ch = pd.DataFrame(jl(RAW / "chain_all.jsonl")).set_index("slot")
d = win.join(ch, how="inner", rsuffix="_c")
d = d[d["hash_matches_relay"]].copy()
delta = (d["miner_balance_after"].astype(float) - d["miner_balance_before"].astype(float)) / ETH
oth = d["kind"] == "other"
delta[oth] += (d.loc[oth, "payer_balance_after"].astype(float) - d.loc[oth, "payer_balance_before"].astype(float)) / ETH
d["bid"] = d["value_wei"] / ETH
d["V"] = (delta + d["bid"]).astype(float)
full = d[d["kind"].isin(["miner", "other"]) & (d["miner"] != d["fee_recipient"]) & (d["V"] > 0)].copy()
full["share"] = full["bid"] / full["V"]
s1 = slots("1000"); s1 = s1[s1["share_ok"]]["share"]

print(f"全部區塊：{len(full):,} 個能算分潤，中位數 {full['share'].median():.1%}，"
      f"金額加總 {full['bid'].sum() / full['V'].sum():.1%}，Builder 倒貼（超過 100%）{(full['share'] > 1).mean():.1%}")
print(f"第一輪抽樣：{len(s1):,} 個，中位數 {s1.median():.1%}")
print(f"區塊價值中位數 {full['V'].median():.4f} ETH，得標價中位數 {full['bid'].median():.4f} ETH")

fig, ax = plt.subplots(figsize=(11, 4.6))
ax.hist(full["share"].clip(0, 1.3) * 100, bins=65, color=GREEN)
ax.axvline(full["share"].median() * 100, color=RED, ls="--", label=f"中位數 {full['share'].median():.1%}")
ax.axvline(100, color=GREY, ls=":", label="完全競爭 = 100%")
ax.set_xlabel("Proposer 分潤（%）"); ax.set_ylabel("區塊數")
ax.set_title(f"Proposer 拿到區塊價值的幾成（全部 {len(full):,} 個區塊，毛額）"); ax.legend()
plt.tight_layout(); plt.show()'''))

# ---------------- G
C.append(md("## G. 結果三：差別在誰得標，不在有幾家\n\n左：各家 Builder 得標時的分潤。右：迴歸，看分潤和「出價家數」「集中度」「是不是前兩大得標」的關係。"))
C.append(code(r'''d = slots("1000"); v = d[d["share_ok"]].copy()
g = v.groupby("winner_label")["share"].agg(["median", "size"])
g = g[g["size"] >= 20].sort_values("size", ascending=False).head(6)[::-1]
fig, ax = plt.subplots(figsize=(11, 4.6))
ax.barh([f"{clean(n)}（{s:,} 個）" for n, s in zip(g.index, g["size"])], g["median"] * 100, color=NAVY)
for y, m in enumerate(g["median"] * 100):
    ax.text(m + 1, y, f"{m:.0f}%", va="center")
ax.axvline(100, color=GREY, ls=":")
ax.set_xlabel("Proposer 分潤中位數（%）"); ax.set_title("各家 Builder 得標時，Proposer 拿到幾成（第一輪抽樣）")
plt.tight_layout(); plt.show()

# 迴歸：和報告 3.4 節相同，只用找得到得標出價時間的區塊、分潤在 0–150%
rows = []
for lab, n in [("第一輪抽樣", "1000"), ("一萬個區塊", "10k")]:
    d = slots(n)
    r = d[d["share_ok"] & d["share"].between(0, 1.5) & d["rival_best_before_eth"].notna()].copy()
    r["rival_over_value"] = (r["rival_best_before_eth"] / r["block_value_eth"]).clip(upper=1.5)
    base = [np.log(r["n_entities"].values), r["hour_hhi"].values, r["winner_is_top2"].astype(float).values,
            np.log(r["block_value_eth"].values)]
    names = ["log(出價家數)", "該小時 HHI", "前兩大得標", "log(區塊價值)"]
    for col, X, nm in [("(1)", [r["rival_over_value"].values] + base, ["對手出價÷區塊價值"] + names),
                       ("(2)", base, names)]:
        tab, nn = ols(r["share"].values, X, nm)
        rows.append(tab.drop("常數").assign(樣本=f"{lab} {col}，n={nn:,}"))
res = pd.concat(rows).reset_index(names="解釋變數")
res["顯著"] = np.where(res["p 值"] < 0.01, "＊＊", np.where(res["p 值"] < 0.05, "＊", ""))
print("應變數：Proposer 分潤。＊＊ = 1% 水準顯著，＊ = 5% 水準顯著")
print("(1) 欄的「對手出價÷區塊價值」和分潤幾乎是同一件事，只當控制變數，不當證據；看 (2) 欄即可。")
for k, g in res.groupby("樣本", sort=False):
    print(f"\n【{k}】")
    print(g[["解釋變數", "係數", "p 值", "顯著"]].to_string(index=False))'''))

# ---------------- H
C.append(md("## H. 外部選項：Proposer 自己建塊能賺多少\n\n用「隨機抽的區塊中，沒有任何 relay 成交紀錄的區塊」當作 Proposer 自己建塊的代表，看它的價值。"))
C.append(code(r'''rb = pd.DataFrame(jl(RAW / "chain_random_blocks.jsonl"))
d1 = slots("1000")
known = set(pk["miner"]) | set(d1["miner"].dropna())
nr = rb[~rb["in_relay_data"]].copy()
nr["value"] = (nr["miner_balance_after"].astype(float) - nr["miner_balance_before"].astype(float)) / ETH
local = nr[~nr["miner"].isin(known) & (nr["value"] >= 0) & (nr["value"] < 50)]
_, win = delivered()
bids_all = win["value_wei"] / ETH
L = local["value"].median()
a = d1[d1["winning_bid_found"] & d1["has_rival_before"]]
print(f"隨機抽 {len(rb):,} 個區塊，其中 {len(nr)} 個沒有 relay 紀錄，{len(local)} 個像是自己建的")
print(f"自己建塊的價值中位數 {L:.4f} ETH；交給 Builder 的得標價中位數 {bids_all.median():.4f} ETH，約 {bids_all.median() / L:.1f} 倍（粗估）")
print(f"自己建塊的價值高過對手最高出價（外部選項才是決定因素）的區塊：{(a['rival_best_before_eth'] < L).mean():.1%}")

fig, ax = plt.subplots(figsize=(11, 4.6))
bins = np.logspace(-4, 0, 50)
ax.hist(bids_all.clip(1e-4, 1), bins=bins, color=NAVY, alpha=0.6, density=True, label="交給 Builder：得標價")
ax.hist(local["value"].clip(1e-4, 1), bins=bins, color=GREEN, alpha=0.7, density=True, label="自己建塊：區塊價值")
ax.set_xscale("log"); eth_axis(ax, "x")
ax.set_xlabel("ETH（對數刻度）"); ax.set_ylabel("密度"); ax.legend()
ax.set_title(f"自己建塊 vs 交給 Builder（中位數 {L:.4f} vs {bids_all.median():.4f} ETH）")
plt.tight_layout(); plt.show()'''))

# ---------------- I
C.append(md("## I. 公平偏好：分潤很低的區塊照樣被採用\n\n實驗中，提議低於兩成常被拒絕。如果 Proposer 也在乎公平，分潤很低的區塊應該很少。"))
C.append(code(r'''s = slots("1000"); s = s[s["share_ok"]]["share"]
print(f"分潤低於 20% 的區塊：{(s < 0.2).mean():.1%}（{(s < 0.2).sum()} 個），全部都被 Proposer 採用了")
print(f"分潤低於 50% 的區塊：{(s < 0.5).mean():.1%}")
print("鏈上看到的都是「被接受」的區塊，看不到被拒絕的；但 Proposer 是由軟體自動選最高價，本來就沒有拒絕這一步。")
fig, ax = plt.subplots(figsize=(11, 4.6))
ax.hist(s.clip(0, 1.3) * 100, bins=65, color=GREEN)
ax.axvspan(0, 20, color=RED, alpha=0.12, label="實驗中常被拒絕的範圍（< 20%）")
ax.set_xlabel("Proposer 分潤（%）"); ax.set_ylabel("區塊數"); ax.legend()
ax.set_title("分潤很低的區塊也被採用：鏈上看不到公平偏好")
plt.tight_layout(); plt.show()'''))


# ---------------- J
C.append(md("""## J. 第四部分：MEV 依種類拆開

一萬個區塊、約 291 萬筆交易逐筆分類（規則在 `analysis/mev_classify.py`），看兩件事：
1. Builder 的收入來自哪幾種 MEV
2. **只看 Titan 得標的區塊**（比較同一家 Builder，避免「誰得標」混進來），各類區塊的 Proposer 分潤、Builder 每個區塊留下多少"""))
C.append(code(r'''blocks, public, keep = mev_blocks()
bd = pd.DataFrame([{"slot": b["slot"], **revenue_by_cat(b)} for b in blocks])
n_tx = sum(b["n_tx"] for b in blocks)
tot = bd[CATS].sum()
print(f"{len(blocks):,} 個區塊、{n_tx:,} 筆交易；公開合約 {len(public)} 個、CEX-DEX 合約 {len(keep)} 個")
print("Builder 收入來源：" + "、".join(f"{CAT_ZH[c]} {tot[c] / tot.sum():.1%}" for c in CATS))

# 區塊層：樣本和 51_mev_types.py 相同
m = bd.merge(slots("10k"), on="slot", how="left")
v = m[m["share_ok"]].copy()
v["dominant"] = v[CATS].apply(dominant, axis=1)
v["keep_eth"] = v["block_value_eth"] - v["winning_bid_eth"]
v["builder"] = v["winner_label"].fillna("").map(clean)
print(f"能算分潤的 {len(v):,} 個區塊中，MEV 為主的有 {(v['dominant'] != 'mostly_non_mev').sum()} 個（{(v['dominant'] != 'mostly_non_mev').mean():.1%}）")

order = ["mostly_non_mev", "atomic_arb", "sandwich", "nonatomic"]
ti = v[v["builder"].str.contains("Titan")]
g = ti.groupby("dominant").agg(區塊數=("share", "size"), 分潤中位數=("share", "median"),
                               區塊價值中位數=("block_value_eth", "median"), Builder留下中位數=("keep_eth", "median")).reindex(order)
g.index = [DOM_ZH[d] for d in g.index]
print("\n【只看 Titan 得標的區塊】")
print(g.round(4).to_string())
kb = v.groupby("builder")["keep_eth"].agg(["median", "size"]).sort_values("size", ascending=False).head(5)
print("\n各家 Builder 每個區塊留下（中位數）：" + "、".join(f"{n} {r['median']:.4f} ETH" for n, r in kb.iterrows()))

fig, axes = plt.subplots(1, 3, figsize=(18, 4.8))
c2 = tot.sort_values()
axes[0].barh([CAT_ZH[c] for c in c2.index], c2.values / tot.sum() * 100, color=[GREY if c == "other" else NAVY for c in c2.index])
for y, x in enumerate(c2.values / tot.sum() * 100):
    axes[0].text(x + 0.5, y, f"{x:.1f}%", va="center")
axes[0].set_xlabel("占 Builder 收入（%）"); axes[0].set_title("Builder 收入來自哪裡（一萬個區塊）")
axes[1].bar(g.index, g["分潤中位數"] * 100, color=[GREY, NAVY, NAVY, NAVY])
for x, (y, n) in enumerate(zip(g["分潤中位數"] * 100, g["區塊數"])):
    axes[1].text(x, y + 1, f"{y:.1f}%\n({n:.0f} 個)", ha="center")
axes[1].set_ylim(0, 100); axes[1].set_ylabel("Proposer 分潤中位數（%）"); axes[1].set_title("只看 Titan：MEV 為主的區塊 Proposer 分得多")
axes[1].tick_params(axis="x", labelsize=11)
x = np.arange(len(g)); w = 0.38
axes[2].bar(x - w / 2, g["區塊價值中位數"], w, color=GREEN, label="區塊價值")
axes[2].bar(x + w / 2, g["Builder留下中位數"], w, color=RED, label="Builder 留下")
axes[2].set_xticks(x); axes[2].set_xticklabels(g.index, fontsize=11)
axes[2].set_ylabel("ETH（中位數）"); axes[2].set_title("只看 Titan：餅變大很多，Builder 只多留一點"); axes[2].legend()
plt.tight_layout(); plt.show()
print("注意：MEV 為主的區塊只占 3.6%，Titan 的三明治、CEX-DEX 為主各只有幾十個；原子套利是例外，Builder 留下的是一般區塊的兩倍多。")'''))

# ---------------- K
C.append(md("""## K. 現場：把一個剛成交區塊的每筆交易分類

向以太坊節點抓區塊的全部交易、收據（事件紀錄）、內部呼叫，用和第四部分相同的規則分類。
如果先跑過 B 段，就分析 B 段那個區塊；否則抓最新一個區塊。
「哪些是公開合約（路由器、聚合器）」「哪些是 CEX-DEX 機器人」要靠很多區塊一起看，這裡借用一萬個區塊算好的清單。"""))
C.append(code(r'''_, public, keep = mev_blocks()
TRACE_RPC = "https://eth.drpc.org"   # trace_block（內部呼叫）只有 drpc 免費提供

def rpc_one(method, params):
    r = requests.post(TRACE_RPC, json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params}, timeout=60).json()
    if "result" not in r:
        raise RuntimeError(str(r.get("error"))[:200])
    return r["result"]

source = "現場抓取"
try:
    bn = block_no if isinstance(globals().get("block_no"), int) else int(
        requests.get("https://boost-relay.flashbots.net/relay/v1/data/bidtraces/proposer_payload_delivered",
                     params={"limit": 1}, timeout=15).json()[0]["block_number"])
    h = hex(bn)
    blk_k = MT.extract_block(rpc_one("eth_getBlockByNumber", [h, True]), rpc_one("eth_getBlockReceipts", [h]), rpc_one("trace_block", [h]))
    MC.classify_block(blk_k, public)
    for t in blk_k["txs"]:
        if t["cat"] == "nonatomic" and t["to"] not in keep:
            t["cat"] = "other"
except Exception as e:
    print("現場抓取失敗（", type(e).__name__, str(e)[:100], "），改用 11 月一個有三明治的區塊")
    source = "離線資料：11 月抓的"
    blk_k = next(b for b in mev_blocks()[0] if sum(t["cat"] == "sandwich" for t in b["txs"]) >= 2 and any(t["cat"] == "atomic_arb" for t in b["txs"]))
    bn = blk_k["block_number"]

rev = revenue_by_cat(blk_k)
cnt = collections.Counter(t["cat"] for t in blk_k["txs"])
cnt["other"] += blk_k["rest_n"]
tab = pd.DataFrame({"交易數": [cnt.get(c, 0) for c in CATS], "付給 Builder（ETH）": [rev[c] for c in CATS]},
                   index=[CAT_ZH[c] for c in CATS])
tab["占比"] = (tab["付給 Builder（ETH）"] / tab["付給 Builder（ETH）"].sum()).map("{:.1%}".format)
n_vic = sum(t["victim"] for t in blk_k["txs"])
print(f"資料來源：{source}；區塊 {bn}，Builder：{name(blk_k['miner'])}，共 {blk_k['n_tx']} 筆交易")
print(f"這個區塊屬於：{DOM_ZH[dominant(rev)]}；被三明治夾的使用者交易 {n_vic} 筆")
print("（付給 Builder = 優先費 + 直接轉給 Builder 的 ETH；Builder 自己發的付款交易不算）\n")
print(tab.to_string(formatters={"付給 Builder（ETH）": "{:.6f}".format}))

mev_tx = [t for t in blk_k["txs"] if t["cat"] in MEV]
if mev_tx:
    lst = pd.DataFrame([{"種類": CAT_ZH[t["cat"]], "第幾筆": t["i"], "發送者": t["from"][:10] + "…",
                         "付給 Builder（ETH）": (int(t["prio"]) + int(t["cb"])) / ETH,
                         "Etherscan": f"https://etherscan.io/tx/{t['h']}"} for t in mev_tx])
    print("\n每一筆 MEV 交易（可以點 Etherscan 連結給大家看）：")
    display(lst.sort_values("第幾筆").style.hide(axis="index").format(
        {"付給 Builder（ETH）": "{:.6f}", "Etherscan": lambda u: f'<a href="{u}" target="_blank">打開</a>'}))

fig, ax = plt.subplots(figsize=(10, 4))
r2 = pd.Series(rev).reindex(CATS)
ax.barh([CAT_ZH[c] for c in CATS][::-1], r2.values[::-1], color=[GREY if c == "other" else NAVY for c in CATS][::-1])
for y, (c, x) in enumerate(zip(CATS[::-1], r2.values[::-1])):
    ax.text(x, y, f" {x:.5f} ETH（{cnt.get(c, 0)} 筆）", va="center")
ax.set_xlim(0, r2.max() * 1.45)
ax.set_xlabel("付給 Builder 的錢（ETH）"); ax.set_title(f"區塊 {bn} 的 Builder 收入來源（{source}）")
plt.tight_layout(); plt.show()'''))

nb["cells"] = C
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3.12", "language": "python"}
nb.metadata["language_info"] = {"name": "python", "version": sys.version.split()[0]}
import hashlib
nb.metadata["vscode"] = {"interpreter": {"hash": hashlib.sha256(sys.executable.encode()).hexdigest()}}
NotebookClient(nb, timeout=300, kernel_name="python3", resources={"metadata": {"path": os.path.dirname(out)}}).execute()
nbf.write(nb, out)
import tempfile
figdir = os.path.join(tempfile.gettempdir(), "demo_nb_figs")
os.makedirs(figdir, exist_ok=True)
k = 0
for i, c in enumerate(nb.cells):
    if c.cell_type != "code":
        continue
    print(f"===== 第 {i} 格")
    for o in c.outputs:
        if o.output_type == "stream":
            print(o.text.strip())
        elif o.output_type == "error":
            print("ERROR", o.ename, o.evalue)
        elif "image/png" in o.get("data", {}):
            k += 1
            open(os.path.join(figdir, f"fig{k}.png"), "wb").write(base64.b64decode(o.data["image/png"]))
            print("[圖]", k)
        elif "text/plain" in o.get("data", {}):
            print(o.data["text/plain"][:800])
