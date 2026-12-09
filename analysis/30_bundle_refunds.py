"""擴展分析 方向 3：Searcher → Builder 這一層，Builder 把 Searcher 付的錢退回幾成。

來源：Flashbots 公開 S3 的 gasfee_refund_bundles.csv（Flashbots 自家 Builder 的 gas 費退款，
約 2024 年 7–10 月，132,200 個 bundle）。欄位：
  total_value_eth        bundle 付給 Builder 的錢（優先費＋直接轉帳；依 BuilderNet API 文件推測）
  block_contribution_eth bundle 對區塊價值的邊際貢獻（有它和沒它的區塊價值差；推測）
  refund_eth             退回給 bundle 送出者的錢
注意：同一區塊內「退款 ÷ 貢獻」大多不是常數，所以不套 BuilderNet 文件上的公式，只做描述統計。
輸出：data/raw/flashbots/gasfee_refund_bundles.csv、results/ext_bundle_refunds.json、report/figures/ext_bundle_refund_hist.png
用法：python analysis/30_bundle_refunds.py
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "flashbots"
RAW.mkdir(parents=True, exist_ok=True)
RES, FIG = ROOT / "results", ROOT / "report" / "figures"
URL = "https://flashbots-data.s3.us-east-2.amazonaws.com/gasfee_refund_bundles.csv"
plt.rcParams["font.family"] = "Microsoft JhengHei"
plt.rcParams["axes.unicode_minus"] = False
PURPLE, GREY, INK = "#5B3FA6", "#8A8A99", "#22223B"


def q(s, ps=(0.05, 0.25, 0.5, 0.75, 0.95)):
    s = pd.Series(s).dropna()
    return {"n": int(len(s)), "mean": float(s.mean()), **{f"p{int(p * 100)}": float(s.quantile(p)) for p in ps}}


def main():
    path = RAW / "gasfee_refund_bundles.csv"
    if not path.exists():
        r = requests.get(URL, timeout=300)
        r.raise_for_status()
        path.write_bytes(r.content)
    d = pd.read_csv(path)
    out = {"source": URL, "rows": int(len(d)),
           "block_lo": int(d.block_number.min()), "block_hi": int(d.block_number.max()),
           "blocks": int(d.block_number.nunique())}
    v = d[d.total_value_eth > 0].copy()
    v["refund_share"] = v.refund_eth / v.total_value_eth
    out["refund_share_of_payment"] = q(v.refund_share)
    out["aggregate_refund_over_payment"] = float(v.refund_eth.sum() / v.total_value_eth.sum())
    out["total_payment_eth"] = float(v.total_value_eth.sum())
    out["total_refund_eth"] = float(v.refund_eth.sum())
    out["share_refund_above_50pct"] = float((v.refund_share > 0.5).mean())
    out["share_refund_below_10pct"] = float((v.refund_share < 0.1).mean())
    # 依 bundle 大小分組：大 bundle 退得比較多還是比較少
    v["size_bin"] = pd.qcut(v.total_value_eth, 4, labels=["最小 25%", "第 2 個 25%", "第 3 個 25%", "最大 25%"])
    out["refund_share_median_by_payment_quartile"] = v.groupby("size_bin", observed=True)["refund_share"].median().to_dict()
    # 公式檢查：同一區塊內 退款÷貢獻 是否相同（BuilderNet 文件公式的預測）
    c = d[d.block_contribution_eth > 0].copy()
    c["rc"] = c.refund_eth / c.block_contribution_eth
    g = c.groupby("block_number")["rc"].agg(["min", "max", "size"])
    g = g[g["size"] > 1]
    out["formula_check_blocks_with_constant_ratio"] = float(((g["max"] / g["min"]) < 1.01).mean())
    out["nonpositive_contribution_rows"] = int((d.block_contribution_eth <= 0).sum())
    out["bundles_per_block"] = q(d.groupby("block_number").size())
    (RES / "ext_bundle_refunds.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    print(json.dumps(out, ensure_ascii=False, indent=2))

    fig, ax = plt.subplots(figsize=(9, 4.6))
    ax.hist(100 * v.refund_share, bins=np.arange(0, 101, 2.5), color=PURPLE, alpha=0.85, edgecolor="white")
    med = 100 * v.refund_share.median()
    ax.axvline(med, color="#0A8F6B", ls="--", lw=1.8, label=f"中位數 {med:.1f}%")
    ax.legend(frameon=False, fontsize=12)
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    ax.set_xlabel("退回比例：退款 ÷ bundle 付給 Builder 的錢（%）", fontsize=12, color=INK)
    ax.set_ylabel("bundle 數", fontsize=12, color=INK)
    ax.set_title(f"Builder 把 Searcher 付的錢退回幾成（{len(v):,} 個 bundle）", fontsize=15, color=INK, loc="left", pad=10)
    fig.text(0.01, 0.01, "資料：Flashbots 公開的 gas 費退款紀錄，約 2024 年 7–10 月。只涵蓋 Flashbots 自家 Builder。",
             fontsize=10.5, color=GREY)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(FIG / "ext_bundle_refund_hist.png", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    main()
