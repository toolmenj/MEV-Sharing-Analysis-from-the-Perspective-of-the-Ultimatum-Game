"""擴展分析 方向 5：依 MEV 種類拆開看分潤（報告 5.6 節）。

輸入：data/raw/block_txs_10k.jsonl（50_fetch_block_txs.py）、data/processed/slots_10k.csv（04_analyze.py, MEV_EXT=1）
輸出：results/ext_mev_types.json、report/figures/ext_mev_*.png

三個問題：
  A. 組成：付給 Builder 的錢裡，各種 MEV 各占多少；依影響分成「有益／中性或有爭議／有害」三類
  B. 區塊層：區塊價值主要來自哪一類 MEV 時，Proposer 分到的比例有沒有不同
  C. 交易層：Searcher 把利潤的幾成付給 Builder（只算獲利全部是 ETH 的交易）；三明治受害者損失的下界
用法：python analysis/51_mev_types.py
"""
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import mev_classify as C  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RAW, PROC, RES, FIG = ROOT / "data" / "raw", ROOT / "data" / "processed", ROOT / "results", ROOT / "report" / "figures"
ETH = 1e18
CATS = ["sandwich", "nonatomic", "atomic_arb", "liquidation", "intent", "other"]
MEV = CATS[:-1]
IMPACT = {"atomic_arb": "beneficial", "liquidation": "beneficial", "intent": "beneficial",
          "nonatomic": "contested", "sandwich": "harmful"}
BUCKETS = ["beneficial", "contested", "harmful"]
LABEL = {"sandwich": "sandwich", "nonatomic": "non-atomic (CEX-DEX?)", "atomic_arb": "atomic arbitrage",
         "liquidation": "liquidation", "intent": "intent settlement", "other": "other (non-MEV)"}
SEED = 20261209


def q(s, ps=(0.05, 0.25, 0.5, 0.75, 0.95)):
    s = pd.Series(s).dropna()
    if len(s) == 0:
        return {"n": 0}
    return {"n": int(len(s)), "mean": float(s.mean()), **{f"p{int(p * 100)}": float(s.quantile(p)) for p in ps}}


def hhi(counter):
    tot = sum(counter.values())
    return float(sum((v / tot) ** 2 for v in counter.values())) if tot else None


def ols(y, X, names):
    X = np.column_stack([np.ones(len(y))] + list(X))
    names = ["const"] + names
    XtX_inv = np.linalg.inv(X.T @ X)
    beta = XtX_inv @ X.T @ y
    e = y - X @ beta
    n, k = X.shape
    meat = (X * e[:, None]).T @ (X * e[:, None])
    V = XtX_inv @ meat @ XtX_inv * n / (n - k)
    se = np.sqrt(np.diag(V))
    r2 = 1 - (e @ e) / ((y - y.mean()) @ (y - y.mean()))
    p = 2 * (1 - stats.t.cdf(np.abs(beta / se), n - k))
    return {"n": int(n), "r2": float(r2),
            "coef": {nm: {"b": float(b), "se": float(s), "p": float(pp)} for nm, b, s, pp in zip(names, beta, se, p)}}


def main():
    blocks = []
    with (RAW / "block_txs_10k.jsonl").open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                blocks.append(json.loads(line))
    public = C.public_contracts(blocks)
    for b in blocks:
        C.classify_block(b, public)
    na_keep = C.finalize_nonatomic(blocks)
    out = {"n_blocks": len(blocks), "n_public_contracts": len(public), "n_nonatomic_contracts": len(na_keep),
           "nonatomic_min_block_frac": C.NONATOMIC_MIN_BLOCK_FRAC,
           "public_min_senders": C.PUBLIC_MIN_SENDERS, "impact": IMPACT}

    # ---------- 每個區塊的各類收入 ----------
    rows = []
    tx_rows = []
    for b in blocks:
        r = {"slot": b["slot"], "block_number": b["block_number"], "miner": b["miner"]}
        for c in CATS:
            r[c] = 0.0
        r["other"] += int(b["rest_prio"]) / ETH
        for t in b["txs"]:
            pay = (int(t["prio"]) + int(t["cb"])) / ETH
            r[t["cat"]] += pay
            tx_rows.append({"slot": b["slot"], "block_number": b["block_number"], "i": t["i"], "h": t["h"],
                            "to": t["to"], "from": t["from"], "cat": t["cat"], "victim": t["victim"],
                            "pair": t["pair"], "pay": pay, "cb": int(t["cb"]) / ETH, "prio": int(t["prio"]) / ETH,
                            "vl": C.venue_loss(t), "n_pools": C.n_pools(t)})
        r["n_victims"] = sum(t["victim"] for t in b["txs"])
        rows.append(r)
    bd = pd.DataFrame(rows)
    tx = pd.DataFrame(tx_rows)
    bd["revenue"] = bd[CATS].sum(axis=1)
    bd["mev"] = bd[MEV].sum(axis=1)

    # ---------- 對帳：交易加總的 Builder 收入 vs 04_analyze 量到的區塊價值 ----------
    sl = pd.read_csv(PROC / "slots_10k.csv")
    m = bd.merge(sl, on="slot", how="left")
    chk = m[m["block_value_eth"].notna() & (m["block_value_eth"] > 0) & (m["payment_tx_from_miner"] == True)]  # noqa: E712
    out["reconcile"] = {
        "n": int(len(chk)),
        "revenue_over_block_value": q(chk["revenue"] / chk["block_value_eth"]),
        "note": "區塊價值 = Builder 餘額變化 + 付給 Proposer；交易加總的收入還沒扣 Builder 的退款與自己的 gas，所以應 ≥ 1",
    }

    # ---------- A. 組成 ----------
    tot = {c: float(bd[c].sum()) for c in CATS}
    cnt = tx["cat"].value_counts().to_dict()
    cnt["other"] = int(cnt.get("other", 0) + sum(b["rest_n"] for b in blocks))
    mev_tot = sum(tot[c] for c in MEV)
    comp = {c: {"n_tx": int(cnt.get(c, 0)), "builder_revenue_eth": tot[c],
                "share_of_all_revenue": tot[c] / sum(tot.values()),
                "share_of_mev": tot[c] / mev_tot if c in MEV else None,
                "n_blocks_with": int((bd[c] > 0).sum())} for c in CATS}
    out["composition"] = comp
    out["n_sandwich_victims"] = int(tx["victim"].sum())

    def bucket_shares(df, excl_liq=False):
        cats = [c for c in MEV if not (excl_liq and c == "liquidation")]
        s = {k: float(sum(df[c].sum() for c in cats if IMPACT[c] == k)) for k in BUCKETS}
        t = sum(s.values())
        return {k: v / t for k, v in s.items()}

    rng = np.random.default_rng(SEED)
    boot = {"incl_liq": defaultdict(list), "excl_liq": defaultdict(list)}
    idx = np.arange(len(bd))
    for _ in range(1000):
        bs = bd.iloc[rng.choice(idx, len(idx))]
        for key, ex in (("incl_liq", False), ("excl_liq", True)):
            for k, v in bucket_shares(bs, ex).items():
                boot[key][k].append(v)
    out["impact_buckets"] = {}
    for key, ex in (("incl_liq", False), ("excl_liq", True)):
        pt = bucket_shares(bd, ex)
        out["impact_buckets"][key] = {k: {"share": pt[k], "ci95": [float(np.percentile(boot[key][k], 2.5)),
                                                                    float(np.percentile(boot[key][k], 97.5))]}
                                      for k in BUCKETS}
    # 每個區塊各自算比例再取平均（不讓少數大區塊主導）
    has = bd[bd["mev"] > 0]
    out["impact_buckets"]["per_block_mean"] = {
        k: float((has[[c for c in MEV if IMPACT[c] == k]].sum(axis=1) / has["mev"]).mean()) for k in BUCKETS}
    out["largest_single_tx_eth"] = {c: float(tx[tx["cat"] == c]["pay"].max()) if (tx["cat"] == c).any() else None
                                    for c in MEV}
    out["top_tx_share_of_category"] = {
        c: float(tx[tx["cat"] == c]["pay"].max() / tot[c]) if tot[c] > 0 else None for c in MEV}

    # Searcher 集中度（以被呼叫的合約計）
    conc = {}
    for c in MEV:
        s = tx[tx["cat"] == c]
        cc = Counter(dict(s.groupby("to")["pay"].sum()))
        top = cc.most_common(3)
        conc[c] = {"n_contracts": len(cc), "hhi_by_payment": hhi(cc),
                   "top1_share": top[0][1] / sum(cc.values()) if top else None,
                   "top3_share": sum(v for _, v in top) / sum(cc.values()) if top else None}
    out["searcher_concentration"] = conc

    # ---------- B. 區塊層：Proposer 分潤 ----------
    v = m[(m["block_value_eth"] > 0) & (m["payment_tx_from_miner"] == True)].copy()  # noqa: E712
    v["share"] = v["winning_bid_eth"] / v["block_value_eth"]
    for c in MEV:
        v[f"f_{c}"] = v[c] / v["revenue"].where(v["revenue"] > 0)
    v["f_mev"] = v["mev"] / v["revenue"].where(v["revenue"] > 0)

    def dom(r):
        if r["mev"] <= 0 or r["revenue"] <= 0 or r["mev"] / r["revenue"] < 0.5:
            return "mostly_non_mev"
        return max(MEV, key=lambda c: r[c])
    v["dominant"] = v.apply(dom, axis=1)
    out["proposer_share_by_dominant"] = {k: {**q(g["share"]), "agg": float(g["winning_bid_eth"].sum() / g["block_value_eth"].sum())}
                                         for k, g in v.groupby("dominant")}
    rb = v[(v["share"] >= 0) & (v["share"] <= 1.5) & v["rival_best_before_eth"].notna() & (v["revenue"] > 0)].copy()
    rb["rival_over_value"] = rb["rival_best_before_eth"] / rb["block_value_eth"]
    fs = [f"f_{c}" for c in MEV]
    out["regression_share_on_mev_mix"] = ols(
        rb["share"].values, [rb[f].values for f in fs] + [np.log(rb["block_value_eth"].values)],
        fs + ["log_block_value"])
    out["regression_share_on_mev_mix_with_competition"] = ols(
        rb["share"].values,
        [rb[f].values for f in fs] + [rb["rival_over_value"].values, rb["winner_is_top2"].astype(float).values,
                                      np.log(rb["block_value_eth"].values)],
        fs + ["rival_best_over_V", "winner_is_top2", "log_block_value"])
    # 非原子 MEV 是否集中在特定 Builder（獨家訂單流）
    wl = v.groupby("winner_label")
    excl = pd.DataFrame({"blocks_share": wl.size() / len(v),
                         "nonatomic_share": wl["nonatomic"].sum() / v["nonatomic"].sum(),
                         "atomic_arb_share": wl["atomic_arb"].sum() / v["atomic_arb"].sum(),
                         "sandwich_share": wl["sandwich"].sum() / v["sandwich"].sum()}).sort_values("blocks_share", ascending=False)
    out["by_winner_builder"] = {k: {c: float(x) for c, x in r.items()} for k, r in excl.head(8).iterrows()}

    # ---------- C. 交易層：Searcher 付給 Builder 的比例 ----------
    def gross(vls):
        """毛利 = 交易池合計流出的資產（付給 Builder 之前）。只算全部是 ETH 的。"""
        g = defaultdict(int)
        for vl in vls:
            for k, x in vl.items():
                g[k] += x
        g = {k: x for k, x in g.items() if x != 0}
        if set(g) != {"ETH"}:
            return None
        return g["ETH"] / ETH

    take = []
    for c in ["atomic_arb", "liquidation"]:
        for r in tx[tx["cat"] == c].itertuples():
            g = gross([r.vl])
            if g and g > 0:
                take.append({"cat": c, "gross": g, "pay": r.pay, "take": r.pay / g, "to": r.to})
    sw = tx[tx["cat"] == "sandwich"]
    for (_, _), g in sw.groupby(["block_number", "pair"]):
        gg = gross(list(g["vl"]))
        if gg and gg > 0:
            take.append({"cat": "sandwich", "gross": gg, "pay": g["pay"].sum(), "take": g["pay"].sum() / gg,
                         "to": g["to"].iloc[0]})
    tk = pd.DataFrame(take)
    out["builder_take_of_searcher_profit"] = {
        c: {**q(g["take"]), "agg": float(g["pay"].sum() / g["gross"].sum()), "gross_eth_sum": float(g["gross"].sum()),
            "coverage_of_category_tx": float(len(g) / max(1, (tx["cat"] == c).sum() / (2 if c == "sandwich" else 1)))}
        for c, g in tk.groupby("cat")} if len(tk) else {}
    n_pairs = int(sw.groupby(["block_number", "pair"]).ngroups) if len(sw) else 0
    swk = tk[tk["cat"] == "sandwich"] if len(tk) else tk
    out["sandwich"] = {
        "n_pairs": n_pairs, "n_pairs_eth_profit": int(len(swk)),
        "searcher_gross_eth_sum": float(swk["gross"].sum()) if len(swk) else 0.0,
        "builder_payment_eth_sum": float(swk["pay"].sum()) if len(swk) else 0.0,
        "note": "受害者損失 ≥ 攻擊者毛利（攻擊者賺的錢來自受害者多付的價差），所以毛利是受害者損失的下界；只算獲利全為 ETH 的配對",
    }

    # ---------- 人工核對用：每類隨機 5 筆 ----------
    rnd = random.Random(SEED)
    out["spot_check"] = {}
    for c in MEV:
        s = tx[tx["cat"] == c]
        pick = s.sample(min(5, len(s)), random_state=SEED) if len(s) else s
        out["spot_check"][c] = [{"tx": f"https://etherscan.io/tx/{r.h}", "block": int(r.block_number), "pos": int(r.i),
                                 "builder_payment_eth": round(r.pay, 6)} for r in pick.itertuples()]
    rnd.random()

    RES.mkdir(exist_ok=True)
    (RES / "ext_mev_types.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    # ---------- 圖 ----------
    FIG.mkdir(exist_ok=True, parents=True)
    col = {"beneficial": "#228833", "contested": "#CCBB44", "harmful": "#EE6677"}
    fig, ax = plt.subplots(figsize=(6.4, 3.2))
    for j, key in enumerate(["incl_liq", "excl_liq"]):
        left = 0
        for k in BUCKETS:
            w = out["impact_buckets"][key][k]["share"]
            ax.barh(j, w, left=left, color=col[k], label=k if j == 0 else None)
            if w > 0.04:
                ax.text(left + w / 2, j, f"{w:.0%}", ha="center", va="center", fontsize=9)
            left += w
    ax.set_yticks([0, 1], ["all MEV", "excl. liquidation"])
    ax.set_xlim(0, 1); ax.set_xlabel("share of MEV payments to builders")
    ax.legend(ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.25), frameon=False)
    fig.tight_layout(); fig.savefig(FIG / "ext_mev_impact.png", dpi=160); plt.close(fig)

    order = [k for k in ["atomic_arb", "nonatomic", "sandwich", "liquidation", "intent", "mostly_non_mev"]
             if k in out["proposer_share_by_dominant"] and out["proposer_share_by_dominant"][k]["n"] >= 10]
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    ax.boxplot([v[v["dominant"] == k]["share"].clip(0, 1.3) for k in order], showfliers=False)
    ax.set_xticks(range(1, len(order) + 1),
                  [f"{LABEL.get(k, 'mostly non-MEV')}\n(n={out['proposer_share_by_dominant'][k]['n']})" for k in order],
                  fontsize=7)
    ax.set_ylabel("proposer share"); ax.set_title("proposer share by dominant MEV type of the block", fontsize=9)
    fig.tight_layout(); fig.savefig(FIG / "ext_mev_share_by_type.png", dpi=160); plt.close(fig)

    if len(tk):
        fig, ax = plt.subplots(figsize=(6.4, 3.2))
        for c, cl in (("atomic_arb", "#228833"), ("sandwich", "#EE6677"), ("liquidation", "#4477AA")):
            s = tk[tk["cat"] == c]["take"].clip(0, 1.2)
            if len(s) >= 10:
                ax.hist(s, bins=48, range=(0, 1.2), histtype="step", lw=1.6, color=cl, density=True,
                        label=f"{LABEL[c]} (n={len(s)})")
        ax.set_xlabel("builder payment / searcher gross profit"); ax.set_ylabel("density"); ax.legend(fontsize=8)
        fig.tight_layout(); fig.savefig(FIG / "ext_mev_builder_take.png", dpi=160); plt.close(fig)
    print(json.dumps({k: out[k] for k in ["n_blocks", "reconcile", "impact_buckets", "proposer_share_by_dominant",
                                          "builder_take_of_searcher_profit", "sandwich"]},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
