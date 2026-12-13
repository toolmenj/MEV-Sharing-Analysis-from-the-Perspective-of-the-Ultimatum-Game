"""第四部分的穩健性檢查：MEV 為主的區塊分潤較高，是不是「誰得標」造成的？Builder 實際留下多少？

輸入：data/raw/block_txs_10k.jsonl、data/processed/slots_10k.csv（與 51_mev_types.py 相同，樣本條件也相同）
輸出：results/ext_mev_checks.json（只新增這個檔，不改其他結果）

檢查項目：
  A. 各組區塊由誰得標（三明治為主的區塊是否集中在倒貼的小 Builder）
  B. 拿掉 Builder+ 與 bobTheBuilder 後，各組的 Proposer 分潤
  C. 同一家 Builder 內，各組的 Proposer 分潤
  D. Builder 每個區塊留下的金額（區塊價值 − 得標價），依組別、依 Builder
  E. 「分潤」與「對手最高出價 ÷ 區塊價值」是不是幾乎同一個數字
  F. 一般手續費為主的區塊內，MEV 占比和分潤有沒有關係
  G. 迴歸加上 Builder 固定效果
用法：python analysis/52_part4_checks.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import mev_classify as C  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RAW, PROC, RES = ROOT / "data" / "raw", ROOT / "data" / "processed", ROOT / "results"
ETH = 1e18
CATS = ["sandwich", "nonatomic", "atomic_arb", "liquidation", "intent", "other"]
MEV = CATS[:-1]
SUBSIDY = r"Builder\+|bobTheBuilder"  # 分潤中位數接近或超過 100% 的兩家小 Builder


def med(g, col):
    s = g[col].dropna()
    return {"n": int(len(s)), "median": float(s.median()) if len(s) else None, "mean": float(s.mean()) if len(s) else None}


def ols(y, X, names):
    X = np.column_stack([np.ones(len(y))] + list(X))
    XtX_inv = np.linalg.inv(X.T @ X)
    beta = XtX_inv @ X.T @ y
    e = y - X @ beta
    n, k = X.shape
    meat = (X * e[:, None]).T @ (X * e[:, None])
    se = np.sqrt(np.diag(XtX_inv @ meat @ XtX_inv * n / (n - k)))
    return {"n": int(n), "coef": {nm: {"b": float(b), "se": float(s)} for nm, b, s in zip(["const"] + names, beta, se)}}


def main():
    blocks = []
    with (RAW / "block_txs_10k.jsonl").open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                blocks.append(json.loads(line))
    public = C.public_contracts(blocks)
    for b in blocks:
        C.classify_block(b, public)
    C.finalize_nonatomic(blocks)

    rows = []
    for b in blocks:
        r = {"slot": b["slot"]}
        for c in CATS:
            r[c] = 0.0
        r["other"] += int(b["rest_prio"]) / ETH
        for t in b["txs"]:
            r[t["cat"]] += (int(t["prio"]) + int(t["cb"])) / ETH
        rows.append(r)
    bd = pd.DataFrame(rows)
    bd["revenue"] = bd[CATS].sum(axis=1)
    bd["mev"] = bd[MEV].sum(axis=1)

    sl = pd.read_csv(PROC / "slots_10k.csv")
    m = bd.merge(sl, on="slot", how="left")
    # 樣本與 51_mev_types.py 的區塊層分析相同
    v = m[(m["chain_ok"] == True) & ~m["miner_is_proposer"].fillna(False).astype(bool)  # noqa: E712
          & (m["block_value_eth"] > 0) & (m["payment_tx_from_miner"] == True)].copy()  # noqa: E712
    v["share"] = v["winning_bid_eth"] / v["block_value_eth"]
    v["keep_eth"] = v["block_value_eth"] - v["winning_bid_eth"]
    v["rival_over_value"] = v["rival_best_before_eth"] / v["block_value_eth"]
    v["f_mev"] = (v["mev"] / v["revenue"].where(v["revenue"] > 0)).fillna(0)

    def dom(r):
        if r["mev"] <= 0 or r["revenue"] <= 0 or r["mev"] / r["revenue"] < 0.5:
            return "mostly_non_mev"
        return max(MEV, key=lambda c: r[c])
    v["dominant"] = v.apply(dom, axis=1)
    v["builder"] = v["winner_label"].str.replace(r"[^\x00-\x7F]", "", regex=True).str.strip()
    top = list(v["builder"].value_counts().head(8).index)
    v["builder_top"] = v["builder"].where(v["builder"].isin(top), "others")

    out = {"n_blocks": int(len(v)),
           "n_mev_dominant": int((v["dominant"] != "mostly_non_mev").sum()),
           "share_mev_dominant": float((v["dominant"] != "mostly_non_mev").mean())}

    # A. 各組區塊由誰得標
    ct = pd.crosstab(v["dominant"], v["builder_top"], normalize="index")
    out["winner_mix_by_dominant"] = {d: {b: float(x) for b, x in r.items()} for d, r in ct.iterrows()}
    sub = v["builder"].str.contains(SUBSIDY, regex=True)
    out["subsidy_builders_share_of_blocks_by_dominant"] = {d: float(g.mean()) for d, g in sub.groupby(v["dominant"])}

    # B. 拿掉兩家倒貼的小 Builder
    out["share_by_dominant_all"] = {d: med(g, "share") for d, g in v.groupby("dominant")}
    out["share_by_dominant_excl_subsidy_builders"] = {d: med(g, "share") for d, g in v[~sub].groupby("dominant")}

    # C. 同一家 Builder 內
    out["share_by_builder"] = {b: med(g, "share") for b, g in v.groupby("builder_top")}
    out["share_by_builder_and_dominant"] = {
        b: {d: med(gg, "share") for d, gg in g.groupby("dominant")} for b, g in v[v["builder"].isin(top)].groupby("builder")}

    # D. Builder 留下的金額
    out["block_value_eth_by_dominant"] = {d: med(g, "block_value_eth") for d, g in v.groupby("dominant")}
    out["keep_eth_by_dominant"] = {d: med(g, "keep_eth") for d, g in v.groupby("dominant")}
    out["keep_eth_by_builder"] = {b: med(g, "keep_eth") for b, g in v.groupby("builder_top")}
    # 同樣要排除「誰得標」的影響：拿掉兩家倒貼的小 Builder、以及同一家 Builder 內
    out["keep_eth_by_dominant_excl_subsidy_builders"] = {d: med(g, "keep_eth") for d, g in v[~sub].groupby("dominant")}
    out["block_value_eth_by_dominant_excl_subsidy_builders"] = {d: med(g, "block_value_eth") for d, g in v[~sub].groupby("dominant")}
    out["keep_eth_by_builder_and_dominant"] = {
        b: {d: med(gg, "keep_eth") for d, gg in g.groupby("dominant")} for b, g in v[v["builder"].isin(top)].groupby("builder")}
    out["block_value_eth_by_builder_and_dominant"] = {
        b: {d: med(gg, "block_value_eth") for d, gg in g.groupby("dominant")} for b, g in v[v["builder"].isin(top)].groupby("builder")}
    out["agg_share_by_dominant"] = {d: float(g["winning_bid_eth"].sum() / g["block_value_eth"].sum())
                                    for d, g in v.groupby("dominant")}

    # E. 分潤 與 對手最高出價 ÷ 區塊價值
    r = v[v["rival_over_value"].notna() & v["share"].between(0, 1.5)]
    diff = (r["share"] - r["rival_over_value"]).abs()
    out["share_vs_rival_over_value"] = {
        "n": int(len(r)), "spearman": float(r["share"].corr(r["rival_over_value"], method="spearman")),
        "within_0.02": float((diff < 0.02).mean()), "within_0.05": float((diff < 0.05).mean()),
        "note": "得標價約等於對手最高出價，所以兩者幾乎是同一個數字；拿其中一個解釋另一個不是獨立的證據"}

    # F. 一般手續費為主的區塊內，依 MEV 占比分五等分
    nm = v[v["dominant"] == "mostly_non_mev"].copy()
    nm["q"] = pd.qcut(nm["f_mev"], 5, labels=False, duplicates="drop")
    out["non_mev_blocks_share_by_mev_fraction_quintile"] = [
        {"quintile": int(k) + 1, "f_mev_max": float(g["f_mev"].max()), **med(g, "share")} for k, g in nm.groupby("q")]

    # G. 迴歸：分潤對各類 MEV 占比，加 Builder 固定效果（不放對手出價，見 E）
    rb = v[v["share"].between(0, 1.5) & (v["revenue"] > 0)].copy()
    fs = []
    for c in MEV:
        rb[f"f_{c}"] = rb[c] / rb["revenue"]
        fs.append(f"f_{c}")
    base = [rb[f].values for f in fs] + [np.log(rb["block_value_eth"].values)]
    d = pd.get_dummies(rb["builder_top"], drop_first=True).astype(float)
    r0 = ols(rb["share"].values, base, fs + ["log_block_value"])
    r1 = ols(rb["share"].values, base + [d[c].values for c in d.columns], fs + ["log_block_value"] + list(d.columns))
    keep = fs + ["log_block_value"]
    out["regression_share_on_mev_mix"] = {"n": r0["n"], "coef": {k: r0["coef"][k] for k in keep}}
    out["regression_share_on_mev_mix_builder_fe"] = {"n": r1["n"], "coef": {k: r1["coef"][k] for k in keep}}

    with (RES / "ext_mev_checks.json").open("w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print("已輸出", RES / "ext_mev_checks.json")


if __name__ == "__main__":
    main()
