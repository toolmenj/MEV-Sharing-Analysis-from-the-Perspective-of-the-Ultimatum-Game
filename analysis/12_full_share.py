"""擴展分析 方向 1：14 天內全部區塊的 Proposer 分潤比例，以及它和 Builder 集中度的關係。

區塊價值的算法與 04_analyze.py 第 3、5 節相同：
  區塊價值 V = Builder 收款位址在該區塊前後的餘額變化（另一個位址付款時也加上該位址的變化）＋ 得標價
  排除：區塊雜湊對不上、找不到付款交易、Builder 位址就是 Proposer 收款位址、V ≤ 0
輸入：data/raw/delivered_*.jsonl、builder_pubkeys.jsonl、chain_all.jsonl（10_fetch_chain_all.py）
輸出：results/ext_full_share.json、report/figures/ext_full_hourly.png
用法：python analysis/12_full_share.py
"""
import json
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
RAW, RES, FIG = ROOT / "data" / "raw", ROOT / "results", ROOT / "report" / "figures"
ETH, GENESIS = 1e18, 1606824023
plt.rcParams["font.family"] = "Microsoft JhengHei"
plt.rcParams["axes.unicode_minus"] = False
PURPLE, GREY, INK, GREEN = "#5B3FA6", "#8A8A99", "#22223B", "#0A8F6B"


def jl(p):
    out = []
    with open(p, encoding="utf-8") as f:
        for x in f:
            try:
                out.append(json.loads(x))
            except json.JSONDecodeError:  # 抓資料還在跑時，最後一行可能只寫了一半
                pass
    return out


def q(s, ps=(0.05, 0.25, 0.5, 0.75, 0.95)):
    s = pd.Series(s).dropna()
    return {"n": int(len(s)), "mean": float(s.mean()), **{f"p{int(p * 100)}": float(s.quantile(p)) for p in ps}}


def hhi(s):
    p = s.value_counts(normalize=True)
    return float((p ** 2).sum())


def decode(h):
    try:
        t = bytes.fromhex(h[2:]).decode("utf-8", "ignore")
    except Exception:
        return ""
    return "".join(ch for ch in t if ch.isprintable()).strip()


def main():
    meta = json.loads((RAW / "delivered_meta.json").read_text(encoding="utf-8"))
    rows = []
    for p in sorted(RAW.glob("delivered_*.jsonl")):
        relay = p.stem.replace("delivered_", "")
        for x in jl(p):
            rows.append((int(x["slot"]), relay, x["block_hash"].lower(), x["builder_pubkey"].lower(),
                         int(x["value"]), x["proposer_fee_recipient"].lower()))
    dl = pd.DataFrame(rows, columns=["slot", "relay", "block_hash", "builder_pubkey", "value_wei", "fee_recipient"])
    win = dl.sort_values(["slot", "relay"]).drop_duplicates("slot").set_index("slot")
    pk = pd.DataFrame(jl(RAW / "builder_pubkeys.jsonl")).rename(columns={"_key": "builder_pubkey"})
    pk["builder_pubkey"] = pk["builder_pubkey"].str.lower()
    pk["extra"] = pk["extra_data"].map(decode)
    label = pk.groupby("miner")["extra"].agg(lambda s: Counter(s).most_common(1)[0][0]).to_dict()
    win["entity"] = win["builder_pubkey"].map(dict(zip(pk["builder_pubkey"], pk["miner"]))).fillna(win["builder_pubkey"])
    win["hour_bin"] = (win.index.to_series() - meta["slot_lo"]) // 300
    win["day"] = pd.to_datetime(GENESIS + win.index.to_series() * 12, unit="s").dt.strftime("%Y-%m-%d")
    share_mkt = win["entity"].value_counts(normalize=True)
    top2 = set(share_mkt.index[:2])
    win["winner_is_top2"] = win["entity"].isin(top2)
    hour_hhi = win.groupby("hour_bin")["entity"].apply(hhi)

    ch = pd.DataFrame(jl(RAW / "chain_all.jsonl")).set_index("slot")
    d = win.join(ch, how="inner", rsuffix="_c")
    out = {"delivered_blocks": int(len(win)), "chain_fetched": int(len(d)),
           "hash_mismatch": int((~d["hash_matches_relay"]).sum()),
           "payment_kind_counts": d["kind"].value_counts().to_dict()}
    d = d[d["hash_matches_relay"]].copy()
    delta = (d["miner_balance_after"].astype(float) - d["miner_balance_before"].astype(float)) / ETH
    oth = d["kind"] == "other"
    delta[oth] += (d.loc[oth, "payer_balance_after"].astype(float) - d.loc[oth, "payer_balance_before"].astype(float)) / ETH
    d["bid_eth"] = d["value_wei"] / ETH
    d["V"] = (delta + d["bid_eth"]).astype(float)  # 餘額超過 int64 時 pandas 會存成 object → 轉成浮點數
    d["miner_is_proposer"] = d["miner"] == d["fee_recipient"]
    ok = d[d["kind"].isin(["miner", "other"]) & ~d["miner_is_proposer"] & (d["V"] > 0)].copy()
    ok["share"] = ok["bid_eth"] / ok["V"]
    out.update({
        "excluded_no_payment_tx": int((d["kind"] == "none").sum()),
        "excluded_miner_is_proposer": int(d["miner_is_proposer"].sum()),
        "n": int(len(ok)),
        "share": q(ok["share"]),
        "aggregate_share": float(ok["bid_eth"].sum() / ok["V"].sum()),
        "share_above_100pct_builder_loss": float((ok["share"] > 1).mean()),
        "share_below_50pct": float((ok["share"] < 0.5).mean()),
        "block_value_eth": q(ok["V"]),
        "by_winner_top2": {str(k): {**q(v["share"]), "aggregate": float(v["bid_eth"].sum() / v["V"].sum())}
                           for k, v in ok.groupby("winner_is_top2")},
        "by_builder_top5": {label.get(e, e)[:40]: {"blocks": int(len(g)), "median_share": float(g["share"].median()),
                                                     "aggregate_share": float(g["bid_eth"].sum() / g["V"].sum())}
                            for e, g in ok.groupby("entity") if e in set(share_mkt.index[:5])},
    })
    # 每小時（300 個 slot）：集中度 vs 分潤比例
    h = ok.groupby("hour_bin").agg(blocks=("share", "size"), median_share=("share", "median"),
                                   agg_share=("bid_eth", "sum"), V=("V", "sum"))
    h["agg_share"] = h["agg_share"] / h["V"]
    h["hhi"] = hour_hhi.reindex(h.index).astype(float)
    h = h[h["blocks"] >= 100].astype(float)
    rho, p = stats.spearmanr(h["hhi"], h["median_share"])
    lr = stats.linregress(h["hhi"], h["median_share"])
    out["hourly"] = {"hours": int(len(h)), "spearman_hhi_vs_median_share": float(rho), "spearman_p": float(p),
                     "ols_slope": float(lr.slope), "ols_slope_se": float(lr.stderr), "ols_p": float(lr.pvalue),
                     "hhi": q(h["hhi"]), "median_share": q(h["median_share"])}
    # 區塊層級迴歸：分潤 ~ 前兩大得標 + 該小時集中度 + log 區塊價值（只留 0 ≤ 分潤 ≤ 1.5）
    r = ok[(ok["share"] >= 0) & (ok["share"] <= 1.5)].copy()
    r["hhi"] = r["hour_bin"].map(hour_hhi).astype(float)
    X = np.column_stack([np.ones(len(r)), r["winner_is_top2"].astype(float), r["hhi"], np.log(r["V"])]).astype(float)
    y = r["share"].values.astype(float)
    XtX = np.linalg.inv(X.T @ X)
    b = XtX @ X.T @ y
    e = y - X @ b
    V_ = XtX @ ((X * e[:, None]).T @ (X * e[:, None])) @ XtX * len(y) / (len(y) - X.shape[1])
    se = np.sqrt(np.diag(V_))
    pv = 2 * (1 - stats.t.cdf(np.abs(b / se), len(y) - X.shape[1]))
    out["regression_share"] = {"n": int(len(y)), "r2": float(1 - e @ e / ((y - y.mean()) @ (y - y.mean()))),
                               "coef": {nm: {"b": float(bb), "se": float(ss), "p": float(pp)}
                                        for nm, bb, ss, pp in zip(["const", "winner_is_top2", "hour_hhi", "log_block_value"], b, se, pv)}}
    (RES / "ext_full_share.json").write_text(json.dumps(out, ensure_ascii=False, indent=2, default=float),
                                             encoding="utf-8", newline="\n")
    print(json.dumps(out, ensure_ascii=False, indent=2, default=float))

    fig, ax = plt.subplots(figsize=(8, 4.8))
    ax.scatter(h["hhi"], 100 * h["median_share"], s=14, color=PURPLE, alpha=0.6)
    xs = np.linspace(h["hhi"].min(), h["hhi"].max(), 50)
    ax.plot(xs, 100 * (lr.intercept + lr.slope * xs), color=GREEN, lw=2, label=f"直線趨勢（斜率 {lr.slope:.2f}，{'p < 0.001' if lr.pvalue < 0.001 else f'p = {lr.pvalue:.3f}'}）")
    ax.legend(frameon=False, fontsize=11)
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    ax.set_xlabel("該小時的 Builder 集中度（HHI）", fontsize=12, color=INK)
    ax.set_ylabel("該小時 Proposer 分潤比例中位數（%）", fontsize=12, color=INK)
    ax.set_title(f"集中度高的時段，Proposer 分得比較少嗎（{len(h)} 個小時，{len(ok):,} 個區塊）",
                 fontsize=14, color=INK, loc="left", pad=10)
    fig.tight_layout()
    fig.savefig(FIG / "ext_full_hourly.png", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    main()
