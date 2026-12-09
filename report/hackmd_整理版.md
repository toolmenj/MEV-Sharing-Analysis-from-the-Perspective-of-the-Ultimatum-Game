# 最後通牒賽局視角下的 MEV 分潤分析

## 組員
1. B15902045 曾士育
2. B15902113 周家釩
3. R15631009 鄧杰修
4. T15701209 林玎揚

# slide和report連結
- [slide link](https://docs.google.com/presentation/d/13EgfnB2rPzgi6xteHM1kxeUGpZyruyGy/edit)
- [report](https://github.com/toolmenj/MEV-Sharing-Analysis-from-the-Perspective-of-the-Ultimatum-Game/blob/main/report/report.md)
- [程式與資料（GitHub）](https://github.com/toolmenj/MEV-Sharing-Analysis-from-the-Perspective-of-the-Ultimatum-Game)

# 授權
只要是我們獨立推導的公式或概念，或是我們寫的code，都可以供後人自由使用。

# 研究成果

> **一句話**：以太坊 MEV-Boost 裡，Builder 付給 Proposer 的錢是由 Builder 之間的**競爭**決定的，不是由公平偏好決定的；但競爭不完全，第一名常比第二名強一截，所以 Proposer 只拿到區塊價值的約 64%。

## 研究問題

最後通牒賽局裡，提議者決定怎麼分一筆錢，回應者只能接受或拒絕。理論預測提議者幾乎全拿，但真人實驗中提議多落在四到五成。

以太坊上，Builder 向 Proposer 出價「用我的區塊，我付你這麼多」，Proposer 只能接受或不接受，結構很像最後通牒賽局。但鏈上多了三件事：

1. **很多家 Builder 同時出價**（競爭）
2. **Proposer 可以自己建塊**（外部選項 $L$）
3. **出價公開、可以一直加價，每 12 秒重複一次**

我們要回答：加入這些特性後，Proposer 應該分到多少？鏈上資料符合嗎？鏈上還看得到公平偏好嗎？

## 四個部分

| 部分 | 講者 | 在回答什麼 | 答案 |
|---|---|---|---|
| 一、模型主體 | 曾士育 | 加入競爭與外部選項後，得標價是多少？ | 得標價 $= \max(V_2, L)$，重點是第二名多強 |
| 二、公平偏好與統整 | 林玎揚 | 如果 Proposer 在乎公平呢？ | 公平門檻永遠不到一半，有競爭時通常不起作用 |
| 三、鏈上資料實證 | 鄧杰修 | 真實市場是不是這樣？ | 價格貼著第二名的出價；但 Proposer 只拿 64%；看不到公平偏好 |
| 四、智能合約 | 周家釩 | 沒有競爭時，怎麼在鏈上做最後通牒實驗？ | commit-reveal 合約，27 項測試通過，用模擬玩家跑完 600 局 |

用詞：$V_1$、$V_2$ 是第一名、第二名 Builder 的區塊價值；得標價是得標 Builder 付給 Proposer 的錢；**Proposer 分潤比例 = 得標價 ÷ 區塊價值**。

## 第一部分　模型：從最後通牒到競爭出價

| 情境 | 均衡得標價 | Proposer 分潤比例 |
|---|---|---|
| 一個 Builder、沒有外部選項（命題 1） | $0$ | $0$ |
| 一個 Builder、有外部選項 $L$（命題 2） | $L$ | $L / V_1$ |
| 多個 Builder、有外部選項 $L$（命題 3） | $\max(V_2, L)$ | $\max(V_2, L)/V_1$ |

- **分潤由「第二名有多強」決定，不是由 Builder 有幾家決定。** 第二名貼近第一名，Proposer 幾乎全拿；第二名很弱，就退回最後通牒。
- MEV-Boost 的出價公開、可以一直加價，像公開喊價的拍賣，所以這個結果不需要假設 Builder 知道彼此的價值。
- **命題 4**：若各家價值獨立且均勻分布，Proposer 分潤比例的期望值是 $(n-1)/n$，20 家時是 95%。若價值是厚尾分布（偶爾出現大額 MEV），20 家時只有約 68%。這兩個數字是在假設的分布下模擬的，不是從資料估計的。

![分潤比例與 Builder 家數](https://raw.githubusercontent.com/toolmenj/MEV-Sharing-Analysis-from-the-Perspective-of-the-Ultimatum-Game/main/report/figures/model_share_vs_n.png)

## 第二部分　公平偏好與模型統整

用 Fehr–Schmidt (1999) 的公平偏好模型：拿得比對方少會不舒服，程度用 $\alpha$ 表示。回應者願意接受的最低金額（公平門檻）是

$$
\frac{\alpha}{1+2\alpha} V
$$

$\alpha = 0.5$ 時要拿 25%，$\alpha = 1$ 時 33.3%，$\alpha = 4$ 時 44.4%。**不管 $\alpha$ 多大，門檻都不到一半。**

![公平門檻](https://raw.githubusercontent.com/toolmenj/MEV-Sharing-Analysis-from-the-Perspective-of-the-Ultimatum-Game/main/report/figures/model_fs_threshold.png)

**命題 8**：有競爭時，得標價 $= \max(V_2,\ \text{公平門檻})$。只要第二名的價值超過第一名的一半，公平偏好就完全沒有作用。

公平門檻真的有作用的機率（各家價值均勻分布，模擬 20 萬次）：

| Builder 家數（含得標者） | $\alpha=0.5$ | $\alpha=1$ | $\alpha=4$ |
|---|---|---|---|
| 1 | 100% | 100% | 100% |
| 2 | 25.0% | 33.3% | 44.5% |
| 3 | 6.4% | 11.2% | 19.8% |
| 5 | 0.4% | 1.2% | 4.0% |
| 10 | 0.0% | 0.0% | 0.1% |

**四種情境總表**

| | 沒有公平偏好 | 有公平偏好 |
|---|---|---|
| 一個 Builder，$L=0$ | $0$ | $\dfrac{\alpha}{1+2\alpha}V$ |
| 一個 Builder，有 $L$ | $L$ | $\dfrac{\alpha V + (1-\beta)L}{1+2\alpha}$ |
| 多個 Builder，有 $L$ | $\max(V_2, L)$ | $\max(V_2, \text{公平門檻})$ |

三股力量把 Proposer 的分潤往上推：**競爭、外部選項、公平偏好**，均衡價格是三者中最強的那個。

## 第三部分　鏈上資料實證

**資料**（全部來自公開來源，不需要帳號）

| 資料 | 來源 | 範圍 |
|---|---|---|
| 被採用的區塊與得標價 | 7 個 MEV-Boost relay 的公開資料介面 | 2026-11-04 至 11-18，14 天，92,587 個區塊 |
| 每個區塊的全部出價 | 同上 | 隨機抽 1,000 個區塊，每個區塊中位數 5,418 筆出價 |
| 區塊內容與餘額 | 公開以太坊節點 | 同 1,000 個區塊，區塊雜湊與 relay 紀錄全部相符 |

**市場概況**：Titan 一家占 53.0%，前三家合計 84.1%，HHI 0.338，高度集中。但每個區塊有出價的 Builder 中位數是 21 家：得標集中，不等於沒有競爭。

![Builder 市占](https://raw.githubusercontent.com/toolmenj/MEV-Sharing-Analysis-from-the-Perspective-of-the-Ultimatum-Game/main/report/figures/emp_builder_share.png)

**四個預測的檢驗結果**

| 預測 | 結果 |
|---|---|
| 一、得標價 ≈ 對手最高出價 | **成立**。對手最高出價 ÷ 得標價的中位數 0.9997（7 個 relay，697 個區塊）；只用出價清單完整的 3 個 relay 是 0.993（347 個區塊）。接近最後通牒（對手不到一半）的區塊只有 0.4% |
| 二、對手越強，Proposer 分越多 | **方向成立**（迴歸係數 0.56）。但 Proposer 分潤中位數只有 **64%**，前兩大 Builder 得標時 Proposer 少拿約 6 個百分點；Builder 家數和 HHI 都看不出影響 |
| 三、外部選項很少決定價格 | **成立**。只有約 3.7% 的區塊由外部選項決定，但結論對 $L$ 的假設敏感 |
| 四、鏈上看不到公平偏好 | **成立**。分潤低於 20% 的區塊（2.1%）照樣被採用；分潤高低可以由競爭解釋 |

![對手出價與得標價的比值](https://raw.githubusercontent.com/toolmenj/MEV-Sharing-Analysis-from-the-Perspective-of-the-Ultimatum-Game/main/report/figures/emp_rival_ratio_hist.png)

![Proposer 分潤比例分布](https://raw.githubusercontent.com/toolmenj/MEV-Sharing-Analysis-from-the-Perspective-of-the-Ultimatum-Game/main/report/figures/emp_share_hist.png)

**不同 Builder 差很多**

| 得標 Builder | 區塊數 | Proposer 分潤比例中位數 |
|---|---|---|
| Titan（市占第 1） | 435 | 57.8% |
| BuilderNet | 126 | 61.9% |
| Eureka | 50 | 65.9% |
| Quasar（市占第 2） | 171 | 76.7% |
| bombora | 29 | 90.1% |
| Builder+ | 27 | 108.2%（倒貼搶市占） |

**怎麼解讀**：價格確實貼著第二名的出價（預測一），但第一名的區塊比第二名願意出的價值錢一截，差的那段留給自己。合理的解釋是得標 Builder 有對手拿不到的獨家訂單流（推測）。

![分潤比例對對手強度](https://raw.githubusercontent.com/toolmenj/MEV-Sharing-Analysis-from-the-Perspective-of-the-Ultimatum-Game/main/report/figures/emp_share_vs_rival.png)

## 第四部分　智能合約：commit-reveal 最後通牒賽局

鏈上資料只看得到「有競爭」的結果。要看沒有競爭時人會怎麼做，需要可控的實驗環境，所以我們寫了一個能在鏈上玩最後通牒賽局的合約。

| 步驟 | 內容 |
|---|---|
| 開局 | 實驗者付出獎金池，指定兩位玩家 |
| 承諾 | 提議者交出價的雜湊值，回應者交「最低可接受金額」的雜湊值，各付押金 |
| 揭露 | 雙方公開數字，合約核對 |
| 結算 | 出價 ≥ 接受門檻就成交，否則兩人都拿 0；不揭露的人押金被沒收 |

- 回應者事先承諾最低可接受金額（strategy method），每一局都能拿到完整的策略資料。
- 單元測試 27 項全部通過，包含照抄承諾、重放、重入攻擊等情況。
- 用模擬玩家在本機測試鏈跑了 600 局：「公平 對 公平」的平均出價 43.8%、接受率 96.6%，與第二部分的理論值 43.3%、97% 相符。**這是模擬，不是真人實驗。**

## 結論

1. **Proposer 應該分到多少？** 得標價 = 競爭（第二名的價值）、外部選項、公平門檻三者取最大。有競爭時，就是第二名的價值。
2. **鏈上資料符合嗎？** 「價格貼著第二名的出價」符合得很好。但 Proposer 只拿到約 64%，MEV-Boost 是一個「價格由競爭決定、但第一名有獨家優勢」的市場，介於完全競爭與最後通牒之間。
3. **公平偏好還在嗎？** 鏈上看不到，理論上也不需要。真正要擔心的是競爭消失的時候，那時只剩外部選項保護 Proposer。
4. **對機制設計的含意**：該監測的不是 Builder 家數或 HHI，而是**第一名和第二名的差距**。

## 限制

- 區塊價值是毛額：Builder 事後退給訂單提供者的錢量不到，所以 Builder 留下的三成多是上限。
- 出價資料不完整：兩個 relay 的出價清單被截斷在 500 筆，兩個 relay 連不上。
- 1,000 個抽樣區塊中有 145 個找不到付款交易而被排除。
- 對手的出價不一定等於對手的價值，量到的是第二名價值的下界。
- 外部選項 $L$ 只有粗略代理，結論對它敏感。
- 資料只有 14 天。
- 合約只用模擬玩家跑過，尚未部署到測試網、尚未做真人實驗。

## 未來展望

- 把 Searcher → Builder 與 Builder → Proposer 兩層串成一個模型。
- 加入重複賽局與聲譽：Builder 每 12 秒就遇到一次同樣的對手。
- 拉長資料期間，並估計每個區塊的外部選項。
- 部署合約到測試網，做真人實驗，比較匿名鏈上環境與傳統實驗室。

# Proposal（期初提案原文）

## 研究動機:
最後通牒賽局（Ultimatum Game）是賽局理論中最經典的談判模型：提議者（Proposer）提出一筆金額的分配方式，回應者（Responder）只能選擇「接受」或「拒絕」，若拒絕則雙方皆一無所獲。理論上的子賽局完美均衡（SPE）預測提議者只會給出極小的金額，而回應者仍會接受；但大量實驗顯示，人們實際提出的分配多落在 40%～50%，且低於 20% 的提議經常被拒絕。

我們注意到，區塊鏈上的 MEV（Maximal Extractable Value）分潤過程，在結構上與最後通牒賽局高度相似：

| 環節 | 提議者 | 回應者 | 「拒絕」的意義 |
|---|---|---|---|
| Searcher → Builder | Searcher 決定把多少 MEV 透過 priority fee / coinbase transfer 分給 Builder | Builder | 不把該 bundle 打包進區塊 |
| Builder → Proposer（PBS / MEV-Boost） | Builder 決定把多少區塊價值以 bid 付給 Proposer | Proposer（驗證者） | 改用其他 Builder 的區塊，或自行本地建塊 |

與教科書版本不同的是，鏈上的分潤具有**多個競爭的提議者**、**回應者具有外部選項（outside option）**、以及**重複且公開可觀察**等特性。這些特性如何改變均衡下的分配比例，目前相關的數學分析仍不多見。加上 MEV-Boost relay 的出價資料是公開的，讓我們有機會用真實的鏈上資料來檢驗理論預測，因此我們想以此為題，結合賽局理論與區塊鏈實證進行研究。

### 研究目標:
- 以最後通牒賽局為基礎，建立 Searcher–Builder–Proposer 兩層分潤的數學模型
- 在模型中依序加入「多提議者競爭」、「回應者外部選項」與「公平偏好」，推導各情境下的均衡分配
- 以 MEV-Boost relay 的公開資料，檢驗實際的分潤比例是否符合模型預測
- 撰寫一個以 commit-reveal 實作的最後通牒賽局智能合約，在可控環境下進行小規模實驗，作為實證資料的對照

### 模型初步構想:

**1. 基本模型**

設可分配的總價值為 $V$，提議者給回應者 $s \in [0, V]$。回應者接受時，報酬為 $(V-s,\ s)$；拒絕時為 $(0,\ 0)$。SPE 為 $s^* \to 0$。

**2. 加入外部選項**

在 PBS 中，Proposer 拒絕某個 Builder 的 bid 後，仍可本地建塊並取得價值 $L$。因此回應者接受的條件變為 $s \ge L$，均衡下 $s^* = L$。

**3. 加入多提議者競爭**

若有 $n$ 個 Builder 同時對同一個 slot 出價，各自能從區塊萃取的價值為 $V_1 \ge V_2 \ge \dots \ge V_n$，情境會從最後通牒賽局轉為類似第一價格拍賣的結構，均衡出價趨近 $\max(V_2, L)$。我們想刻畫：當 Builder 市場集中度提高（$n$ 變小、$V_1 - V_2$ 變大）時，分潤比例如何從「競爭」退回到「最後通牒」的極端。

**4. 加入公平偏好（Fehr–Schmidt）**

回應者的效用為
$$
U_R(s) = s - \alpha \cdot \max(V - 2s,\ 0)
$$
此時回應者接受的門檻為
$$
s \ge \frac{\alpha}{1 + 2\alpha} V
$$
我們想探討：在匿名且由程式自動化執行的鏈上環境中，「公平偏好」是否仍然存在，抑或回應者行為會更接近 SPE 的預測。

### 實證與實驗設計:
- **鏈上資料**：從 MEV-Boost relay 的 Data API（`proposer_payload_delivered`、`builder_blocks_received`）收集歷史出價，計算每個 slot 中 Proposer 所得占區塊總價值的比例，並與 Builder 集中度做迴歸分析
- **智能合約實驗**：
  - 雙方先送出承諾 $H(\text{offer} \| \text{salt})$ 與 $H(\text{threshold} \| \text{salt})$，再揭露，由合約自動結算，避免任一方看到對方的選擇後再行動
  - 回應者採用 strategy method（事先承諾最低可接受門檻），可以一次收集完整的策略資料
  - 設置揭露期限與押金，處理拒不揭露的情況
  - 先在測試網上部署並進行實驗

### 期初進度（提案當時）:
- 已閱讀最後通牒賽局與公平偏好模型的相關文獻，並整理 MEV 與 PBS 的運作機制
- 已確認 Searcher→Builder 與 Builder→Proposer 兩個環節可以對應到最後通牒賽局，並完成初步的問題定義
- 已確認 MEV-Boost relay 的公開資料可以作為實證資料來源

# 參考資料
- Güth, W., Schmittberger, R., & Schwarze, B. (1982). *An experimental analysis of ultimatum bargaining.* Journal of Economic Behavior & Organization, 3(4), 367–388.
- Fehr, E., & Schmidt, K. M. (1999). *A theory of fairness, competition, and cooperation.* The Quarterly Journal of Economics, 114(3), 817–868.
- Roth, A. E., Prasnikar, V., Okuno-Fujiwara, M., & Zamir, S. (1991). *Bargaining and market behavior in Jerusalem, Ljubljana, Pittsburgh, and Tokyo: An experimental study.* American Economic Review, 81(5), 1068–1095.
- Selten, R. (1967). *Die Strategiemethode zur Erforschung des eingeschränkt rationalen Verhaltens im Rahmen eines Oligopolexperimentes.* In Beiträge zur experimentellen Wirtschaftsforschung.
- Daian, P., et al. (2020). *Flash Boys 2.0: Frontrunning in Decentralized Exchanges, Miner Extractable Value, and Consensus Instability.* IEEE S&P.
- Heimbach, L., Kiffer, L., Ferreira Torres, C., & Wattenhofer, R. (2023). *Ethereum's proposer-builder separation: Promises and realities.* ACM IMC.
- Gupta, T., Pai, M. M., & Resnick, M. (2023). *The centralizing effects of private order flow on proposer-builder separation.* AFT.
- Öz, B., Sui, D., Thiery, T., & Matthes, F. (2024). *Who wins Ethereum block building auctions and why?* AFT.
- Flashbots. *MEV-Boost* documentation & Relay Data API. https://docs.flashbots.net/ 、https://flashbots.github.io/relay-specs/
- Ethereum Foundation. *Proposer-Builder Separation (PBS).* https://ethereum.org/en/roadmap/pbs/
