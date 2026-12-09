"""公平偏好那幾張投影片用的三張圖（給第二部分換圖用）。

用法：python slides/make_fairness_figs.py
輸出到 report/figures/：
  fair_binds_by_n.png      公平門檻有作用的機率（橫軸是 Builder 家數 1、2、3、5、10）
  fair_alpha_upper_table.png  分潤低於 50% 的區塊：各分潤區間隱含的 alpha 上限
  fair_alpha_upper_hist.png   同上，alpha 上限的分布
樣本與 analysis/04_analyze.py 第 5 節相同：排除找不到付款交易的區塊。
"""
import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIG = os.path.join(ROOT, "report", "figures")
plt.rcParams["font.family"] = "Microsoft JhengHei"
plt.rcParams["axes.unicode_minus"] = False
PURPLE, GREY, INK = "#5B3FA6", "#8A8A99", "#22223B"

# ---------- 1. 公平門檻有作用的機率 ----------
mc = json.load(open(os.path.join(ROOT, "results", "model_check.json"), encoding="utf-8"))
tab = mc["prob_fairness_threshold_binds_uniform"]
ns = ["1", "2", "3", "5", "10"]
vals = [100 * tab[n]["1"] for n in ns]
fig, ax = plt.subplots(figsize=(7, 4.6))
bars = ax.bar([n + " 家" for n in ns], vals, color=PURPLE, width=0.6)
for b, v in zip(bars, vals):
    ax.text(b.get_x() + b.get_width() / 2, v + 2, f"{v:.1f}%" if v >= 0.05 else "接近 0", ha="center", fontsize=13, color=INK)
ax.set_ylim(0, 115)
ax.set_yticks([])
for s in ["top", "right", "left"]:
    ax.spines[s].set_visible(False)
ax.tick_params(axis="x", labelsize=13, length=0)
ax.set_xlabel("出價的 Builder 家數（包含得標的那一家）", fontsize=12, color=INK)
ax.set_title("公平門檻真的有作用的機率（α = 1）", fontsize=15, color=INK, pad=12)
fig.text(0.5, 0.01, "假設各家 Builder 的區塊價值獨立、均勻分布；模擬結果", ha="center", fontsize=10, color=GREY)
fig.tight_layout(rect=(0, 0.04, 1, 1))
fig.savefig(os.path.join(FIG, "fair_binds_by_n.png"), dpi=200)
plt.close(fig)
print("binds", dict(zip(ns, [round(v, 3) for v in vals])))

# ---------- 2. alpha 上限 ----------
df = pd.read_csv(os.path.join(ROOT, "data", "processed", "slots.csv"))
c = df[df["chain_ok"] & ~df["miner_is_proposer"].fillna(False).astype(bool)]
valid = c[(c["block_value_eth"] > 0) & c["payment_tx_from_miner"]].copy()
valid["share"] = valid["winning_bid_eth"] / valid["block_value_eth"]
lo = valid[valid["share"] < 0.5].copy()
lo["alpha_max"] = lo["share"] / (1 - 2 * lo["share"])
n_all, n_lo = len(valid), len(lo)
q25, q50, q75 = lo["alpha_max"].quantile([0.25, 0.5, 0.75])
print("n", n_all, n_lo, "share median", round(lo["share"].median(), 4), "alpha q", round(q25, 2), round(q50, 2), round(q75, 2))

rows = []
for a, b in [(0.4, 0.5), (0.3, 0.4), (0.2, 0.3), (0.1, 0.2), (0.0, 0.1)]:
    g = lo[(lo["share"] >= a) & (lo["share"] < b)]
    rows.append([f"{int(a * 100)}%–{int(b * 100)}%", str(len(g)), f"{100 * len(g) / n_lo:.1f}%", f"{g['alpha_max'].median():.2f}"])
    print(rows[-1])
assert sum(int(r[1]) for r in rows) == n_lo, "有分潤為負的區塊沒被分到"

fig, ax = plt.subplots(figsize=(9, 3.9))
ax.axis("off")
t = ax.table(cellText=rows, colLabels=["Proposer 分潤比例", "區塊數", "占這些區塊的比例", "α 上限（中位數）"],
             cellLoc="center", loc="center", bbox=[0, 0.08, 1, 0.74])
t.auto_set_font_size(False)
t.set_fontsize(13)
for (r, col), cell in t.get_celld().items():
    cell.set_edgecolor("#D9D4EA")
    if r == 0:
        cell.set_facecolor(PURPLE)
        cell.set_text_props(color="white", weight="bold")
    elif r % 2 == 0:
        cell.set_facecolor("#F4F2FA")
ax.set_title(f"被採用的低分潤區塊：如果 Proposer 有公平偏好，α 最多是多少", fontsize=15, color=INK, loc="left", pad=4)
ax.text(0, 0.86, f"可計算分潤的 {n_all} 個區塊中，分潤比例低於 50% 的 {n_lo} 個", fontsize=11.5, color=GREY, transform=ax.transAxes)
ax.text(0, 0.0, "α 上限 = 分潤 ÷ (1 - 2 × 分潤)。Proposer 接受了這個分潤，只能說明他的 α 不高於這個數；實際的 α 可能是 0。",
        fontsize=10.5, color=GREY, transform=ax.transAxes)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "fair_alpha_upper_table.png"), dpi=200)
plt.close(fig)

CAP = 12
x = lo["alpha_max"].clip(upper=CAP)
fig, ax = plt.subplots(figsize=(9, 4.6))
ax.hist(x, bins=np.arange(0, CAP + 0.5, 0.5), color=PURPLE, alpha=0.85, edgecolor="white")
ymax = ax.get_ylim()[1]
for v, lab, col, h in [(q25, "第 25 百分位", GREY, 0.95), (q50, "中位數", "#0A8F6B", 0.84), (q75, "第 75 百分位", "#C85A00", 0.95)]:
    ax.axvline(v, color=col, ls="--", lw=1.8, label=f"{lab} {v:.2f}")
ax.legend(loc="upper center", bbox_to_anchor=(0.62, 1.0), frameon=False, fontsize=12)
for s in ["top", "right"]:
    ax.spines[s].set_visible(False)
ax.set_xlabel(f"隱含的 α 上限（{CAP} 以上併入最右邊一格）", fontsize=12, color=INK)
ax.set_ylabel("區塊數", fontsize=12, color=INK)
ax.set_title(f"α 上限的分布：分潤低於 50% 的 {n_lo} 個區塊", fontsize=15, color=INK, loc="left", pad=10)
fig.text(0.01, 0.01, "這是上限，不是估計值：這些區塊全部被 Proposer 採用，沒有任何一個被拒絕。分潤越接近 50%，算出來的上限越大。",
         fontsize=10.5, color=GREY)
fig.tight_layout(rect=(0, 0.04, 1, 1))
fig.savefig(os.path.join(FIG, "fair_alpha_upper_hist.png"), dpi=200)
plt.close(fig)
print("over cap", int((lo["alpha_max"] > CAP).sum()))
