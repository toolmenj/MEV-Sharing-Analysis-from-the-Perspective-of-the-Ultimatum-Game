"""第四部分 4.4 節的圖：只看 Titan 得標的區塊，依「區塊價值主要來自哪一類」分組。

輸入：data/raw/block_txs_10k.jsonl、data/processed/slots_10k.csv（樣本條件與 52_part4_checks.py 相同）
輸出：report/figures/ext_mev_titan_by_type.png（只新增這張圖，不改任何結果檔）
左：Proposer 分潤的分布（箱形圖）；右：區塊價值與 Builder 留下金額的中位數。
用法：python analysis/53_part4_titan_fig.py
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import mev_classify as C  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RAW, PROC, FIG = ROOT / "data" / "raw", ROOT / "data" / "processed", ROOT / "report" / "figures"
ETH = 1e18
CATS = ["sandwich", "nonatomic", "atomic_arb", "liquidation", "intent", "other"]
MEV = CATS[:-1]
ORDER = [("mostly_non_mev", "mostly fees"), ("atomic_arb", "atomic arb"),
         ("sandwich", "sandwich"), ("nonatomic", "CEX-DEX (susp.)")]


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
        r = {"slot": b["slot"], **{c: 0.0 for c in CATS}}
        r["other"] += int(b["rest_prio"]) / ETH
        for t in b["txs"]:
            r[t["cat"]] += (int(t["prio"]) + int(t["cb"])) / ETH
        rows.append(r)
    bd = pd.DataFrame(rows)
    bd["revenue"] = bd[CATS].sum(axis=1)
    bd["mev"] = bd[MEV].sum(axis=1)

    m = bd.merge(pd.read_csv(PROC / "slots_10k.csv"), on="slot", how="left")
    v = m[(m["chain_ok"] == True) & ~m["miner_is_proposer"].fillna(False).astype(bool)  # noqa: E712
          & (m["block_value_eth"] > 0) & (m["payment_tx_from_miner"] == True)].copy()  # noqa: E712
    v["share"] = v["winning_bid_eth"] / v["block_value_eth"]
    v["keep_eth"] = v["block_value_eth"] - v["winning_bid_eth"]
    v["dominant"] = v.apply(lambda r: "mostly_non_mev" if r["mev"] <= 0 or r["revenue"] <= 0
                            or r["mev"] / r["revenue"] < 0.5 else max(MEV, key=lambda c: r[c]), axis=1)
    t = v[v["winner_label"].str.contains("Titan", na=False)]

    groups = [(k, lab, t[t["dominant"] == k]) for k, lab in ORDER]
    for k, lab, g in groups:
        print(f"{k:15s} n={len(g):5d} share={g['share'].median():.3f} "
              f"value={g['block_value_eth'].median():.4f} keep={g['keep_eth'].median():.4f}")

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9.6, 3.6))
    a1.boxplot([g["share"].clip(0, 1.3) for _, _, g in groups], showfliers=False)
    for i, (_, _, g) in enumerate(groups, 1):
        med = g["share"].median()
        a1.text(i + 0.28, med, f"{med:.0%}", va="center", fontsize=8)
    a1.set_xticks(range(1, len(groups) + 1), [f"{lab}\n(n={len(g):,})" for _, lab, g in groups], fontsize=8)
    a1.set_ylabel("proposer share")
    a1.set_title("Titan-won blocks: proposer share", fontsize=9)

    x = range(len(groups))
    val = [g["block_value_eth"].median() for _, _, g in groups]
    keep = [g["keep_eth"].median() for _, _, g in groups]
    a2.bar([i - 0.2 for i in x], val, 0.4, label="block value", color="#9db4d0")
    a2.bar([i + 0.2 for i in x], keep, 0.4, label="kept by builder", color="#d08c60")
    for i in x:
        a2.text(i - 0.2, val[i], f"{val[i]:.4f}", ha="center", va="bottom", fontsize=7)
        a2.text(i + 0.2, keep[i], f"{keep[i]:.4f}", ha="center", va="bottom", fontsize=7)
    a2.set_xticks(list(x), [lab for _, lab, _ in groups], fontsize=8)
    a2.set_ylabel("ETH per block (median)")
    a2.set_title("Titan-won blocks: block value vs. amount kept", fontsize=9)
    a2.legend(fontsize=8)

    fig.tight_layout()
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / "ext_mev_titan_by_type.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
