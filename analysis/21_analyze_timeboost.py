"""擴展分析 方向 4：Arbitrum Timeboost 快速通道拍賣，檢驗「得標價 = 第二名」與競爭人數的關係。

規則（Arbitrum 文件與 arXiv 2511.18328，本專案未自行驗證）：每輪 60 秒，密封出價、第二價格；
有底價；只有一人出價時付底價；兩人以上時最高者得標、付第二高價。
第二價格拍賣下照實出價是最佳策略，所以把出價當作競標者心中的價值（假設）。
底價：資料裡沒有，用「當天最低的有效出價」當代理（推測；出價低於底價不會通過驗證）。
價格是依規則算的，沒有和鏈上 AuctionResolved 事件對照。
輸入：data/raw/timeboost/bids.csv（20_fetch_timeboost.py 產生）
輸出：results/ext_timeboost.json、report/figures/ext_timeboost_*.png
用法：python analysis/21_analyze_timeboost.py
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "timeboost"
RES, FIG = ROOT / "results", ROOT / "report" / "figures"
ETH = 1e18
plt.rcParams["font.family"] = "Microsoft JhengHei"
plt.rcParams["axes.unicode_minus"] = False
PURPLE, GREY, INK, GREEN = "#5B3FA6", "#8A8A99", "#22223B", "#0A8F6B"


def q(s, ps=(0.05, 0.25, 0.5, 0.75, 0.95)):
    s = pd.Series(s).dropna()
    return {"n": int(len(s)), "mean": float(s.mean()), **{f"p{int(p * 100)}": float(s.quantile(p)) for p in ps}}


def main():
    b = pd.read_csv(RAW / "bids.csv", dtype={"Amount": str})
    b["day"] = pd.to_datetime(b["file"].str.slice(0, 10), format="%Y_%m_%d").dt.strftime("%Y-%m-%d")
    b["amt"] = b["Amount"].astype(float) / ETH
    b["bidder"] = b["ExpressLaneController"].str.lower()
    out = {"bids_rows": int(len(b)), "day_lo": b.day.min(), "day_hi": b.day.max()}
    # 同一輪同一個競標者可能出價多次 → 取最高的那次
    b = b.groupby(["Round", "bidder"], as_index=False).agg(amt=("amt", "max"), day=("day", "first"))
    reserve = b.groupby("day")["amt"].min()
    out["reserve_proxy_eth_by_day"] = q(reserve)
    rows = []
    for rnd, g in b.groupby("Round"):
        a = np.sort(g.amt.values)[::-1]
        day = g.day.iloc[0]
        r = reserve[day]
        n = len(a)
        price = max(a[1], r) if n >= 2 else r
        rows.append((rnd, day, n, a[0], a[1] if n >= 2 else np.nan, r, price,
                     g.bidder.values[np.argmax(g.amt.values)]))
    R = pd.DataFrame(rows, columns=["round", "day", "n", "top", "second", "reserve", "price", "winner"])
    R["month"] = R.day.str.slice(0, 7)
    R["price_over_top"] = R.price / R.top
    rmin, rmax = int(R["round"].min()), int(R["round"].max())
    out.update({
        "rounds_with_bids": int(len(R)), "round_lo": rmin, "round_hi": rmax,
        "rounds_in_range": rmax - rmin + 1,
        "share_rounds_without_any_bid": float(1 - len(R) / (rmax - rmin + 1)),
        "bidders_per_round": R.n.value_counts().sort_index().to_dict(),
        "share_rounds_single_bidder": float((R.n == 1).mean()),
        "distinct_bidders": int(b.bidder.nunique()),
        "total_revenue_eth_by_rule": float(R.price.sum()),
        "price_over_top_all": q(R.price_over_top),
    })
    two = R[R.n >= 2]
    out["second_over_top_when_2plus"] = q(two.second / two.top)
    by_n = {}
    for n, g in two.groupby(two.n.clip(upper=5)):
        by_n[f"{n}{'+' if n == 5 else ''}"] = {"rounds": int(len(g)),
                                              "median_second_over_top": float((g.second / g.top).median()),
                                              "mean_second_over_top": float((g.second / g.top).mean()),
                                              "uniform_prediction_(n-1)/n": (n - 1) / n if n < 5 else None}
    out["second_over_top_by_n"] = by_n
    # 2026-03 起型態明顯改變（比值從約 0.65 掉到約 0.2，一家競標者贏下多數輪次）→ 分兩期
    CUT = "2026-03"
    two = two.assign(period=np.where(two.day.str.slice(0, 7) < CUT, "early", "late"))
    R["period"] = np.where(R.month < CUT, "early", "late")
    b["rank"] = b.groupby("Round")["amt"].rank(ascending=False, method="first")
    third = R[["round", "top", "period"]].merge(
        b[b["rank"] == 3][["Round", "amt"]].rename(columns={"Round": "round", "amt": "third"}), on="round")
    third["ratio3"] = third.third / third.top
    per = {}
    for pname, gp in two.groupby("period"):
        rr = R[R.period == pname]
        wv = rr.winner.value_counts(normalize=True)
        per[pname] = {
            "months": f"{rr.month.min()} ~ {rr.month.max()}", "rounds": int(len(rr)),
            "share_single_bidder": float((rr.n == 1).mean()), "mean_bidders": float(rr.n.mean()),
            "winner_top1_share": float(wv.iloc[0]), "winner_hhi": float((wv ** 2).sum()),
            "price_over_top_median": float(rr.price_over_top.median()),
            "price_over_top_aggregate": float(rr.price.sum() / rr.top.sum()),
            "share_rounds_second_over_top_0.199_to_0.201": float(((gp.second / gp.top > 0.199) & (gp.second / gp.top < 0.201)).mean()),
            # 3 人以上的輪次：第三名 ÷ 第一名（看多出來的人是不是小額出價）
            "third_over_top_median_when_3plus": float(third[third.period == pname].ratio3.median()),
            "third_at_reserve_share_when_3plus": float((third[third.period == pname].third <= 0.00101).mean()),
            "second_over_top_by_n": {f"{n}{'+' if n == 5 else ''}": {"rounds": int(len(g)),
                                                                   "median": float((g.second / g.top).median())}
                                     for n, g in gp.groupby(gp.n.clip(upper=5))},
        }
    out["by_period"] = per
    win = R.winner.value_counts(normalize=True)
    out["winner_top1_share"], out["winner_top2_share"] = float(win.iloc[0]), float(win.iloc[:2].sum())
    out["winner_hhi"] = float((win ** 2).sum())
    m = R.groupby("month").agg(rounds=("round", "size"), single=("n", lambda s: float((s == 1).mean())),
                               mean_n=("n", "mean"), median_price_over_top=("price_over_top", "median"),
                               winner_hhi=("winner", lambda s: float((s.value_counts(normalize=True) ** 2).sum())),
                               revenue_eth=("price", "sum")).reset_index()
    out["monthly"] = m.to_dict("records")
    (RES / "ext_timeboost.json").write_text(json.dumps(out, ensure_ascii=False, indent=2, default=float),
                                            encoding="utf-8", newline="\n")
    print(json.dumps({k: v for k, v in out.items() if k != "monthly"}, ensure_ascii=False, indent=2, default=float))

    # 圖 1：每輪競標人數
    vc = R.n.clip(upper=5).value_counts().sort_index()
    fig, ax = plt.subplots(figsize=(7.5, 4.4))
    labels = [f"{k} 人" if k < 5 else "5 人以上" for k in vc.index]
    bars = ax.bar(labels, 100 * vc.values / vc.sum(), color=PURPLE, width=0.6)
    for bb, v in zip(bars, 100 * vc.values / vc.sum()):
        ax.text(bb.get_x() + bb.get_width() / 2, v + 1, f"{v:.1f}%", ha="center", fontsize=12, color=INK)
    ax.set_yticks([])
    for s in ["top", "right", "left"]:
        ax.spines[s].set_visible(False)
    ax.set_title(f"Timeboost：每輪有幾個人出價（{len(R):,} 輪）", fontsize=15, color=INK, loc="left", pad=10)
    fig.text(0.01, 0.01, f"另有 {100 * out['share_rounds_without_any_bid']:.1f}% 的輪次沒有任何人出價。資料：Arbitrum Timeboost 公開出價檔，{out['day_lo']} 至 {out['day_hi']}。",
             fontsize=9.5, color=GREY)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(FIG / "ext_timeboost_bidders.png", dpi=200)
    plt.close(fig)

    # 圖 2：第二名 ÷ 第一名，依人數，分兩期
    ks = ["2", "3", "4", "5+"]
    fig, ax = plt.subplots(figsize=(8, 4.6))
    x = np.arange(len(ks))
    wdt = 0.27
    for i, (pname, lab, col) in enumerate([("early", f"前期 {per['early']['months']}", PURPLE),
                                           ("late", f"後期 {per['late']['months']}", "#C85A00")]):
        ax.bar(x + (i - 1) * wdt, [per[pname]["second_over_top_by_n"][k]["median"] for k in ks], wdt, color=col, label=lab)
    ax.bar(x + wdt, [1 / 2, 2 / 3, 3 / 4, 4 / 5], wdt, color=GREY, label="均勻分布假設的預測 (n-1)/n（5+ 以 5 人算）")
    ax.set_xticks(x)
    ax.set_xticklabels([f"{k} 人" for k in ks])
    ax.set_ylim(0, 1.0)
    ax.legend(frameon=False, fontsize=10.5, loc="upper left", ncol=1)
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    ax.set_ylabel("第二高出價 ÷ 最高出價（中位數）", fontsize=12, color=INK)
    ax.set_title("Timeboost：人數變多，第二名並沒有更接近第一名", fontsize=15, color=INK, loc="left", pad=10)
    fig.tight_layout()
    fig.savefig(FIG / "ext_timeboost_ratio_by_n.png", dpi=200)
    plt.close(fig)

    # 圖 3：每月 第二名÷第一名 與 第一名競標者的得標率
    fig, ax1 = plt.subplots(figsize=(10, 4.6))
    xm = np.arange(len(m))
    top1 = R.groupby("month").winner.agg(lambda s: float(s.value_counts(normalize=True).iloc[0]))
    ax1.bar(xm, 100 * top1.values, color=PURPLE, alpha=0.75, label="當月贏最多輪的競標者，得標比例（左軸）")
    ax1.set_ylabel("得標比例（%）", fontsize=11, color=INK)
    ax1.set_ylim(0, 100)
    ax2 = ax1.twinx()
    med_ratio = two.groupby(two.day.str.slice(0, 7)).apply(lambda g: float((g.second / g.top).median()))
    ax2.plot(xm, med_ratio.reindex(m.month).values, color=GREEN, lw=2, marker="o", ms=4, label="第二高 ÷ 最高出價，中位數（右軸）")
    ax2.set_ylim(0, 1)
    ax1.set_xticks(xm)
    ax1.set_xticklabels(m.month, rotation=45, fontsize=9)
    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, frameon=False, fontsize=10.5, loc="upper left")
    for a_ in (ax1, ax2):
        a_.spines["top"].set_visible(False)
    ax1.set_title("Timeboost 每月：2026 年 3 月起，第一名和第二名的差距突然拉大", fontsize=15, color=INK, loc="left", pad=10)
    fig.tight_layout()
    fig.savefig(FIG / "ext_timeboost_monthly.png", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    main()
