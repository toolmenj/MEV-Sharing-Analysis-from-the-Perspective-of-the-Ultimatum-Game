# 最後通牒賽局視角下的 MEV 分潤分析

## 組員
1. B15902045 曾士育
2. B15902113 周家釩
3. R15631009 鄧杰修
4. T15701209 林玎揚

## 連結
- [slide link](https://docs.google.com/presentation/d/13EgfnB2rPzgi6xteHM1kxeUGpZyruyGy/edit)
- [report（GitHub）](https://github.com/toolmenj/MEV-Sharing-Analysis-from-the-Perspective-of-the-Ultimatum-Game/blob/main/report/report.md)
- [程式與資料（GitHub）](https://github.com/toolmenj/MEV-Sharing-Analysis-from-the-Perspective-of-the-Ultimatum-Game)
- [鏈上資料 DEMO notebook](https://github.com/toolmenj/MEV-Sharing-Analysis-from-the-Perspective-of-the-Ultimatum-Game/blob/main/slides/demo.ipynb)

## 授權
只要是我們獨立推導的公式或概念，或是我們寫的code，都可以供後人自由使用。

[TOC]

**區塊鏈導論 第四組**　鄧杰修、曾士育、林玎揚、周家釩

> **摘要**　我們把以太坊 MEV-Boost 中 Builder 付錢給 Proposer 的過程，看成一個「有很多提議者、回應者有外部選項」的最後通牒賽局。理論上，均衡的得標價是 $\max(V_2, L)$：第二名的 Builder 的區塊價值與 Proposer 自己建塊價值中較大的那個；公平偏好只有在第二名很弱時才有作用。我們用 2026 年 11 月 4 日至 18 日共 14 天、92,587 個區塊的 relay 公開資料檢驗：得標價與對手最高出價的比值中位數為 0.9997，73% 的區塊差距在 5% 以內，符合「競爭定價」；但 Proposer 只拿到區塊價值的 64%（中位數），市占 53% 的最大 Builder 留下的比例最高，表示第一名與第二名之間有一段差距。外部選項只在約 4% 的區塊可能是決定因素，鏈上也看不到公平偏好的痕跡。進一步把 10,000 個區塊的 291 萬筆交易逐筆分類後發現，MEV 約占 Builder 收入的三分之一，以 MEV 為主的區塊只占 3.6%。只看同一家 Builder（Titan）得標的區塊，三明治、疑似 CEX-DEX 為主的區塊價值約是一般區塊的 2.4 倍，Builder 留下的卻只多三到四成，多出來的錢粗估約九成付給了 Proposer（例外是原子套利）：MEV 多半是各家 Builder 都拿得到的，會被競爭出價出掉。差距集中在最大的幾家 Builder，原因我們的資料無法判斷；文獻認為是一般使用者交易的私有訂單流，但我們沒有交易池資料可以驗證。口頭報告後我們擴大分析：全部 92,587 個區塊的分潤中位數同樣是 64%，另抽 10,000 個區塊的出價重現了「得標價貼著第二名」，而且家數與集中度在十倍樣本下仍沒有解釋力；把同一模型套到 Arbitrum Timeboost 約 70 萬輪拍賣，人數變多並不會讓第二名更接近第一名，而一家獨大的時期，拍賣方拿到的比例從 55% 降到 24%。

---

## 0. 研究問題與報告架構

最後通牒賽局裡，提議者決定怎麼分一筆錢，回應者只能接受或拒絕；拒絕則雙方都拿不到。理論預測提議者幾乎全拿，但真人實驗中提議多落在四到五成，太低的提議常被拒絕（Güth et al., 1982）。

以太坊的 MEV 分潤有兩個環節長得很像這個賽局：

| 環節 | 提議者 | 回應者 | 「拒絕」的意義 |
|---|---|---|---|
| Searcher → Builder | Searcher 決定分多少給 Builder | Builder | 不打包這個 bundle |
| Builder → Proposer（MEV-Boost） | Builder 用出價決定付多少給 Proposer | Proposer（驗證者） | 改用別家 Builder 的區塊，或自己建塊 |

但鏈上多了三件事：**有很多個提議者在競爭**、**回應者有外部選項（自己建塊）**、**出價公開且每 12 秒重複一次**。我們要回答的問題是：

> 加入這些特性後，均衡下 Proposer 應該分到多少？鏈上的實際資料符合嗎？在匿名、由程式自動執行的環境裡，「公平偏好」還看得到嗎？

**我們的立場.** 我們站在區塊鏈維護者（驗證者）的角度。MEV 與私有訂單流讓區塊價值提高：驗證者把區塊交給 Builder 時，拿到的金額約是自己建塊的 2.5 倍（見 3.5 節）。因此 MEV 是維護者收入的重要來源，也是 Builder 分工存在的理由。我們研究的是：這份價值有多少能透過競爭分給維護者，又有多少被少數 Builder 留走。部分 MEV（例如三明治攻擊）會傷害使用者，這不在本研究的範圍，但結論會提到減少這類傷害的機制（6.2 節）。

**為什麼和信任有關.** 區塊鏈要被信任，前提之一是交易排序的權力不被少數人掌握。MEV 分潤決定了誰有誘因、也有能力控制排序，因此值得研究。我們沒有直接量測信任；本研究的結果和信任的關係整理在 6.3 節。

本報告以 Builder → Proposer 這一層為主。前四個部分各由一位組員負責；第五部分是口頭報告後，依教授建議加做的擴展分析：

| 部分 | 內容 | 產出 |
|---|---|---|
| **第一部分　模型主體** | 基本最後通牒 → 外部選項 → 多 Builder 競爭，推導均衡分潤 | 命題 1–4、可檢驗的預測 |
| **第二部分　公平偏好與模型統整** | Fehr–Schmidt 公平偏好下的門檻與最適出價；公平偏好遇到競爭會怎樣；四種情境總表 | 命題 5–8、情境比較表 |
| **第三部分　鏈上資料實證** | 用 MEV-Boost relay 公開資料與鏈上餘額檢驗預測 | 資料集、圖表、迴歸 |
| **第四部分　MEV 來源與 Builder 競爭** | 把 10,000 個區塊的交易依 MEV 種類分類，檢驗「公開型 MEV 讓 Builder 差距小、Proposer 分得多；獨家型相反」 | 分類規則、各類為主的區塊的分潤與對手出價比較 |
| **第五部分　擴展分析** | 擴大第三部分的樣本，並把模型套到 Searcher → Builder、使用者 → Searcher、Arbitrum Timeboost | 四份公開資料的分析與圖表 |

### 用詞統一

本報告與簡報使用同一套名稱：

| 名稱 | 意思 |
|---|---|
| Searcher／Builder／Proposer | 鏈上的三個角色，一律用英文。「提議者／回應者」只用來講一般的最後通牒賽局 |
| 第一名、第二名 | 對同一個區塊，區塊價值最高與次高的 Builder；價值記為 $V_1$、$V_2$ |
| 區塊價值 $V$ | Builder 從這個區塊能收到的手續費與 MEV 總和 |
| 得標價 $s$ | 得標的 Builder 付給 Proposer 的金額 |
| Proposer 分潤比例 $\sigma$ | 得標價 ÷ 區塊價值 |
| 對手最高出價 | 得標當下，其他 Builder 仍有效的最高出價；資料上用它估計 $V_2$ |
| 外部選項 $L$ | Proposer 不採用任何 Builder、自己建塊能得到的價值 |
| 公平門檻 | 有公平偏好的回應者願意接受的最低金額（由 Fehr–Schmidt 模型算出） |
| 公開型／獨家型 MEV | 公開型：Searcher 會把同一個機會送給多家 Builder，每家都拿得到（原子套利、三明治、清算、意圖結算）；獨家型：只有特定 Builder 拿得到（疑似 CEX-DEX、與 Builder 同一家的 Searcher）。這決定第一名與第二名 Builder 的差距 |
| 區塊、slot | slot 是 12 秒一格的出塊時段；資料分析的單位一律稱「區塊」 |


---

## 第一部分　模型主體：從最後通牒到競爭出價

### 1.1 設定

- 一個 slot 的區塊對 Builder $i$ 的價值是 $V_i$（他能從這個區塊收到的手續費與 MEV 總和）。
- Builder 出價 $s$ 給 Proposer。Proposer 接受：Builder 得 $V_i - s$，Proposer 得 $s$。
- Proposer 拒絕所有出價時自己建塊，得到 $L$（**外部選項**，只含公開交易池的手續費），Builder 得 0。
- **分潤比例**定義為 $\sigma = s / V$：Proposer 拿走區塊價值的幾成。

### 1.2 基本模型（一個 Builder、沒有外部選項）

**命題 1.** 設 $L = 0$、只有一個 Builder、雙方只在乎自己的金錢報酬。子賽局完美均衡為 $s^* = 0$，Proposer 接受；$\sigma^* = 0$。

*證明.* 逆向歸納。最後一步，Proposer 接受得 $s$、拒絕得 0，所以任何 $s > 0$ 都接受，$s = 0$ 時無差異。若 Proposer 在 $s=0$ 時拒絕，Builder 想出「比 0 大一點點」但沒有最小的正數，最適反應不存在；所以均衡中 Proposer 必須在 $s=0$ 時接受，Builder 出 $s^*=0$。若金額有最小單位 $\varepsilon$，另有一個均衡是 $s^* = \varepsilon$。$\blacksquare$

這就是教科書版本：提議者幾乎全拿。

### 1.3 加入外部選項

**命題 2.** 只有一個 Builder、Proposer 有外部選項 $L$。若 $V \ge L$，均衡為 $s^* = L$，$\sigma^* = L/V$；若 $V < L$，沒有交易，Proposer 自己建塊。

*證明.* Proposer 接受的條件變成 $s \ge L$。Builder 的利潤 $V - s$ 隨 $s$ 遞減，所以出剛好讓對方接受的最小值 $s = L$；這要求 $V - L \ge 0$。$\blacksquare$

**含意.** 外部選項給 Proposer 一個保底，但 Builder 仍拿走全部的「額外價值」$V - L$——也就是 Builder 靠私有訂單流與 MEV 多做出來的部分。獨占的 Builder 面對的仍是最後通牒，只是底線從 0 變成 $L$。

### 1.4 加入多個 Builder 競爭

現在有 $n$ 個 Builder，價值 $V_1 > V_2 \ge \dots \ge V_n$，同時出價 $b_1,\dots,b_n$。Proposer 選最高出價，但若最高出價低於 $L$ 就自己建塊。同價時由價值較高的 Builder 得標（這是確保均衡存在的標準假設）。

**命題 3.** 令 $p^* = \max(V_2, L)$ 並假設 $V_1 > p^*$。在所有「沒有人出價超過自己價值」的純策略納許均衡中，得標者都是 Builder 1，得標價都是
$$
s^* = \max(V_2,\ L), \qquad \sigma^* = \frac{\max(V_2, L)}{V_1}.
$$

*證明.* 設均衡的最高出價為 $p$。

1. **一定成交，且 $p \ge L$。** 若 $p < L$，沒有人得標，Builder 1 改出 $L$ 可賺 $V_1 - L > 0$。
2. **$p \ge V_2$。** 若 $p < V_2$：得標者若不是 Builder 2，Builder 2 改出 $p' \in (p, V_2)$ 可從 0 變成賺 $V_2 - p' > 0$；得標者若是 Builder 2，Builder 1 改出 $p' \in (p, V_1)$ 可賺 $V_1 - p' > 0$。兩種情況都有人想偏離。
3. **得標者是 Builder 1。** 若得標者 $j \ne 1$，因為他不會出超過自己的價值，$p \le V_j \le V_2$，配合第 2 點得 $p = V_2$。此時 Builder 1 也出 $p$ 就能（靠同價規則）得標並賺 $V_1 - V_2 > 0$，矛盾。
4. **$p \le p^*$。** 其他人的出價都不超過自己的價值，所以都 $\le V_2$。若 Builder 1 出的 $p > \max(V_2, L)$，他把出價降到 $p^*$ 仍然得標，而且賺更多，矛盾。

合起來 $p = p^*$。均衡確實存在：$b_1 = p^*$、其餘 $b_j = V_j$。Builder 1 再降價就會輸給 Builder 2 或低於 $L$；其他人要贏就得出到 $p^* \ge V_j$ 以上，沒有利潤。$\blacksquare$

**數值核對.** 我們把出價限制在 0.05 的格點上，暴力列舉所有均衡。$(V_1,V_2,V_3,L) = (1, 0.7, 0.4, 0.2)$ 的均衡得標價是 $\{0.65, 0.70\}$；$(1, 0.3, 0.1, 0.5)$ 是 $\{0.50\}$；只有一個 Builder 且 $L = 0.25$ 時是 $\{0.25\}$。都落在 $\max(V_2, L)$ 的一個格點以內（`results/model_check.json` 的 `first_price_bruteforce`）。

**為什麼這個結果在 MEV-Boost 特別合理.** 命題 3 假設彼此知道對方的價值，看起來很強；但 MEV-Boost 的出價是**公開、可以一直加價**的（每個區塊的拍賣中 Builder 會送出幾百到上千筆出價），實際上更像公開喊價的英式拍賣。英式拍賣中，每個人最多喊到自己的價值，第二名在 $V_2$ 退出，得標價同樣是 $V_2$，而且不需要知道彼此的價值。所以 $s^* \approx \max(V_2, L)$ 不依賴完全資訊的假設。

### 1.5 從競爭退回最後通牒

把命題 1–3 排在一起：

| 情境 | 均衡得標價 $s^*$ | Proposer 分潤比例 $\sigma^*$ |
|---|---|---|
| 一個 Builder、沒有外部選項 | $0$ | $0$ |
| 一個 Builder、有外部選項 $L$ | $L$ | $L / V_1$ |
| 多個 Builder、有外部選項 $L$ | $\max(V_2, L)$ | $\max(V_2, L)/V_1$ |
| 兩個以上 Builder 價值相同 | $V_1$ | $1$ |

**分潤由「第二名有多強」決定，不是由 Builder 有幾家決定。** 只要 $V_2$ 貼近 $V_1$，Proposer 就幾乎全拿；$V_2$ 掉下去，Builder 1 的利潤 $V_1 - \max(V_2, L)$ 就變大；當 $V_2 \le L$，競爭完全失效，回到命題 2 的最後通牒。

Builder 家數仍然有間接影響，因為家數越多，第二名越可能貼近第一名：

**命題 4.** 若 $V_1,\dots,V_n$ 獨立且都服從 $[0, \bar V]$ 上的均勻分布，$L = 0$，則 $E[\sigma^*] = E[V_{(2)}/V_{(1)}] = \dfrac{n-1}{n}$。

*證明.* 給定最大值為 $m$，其餘 $n-1$ 個值獨立均勻分布在 $[0, m]$，它們的最大值除以 $m$ 服從 $\mathrm{Beta}(n-1, 1)$，期望值為 $(n-1)/n$，與 $m$ 無關。$\blacksquare$

模擬（每個 $n$ 做 20 萬次）與公式吻合：$n = 2, 5, 20$ 時分別為 0.500、0.800、0.950。但若價值是厚尾分布（對數常態，$\sigma=1$），$n = 20$ 時期望分潤只有 0.676：**偶爾出現的大額 MEV 會讓某一家 Builder 遠遠領先，即使對手很多，那個區塊仍接近最後通牒**（`results/model_check.json` 的 `share_vs_n`）。

![分潤比例與 Builder 家數](https://raw.githubusercontent.com/toolmenj/MEV-Sharing-Analysis-from-the-Perspective-of-the-Ultimatum-Game/main/report/figures/model_share_vs_n.png)

![分潤比例與第二名強度](https://raw.githubusercontent.com/toolmenj/MEV-Sharing-Analysis-from-the-Perspective-of-the-Ultimatum-Game/main/report/figures/model_share_vs_gap.png)

### 1.6 Searcher → Builder 這一層

結構相同，只是角色往上移一層：Searcher 是提議者，Builder 是回應者，「外部選項」是 Builder 不收這個 bundle 時該位置原本能賺的手續費，「競爭」是多個 Searcher 搶同一個套利機會。同一個機會被多個 Searcher 發現時，命題 3 預測 Searcher 幾乎把全部利潤出給 Builder；獨家機會則接近最後通牒。把兩層串起來（Builder 的 $V_i$ 本身取決於 Searcher 付多少）超出本專題範圍，列為未來工作。

### 1.7 可以拿資料檢驗的預測

- **預測一（競爭定價）**：得標價應該貼近「對手最高出價」，兩者比值接近 1。
- **預測二（分潤高低取決於對手強度）**：Proposer 分潤比例隨「對手最高出價 ÷ 區塊價值」上升；整體而言分潤應遠高於最後通牒實驗的四到五成。
- **預測三（外部選項很少是決定因素）**：只有在 $L > V_2$ 的區塊，$L$ 才決定價格。
- **預測四（公平偏好，見第二部分）**：若公平偏好有作用，低分潤的出價應該被拒絕；若沒有作用，只要高於 $L$ 就會被接受。

---

## 第二部分　公平偏好與模型統整

### 2.1 Fehr–Schmidt 公平偏好

Fehr & Schmidt (1999) 假設人除了自己的報酬，還討厭「不平等」。兩人情況下，自己拿 $x$、對方拿 $y$ 時效用為
$$
U(x, y) = x - \alpha \max(y - x,\ 0) - \beta \max(x - y,\ 0),
$$
其中 $\alpha \ge 0$ 是「吃虧時的不舒服」（嫉妒），$\beta \in [0, 1)$ 是「佔便宜時的不舒服」（愧疚），且 $\beta \le \alpha$。

**命題 5（回應者的公平門檻）.** 沒有外部選項時，回應者接受 $s$ 若且唯若
$$
s \ \ge\ \underline{s}(\alpha) = \frac{\alpha}{1 + 2\alpha}\, V .
$$

*證明.* 接受時回應者得 $s$、提議者得 $V - s$；拒絕時雙方都是 0，效用 0。
若 $s < V/2$（回應者吃虧）：$U_R = s - \alpha(V - 2s) \ge 0 \iff s \ge \alpha V/(1+2\alpha)$。
若 $s \ge V/2$（回應者佔便宜）：$U_R = s - \beta(2s - V)$ 是 $s$ 的線性函數，在 $s = V/2$ 時為 $V/2 > 0$，在 $s = V$ 時為 $(1-\beta)V > 0$，所以一定接受。$\blacksquare$

門檻隨 $\alpha$ 遞增，但永遠低於 $V/2$：$\alpha = 0.5, 1, 4$ 時分別是 $0.25V$、$0.333V$、$0.444V$。這解釋了實驗中「低於兩成常被拒絕」。

![公平門檻](https://raw.githubusercontent.com/toolmenj/MEV-Sharing-Analysis-from-the-Perspective-of-the-Ultimatum-Game/main/report/figures/model_fs_threshold.png)

**命題 6（提議者的最適出價）.** 提議者的愧疚參數為 $\beta_P$、知道回應者的 $\alpha$ 時：若 $\beta_P > 1/2$，出 $s^* = V/2$；若 $\beta_P < 1/2$，出 $s^* = \underline{s}(\alpha)$。

*證明.* 在 $s \le V/2$ 的範圍，$U_P = (V - s) - \beta_P (V - 2s)$，對 $s$ 微分得 $2\beta_P - 1$。$\beta_P > 1/2$ 時效用隨 $s$ 遞增，一路加到 $V/2$（再往上換成自己吃虧，效用下降）；$\beta_P < 1/2$ 時越少越好，出到回應者剛好接受的門檻。$\blacksquare$

**不知道對方 $\alpha$ 時.** 用 Fehr & Schmidt (1999) 表 III 的偏好分布（$\alpha \in \{0, 0.5, 1, 4\}$ 的比例為 30%、30%、30%、10%；$\beta \in \{0, 0.25, 0.6\}$ 的比例為 30%、30%、40%），提議者在各門檻值中挑期望效用最大的出價：

| 提議者的 $\beta$ | 最適出價 | 被接受的機率 |
|---|---|---|
| 0（完全自利） | $V/3$ | 90% |
| 0.25 | $4V/9$ | 100% |
| 0.6 | $V/2$ | 100% |

母體平均出價是 $0.433V$、接受率 97%（`results/model_check.json` 的 `fs_proposer_optimal_offer`、`fs_population_prediction`）。**即使是完全自利的提議者，只要怕被拒絕，也會出到三成以上**——這與實驗觀察到的四到五成一致。

### 2.2 公平偏好加上外部選項

**命題 7.** 回應者拒絕後可得 $L$（提議者得 0）。公平門檻為
$$
\underline{s}(\alpha, \beta, L) = \frac{\alpha V + (1 - \beta) L}{1 + 2\alpha}\qquad(\text{當此值} \le V/2).
$$

*證明.* 拒絕時報酬為（回應者 $L$，提議者 0），回應者佔便宜，效用為 $L - \beta L$。接受且 $s < V/2$ 時效用為 $s - \alpha(V - 2s)$。令後者 $\ge$ 前者即得。$\blacksquare$

兩個極端都對得上：$\alpha = \beta = 0$ 時門檻是 $L$（命題 2）；$L = 0$ 時是 $\alpha V/(1+2\alpha)$（命題 5）。數值解與公式在五組參數下相符（`results/model_check.json` 的 `fs_threshold_with_outside_option`）。

### 2.3 公平偏好遇到競爭：誰說了算？

假設 Proposer 有公平偏好，並在「最高出價」與「自己建塊」之間選擇。Builder 1 要得標，出價必須同時 (a) 贏過 Builder 2、(b) 高過 Proposer 的公平門檻。

**命題 8.** 多個 Builder 競爭、Proposer 有公平偏好時，均衡得標價為
$$
s^* = \max\!\big(V_2,\ \underline{s}(\alpha,\beta,L)\big).
$$
特別地，只要 $V_2 \ge V_1/2$，公平偏好對結果**完全沒有影響**，分潤與命題 3 相同。

*證明.* 與命題 3 相同，只是把 Proposer 的接受底線從 $L$ 換成 $\underline{s}$。由命題 7，$\underline{s} \le V_1/2$，所以 $V_2 \ge V_1/2$ 時 $\max(V_2, \underline{s}) = V_2$。$\blacksquare$

這與 Fehr & Schmidt (1999) 對「提議者競爭的市場賽局」的結論一致，也與 Roth et al. (1991) 的實驗一致：只要提議者之間有競爭，回應者就幾乎拿走全部，不論參與者多在乎公平。

**公平門檻真的發揮作用的機率**（Builder 價值為獨立均勻分布，$L=0$，模擬 20 萬次；`results/model_check.json` 的 `prob_fairness_threshold_binds_uniform`）：

| Builder 家數 | $\alpha=0.5$ | $\alpha=1$ | $\alpha=4$ |
|---|---|---|---|
| 1 | 100% | 100% | 100% |
| 2 | 25.0% | 33.3% | 44.5% |
| 3 | 6.4% | 11.2% | 19.8% |
| 5 | 0.4% | 1.2% | 4.0% |
| 10 | 0.0% | 0.0% | 0.1% |

五家以上 Builder 競爭時，就算 Proposer 極度在乎公平（$\alpha = 4$），公平門檻也只在 4% 的情況下有作用。

### 2.4 四種情境總表

| | 沒有公平偏好 | 有公平偏好（$\alpha > 0$） |
|---|---|---|
| **一個 Builder，$L=0$** | $s^* = 0$（命題 1） | $s^* = \dfrac{\alpha}{1+2\alpha}V$（命題 5、6） |
| **一個 Builder，有 $L$** | $s^* = L$（命題 2） | $s^* = \dfrac{\alpha V + (1-\beta)L}{1+2\alpha}$（命題 7） |
| **多個 Builder，有 $L$** | $s^* = \max(V_2, L)$（命題 3） | $s^* = \max(V_2, \underline{s})$（命題 8） |

三股力量把 Proposer 的分潤往上推：**競爭**（$V_2$）、**外部選項**（$L$）、**公平偏好**（$\alpha$）。均衡價格是三者中最強的那個。在 Builder 之間競爭激烈的市場，$V_2$ 遠大於另外兩個，所以：

- 鏈上的分潤應該**遠高於**實驗室的四到五成——不是因為 Builder 比較公平，而是因為他們在互相競價；
- 公平偏好在鏈上**觀察不到**也不需要存在：MEV-Boost 軟體本來就機械式地選最高出價。唯一接近「門檻」的東西是驗證者可以設定的最低出價（min-bid），但那是用外部選項 $L$ 在比，不是用公平在比；
- 一旦某個區塊只有一家 Builder 有能力拿到那筆價值（$V_2 \ll V_1$），結果就退回最後通牒，而這時鏈上沒有公平偏好可以保護 Proposer。

---

## 第三部分　鏈上資料實證

### 3.1 資料

全部來自公開來源，程式在 `analysis/`，可重跑。

| 資料 | 來源 | 範圍 | 筆數 |
|---|---|---|---|
| 被 Proposer 採用的區塊 | 7 個 MEV-Boost relay 的 `proposer_payload_delivered` | 2026-11-04 07:24 ～ 11-18 07:23（UTC），共 100,800 個 slot（每個 slot 12 秒，共 14 天） | 92,587 個區塊有交付紀錄（占 slot 的 91.9%） |
| 每個區塊的全部出價 | 同 7 個 relay 的 `builder_blocks_received` | 從上面隨機抽 1,000 個區塊 | 每個區塊中位數 5,418 筆出價 |
| 區塊內容與餘額 | 公開以太坊節點（歷史餘額查詢） | 同 1,000 個區塊 | 1,000 個，區塊雜湊全部與 relay 紀錄相符 |
| 疑似 Proposer 自己建塊的區塊 | 同上 | 同期間隨機抽 3,000 個區塊 | 225 個沒有任何 relay 交付紀錄 |

7 個 relay 為 ultrasound、Titan、Aestus、bloXroute（regulated）、Flashbots、Agnostic、ETHGas；bloXroute（max-profit）與 Manifold 連不上，未納入。

**怎麼量三個關鍵變數：**

- **得標價 $s$**：relay 申報、Builder 付給 Proposer 的金額。
- **對手最高出價（$V_2$ 的代理）**：在「得標那筆出價送達的當下」，其他 Builder 在 Proposer 有連線的 relay 上仍有效的最高出價。兩個細節：(1) Builder 的新出價會取代舊出價、可以改低，所以每個 Builder 只算最後一筆；(2) 同一家 Builder 有多把金鑰，我們用區塊的手續費收款位址把 79 把得標金鑰歸成 26 家。
- **區塊價值 $V$（$V_1$ 的代理）**：Builder 收款位址在該區塊前後的餘額變化，加回付給 Proposer 的金額。也就是「流進 Builder 手上的全部手續費與小費」。

### 3.2 市場概況：Builder 高度集中

![Builder 市占](https://raw.githubusercontent.com/toolmenj/MEV-Sharing-Analysis-from-the-Perspective-of-the-Ultimatum-Game/main/report/figures/emp_builder_share.png)

14 天內得標區塊的市占：Titan 53.0%、Quasar 18.4%、BuilderNet 12.7%、Eureka 7.6%、bombora 3.3%。前三家合計 84.1%，HHI 為 0.338（一般把 0.25 以上視為高度集中）。資料完整的 13 天中，每日 HHI 都在 0.32–0.36 之間，很穩定。

但「得標集中」不等於「沒有競爭」：抽樣的 1,000 個區塊中，每個區塊有出價的 Builder 中位數是 21 家（最少 6 家、最多 34 家）。這正是第一部分的重點——要看的是第二名有多強，而不是家數。

得標價中位數 0.0076 ETH、平均 0.0271 ETH，平均遠大於中位數，表示價值分布是厚尾的。

![每日集中度與得標價](https://raw.githubusercontent.com/toolmenj/MEV-Sharing-Analysis-from-the-Perspective-of-the-Ultimatum-Game/main/report/figures/emp_daily.png)

### 3.3 預測一：得標價貼近對手的最高出價 —— 成立

在找得到得標出價時間的 697 個區塊中，計算「對手最高有效出價 ÷ 得標價」：

| | 數值 |
|---|---|
| 中位數 | 0.9997 |
| 第 25 ～ 75 百分位 | 0.985 ～ 1.003 |
| 差距在 1% 以內的區塊 | 51.2% |
| 差距在 5% 以內 | 73.3% |
| 差距在 10% 以內 | 82.6% |
| 對手不到得標價九成（得標者明顯領先） | 6.6% |
| 對手不到得標價五成（接近最後通牒） | 0.4% |

對數迴歸 $\log(\text{得標價}) = a + b \log(\text{對手最高出價})$ 的斜率為 0.960（標準誤 0.016），$R^2 = 0.90$。模型預測斜率為 1。

![對手出價與得標價的比值](https://raw.githubusercontent.com/toolmenj/MEV-Sharing-Analysis-from-the-Perspective-of-the-Ultimatum-Game/main/report/figures/emp_rival_ratio_hist.png)

（比值大於 1.2 的區塊都併入最右邊那一格。）

![得標價對對手最高出價](https://raw.githubusercontent.com/toolmenj/MEV-Sharing-Analysis-from-the-Perspective-of-the-Ultimatum-Game/main/report/figures/emp_win_vs_rival.png)

**得標價幾乎就是「第二名的 Builder 願意出的價」**，符合命題 3 的 $s^* = \max(V_2, L)$。真正接近最後通牒（對手不到五成）的區塊只有 0.4%。

**資料限制與穩健性.** 有 19.8% 的區塊算出來對手比得標價還高 1% 以上，這在單一拍賣裡不該發生。原因是資料不完整：Titan 與 Aestus 兩個 relay 每個區塊最多只回傳 500 筆出價，清單被截斷；另外各 relay 的回應有時間差，Proposer 不一定拿到每個 relay 的最新出價。為此我們另外只用**出價清單完整的單一 relay**（bloXroute、Flashbots、Agnostic）在同一個 relay 內比較，共 347 個區塊：中位數 0.993，67.4% 在 5% 以內，對手高出 1% 以上的比例降到 10.1%，對手不到九成的占 14.7%。結論不變，但得標者的領先幅度比主要估計略大。

### 3.4 預測二：分潤比例由對手強度決定 —— 部分成立，而且 Builder 留下的比想像中多

可以算分潤比例的有 855 個區塊（另外 145 個區塊找不到付款交易，推測是用合約內部轉帳付款，量不到，已排除）。

![Proposer 分潤比例分布](https://raw.githubusercontent.com/toolmenj/MEV-Sharing-Analysis-from-the-Perspective-of-the-Ultimatum-Game/main/report/figures/emp_share_hist.png)

| Proposer 分潤比例（得標價 ÷ 區塊價值） | 數值 |
|---|---|
| 中位數 | 64.2% |
| 平均 | 65.2% |
| 第 5 ～ 95 百分位 | 32.9% ～ 99.5% |
| 加總（所有得標價 ÷ 所有區塊價值） | 63.3% |
| 低於 50% 的區塊 | 20.9% |
| 低於 20% 的區塊 | 2.1% |
| 高於 100%（Builder 倒貼） | 4.3% |

**解讀：**

1. 分潤中位數 64%，明顯高於最後通牒實驗的四到五成，但離「完全競爭 = 100%」還很遠。Builder 平均留下三成多。
2. 這與預測一並不矛盾：價格確實貼著第二名的出價，但**第一名的區塊價值比第二名願意出的價高出一截**。用模型的話說，$V_2/V_1$ 大約是六成多，而不是接近 1。合理的解釋是得標 Builder 有對手拿不到的獨家訂單流。
3. 不同 Builder 差很多：

| 得標 Builder | 區塊數 | 分潤比例中位數 |
|---|---|---|
| Titan（市占第 1） | 435 | 57.8% |
| BuilderNet | 126 | 61.9% |
| Eureka | 50 | 65.9% |
| Quasar（市占第 2） | 171 | 76.7% |
| bombora | 29 | 90.1% |
| Builder+ | 27 | 108.2%（倒貼搶市占） |

市占最大的 Titan 留下最多；小 Builder 幾乎全數交出，甚至倒貼。

**迴歸**（應變數：分潤比例；OLS，異質變異穩健標準誤；n = 700）：

| 解釋變數 | (1) | (2) |
|---|---|---|
| 對手最高出價 ÷ 區塊價值 | **0.562**（0.050） | — |
| 得標者是前兩大 Builder | **−0.060**（0.015） | **−0.106**（0.018） |
| log（區塊價值） | **−0.026**（0.009） | **−0.064**（0.012） |
| log（出價的 Builder 家數） | 0.037（0.036） | 0.051（0.047） |
| 該小時的 HHI | 0.004（0.090） | 0.076（0.116） |
| $R^2$ | 0.55 | 0.13 |

括號內為標準誤，粗體為 1% 水準下顯著。

- **對手越強，Proposer 分得越多**（係數 0.56）：符合預測二的方向。係數小於 1，表示對手的出價不是 $V_2$ 的完美代理（對手也不會把自己的價值全部出完）。
- **家數與 HHI 都不顯著**：呼應命題 3——決定分潤的是第二名的強度，不是市場上有幾家或集中度指標。（HHI 在 14 天內幾乎沒有變化，也使它難以被檢定。）
- **前兩大 Builder 得標時，Proposer 少拿 6～11 個百分點**；**區塊價值越大，Proposer 分潤越低**。後者正是命題 4 後面提到的厚尾效果：大額 MEV 出現時，拿到它的 Builder 領先幅度變大，那個區塊就更接近最後通牒。

![分潤比例對對手強度](https://raw.githubusercontent.com/toolmenj/MEV-Sharing-Analysis-from-the-Perspective-of-the-Ultimatum-Game/main/report/figures/emp_share_vs_rival.png)

**量測上的重要限制.** 我們量的「Builder 留下的部分」是毛額。Builder 事後會把一部分退給提供訂單流的人（退款通常不在同一個區塊內），這部分我們量不到，所以 Builder 的真實利潤比圖上看到的低，三成多是上限而不是利潤率。

### 3.5 預測三：外部選項很少是決定因素 —— 成立，但對 $L$ 的假設敏感

$L$ 無法直接觀察。我們用「沒有任何 relay 交付紀錄的區塊」當作 Proposer 自己建塊的代理：隨機抽的 3,000 個區塊中有 225 個（7.5%），其價值（收款位址餘額變化）中位數為 0.0030 ETH（第 25 ～ 75 百分位 0.0022 ～ 0.0045）。同期間 MEV-Boost 得標價中位數是 0.0076 ETH，約為自己建塊的 2.5 倍。

以 $L = 0.0030$ ETH 計，對手最高出價低於 $L$ 的區塊只有 3.7%；全部 92,587 個得標價中低於 $L$ 的占 3.3%。也就是說**超過九成五的區塊是競爭在定價，不是外部選項**。

敏感度分析（$L$ 設為固定值時，$L$ 高於對手最高出價的區塊比例）：

| 假設的 $L$（ETH） | 0.001 | 0.002 | 0.005 | 0.01 | 0.02 |
|---|---|---|---|---|---|
| $L$ 才是決定因素的區塊 | 0% | 0% | 21.7% | 62.7% | 86.7% |

結論對 $L$ 的假設很敏感：$L$ 若是 0.005 而非 0.003，就有兩成的區塊由外部選項定價。實際上 $L$ 會隨每個區塊當時的鏈上擁擠程度變動，用單一數值只是粗估；而且未納入的兩個 relay 可能讓部分 Builder 區塊被誤認為自己建塊的區塊。

### 3.6 預測四：鏈上看不到公平偏好

- 分潤低於 20% 的出價在實驗室裡常被拒絕，但鏈上這類區塊（占 2.1%）照樣被 Proposer 採用；低於 50% 的占 20.9%，也都被採用。
- 分潤高低可以由「對手出多少」和「誰得標」解釋（上面的迴歸），不需要公平偏好。
- 機制上，MEV-Boost 軟體本來就是自動選最高出價，Proposer 沒有機會表達「這個分法不公平」。

這符合命題 8：只要第二名夠強，公平偏好就不會影響結果。但要注意，分潤中位數 64% 落在「看起來還算公平」的範圍，**單看分潤分布無法排除公平偏好**；我們是靠預測一（價格貼著對手出價）和不同 Builder 之間的差異，才能說這是競爭的結果。

### 3.7 小結

| 預測 | 結果 |
|---|---|
| 一、得標價 ≈ 對手最高出價 | 成立：比值中位數 0.9997，73% 的區塊差距在 5% 以內 |
| 二、分潤隨對手強度上升 | 方向成立（係數 0.56）；但分潤中位數只有 64%，前兩大 Builder 留下更多 |
| 三、外部選項很少決定價格 | 以代理值計只有 3.7% 的區塊；但對 $L$ 的假設敏感 |
| 四、鏈上沒有公平偏好的痕跡 | 低分潤區塊照樣被採用；分潤可由競爭解釋 |

---

## 第四部分　MEV 來源與 Builder 競爭

第三部分發現：得標價貼著第二名的出價，但 Proposer 只拿到區塊價值的 64%，第一名 Builder 留下三成多。依命題 3，第一名的利潤是 $V_1 - \max(V_2, L)$，所以問題是：**第一名和第二名之間的差距，是從哪裡來的？** 這一部分把 10,000 個區塊的交易逐筆分類，檢驗差距是不是來自 MEV。

### 4.1 假設：公開型 MEV 與獨家型 MEV

區塊價值 $V_i$ 是 Builder $i$ 塞進區塊的所有交易付給它的錢。一筆 MEV 會不會拉開 $V_1$ 與 $V_2$，取決於它是不是每家 Builder 都拿得到：

| | 公開型（原子套利、三明治、清算、意圖結算） | 獨家型（疑似 CEX-DEX 套利、與 Builder 同一家的 Searcher） |
|---|---|---|
| 誰拿得到 | Searcher 把同一筆交易送給多家 Builder | 只送給特定 Builder |
| 對 $V_1$、$V_2$ 的影響 | 兩家都加上同一筆，差距不變 | 只有第一名加，差距變大 |
| 命題 3 的預測 | 接近完全競爭，Proposer 分得多 | 退回最後通牒，Proposer 分得少 |

**預測：區塊價值主要來自獨家型 MEV 的區塊，「對手最高出價 ÷ 區塊價值」較低、Proposer 分潤較低；主要來自公開型 MEV 的區塊則較高。**

### 4.2 資料與分類方法

**資料.** 5.1 節的 10,000 個抽樣區塊（2026-11-04 ～ 11-18），從公開以太坊節點抓每個區塊的交易、交易收據（含事件紀錄）與內部呼叫追蹤（`analysis/50_fetch_block_txs.py`），共 2,929,645 筆交易；扣掉 Builder 自己發的付款與退款交易（17,806 筆）後，分類 2,911,839 筆。

**每筆交易量三件事**（`analysis/mev_txlib.py`）：
1. **付給 Builder 的錢**：優先費（實付 gas 價減 base fee，乘上 gas 用量）加上直接轉給 Builder 位址的 ETH。
2. **每個位址的資產淨變化**：由代幣轉帳事件與內部呼叫的 ETH 轉帳算出；ETH 與 WETH 視為同一種資產。
3. **交易池**：在這筆交易中「一種資產淨增加、另一種淨減少」的位址。這樣不需要協議清單，Uniswap、Curve、Balancer 等都會被認出來。

**分類規則**（`analysis/mev_classify.py`，一筆交易只屬於一類，依序判斷）：

| 類別 | 規則 |
|---|---|
| 三明治 | 同一個操作者在同一個交易池，前後兩筆方向相反，中間夾著別人同方向的兌換 |
| 清算 | 有 Aave／Spark、Compound、Morpho、Euler、Liquity、Maker 的清算事件 |
| 意圖結算 | 交易送進 CoW Protocol 或 UniswapX 的結算合約 |
| 原子套利 | 碰到兩個以上交易池，且交易池合計每種資產都只出不進（繞一圈賺到錢） |
| 疑似 CEX-DEX 套利 | 私有合約（被少於 10 個位址呼叫）只做單向兌換，且出現在 1% 以上的區塊；另一邊在中心化交易所，鏈上看不到，所以只能標「疑似」 |
| 其他 | 以上皆非，主要是一般使用者的交易 |

**對帳.** 逐筆加總的 Builder 收入除以第三部分量到的區塊價值，中位數 1.0015（8,629 個區塊，`results/ext_mev_types.json:7-18`）。理論上應略大於 1（加總裡還沒扣 Builder 的退款與自己的 gas），表示錢的流向抓對了。

**人工核對（尚未完成）.** 程式每類隨機抽出 5 筆，附 Etherscan 連結在 `results/ext_mev_types.json:517` 的 `spot_check`，供人工核對；我們**還沒有**逐筆核對這些交易。

### 4.3 Builder 的收入從哪裡來

| 來源 | 交易數 | 付給 Builder（ETH） | 占 Builder 全部收入 |
|---|---|---|---|
| 一般交易手續費（其他） | 2,847,612 | 291.5 | 67.3% |
| 清算 | 73 | 79.4 | 18.3% |
| 原子套利 | 32,739 | 43.9 | 10.1% |
| 三明治 | 2,544（1,272 組） | 11.4 | 2.6% |
| 疑似 CEX-DEX | 24,020 | 6.5 | 1.5% |
| 意圖結算 | 4,851 | 0.4 | 0.1% |

出處：`results/ext_mev_types.json:20-63`。

- **MEV 合計約占 Builder 收入的三分之一，三分之二是一般手續費。** 「其他」裡可能還有我們的規則沒抓到的 MEV，所以 MEV 的實際比例可能更高。
- 清算很不穩：最大的一筆就占清算收入的 54%（`results/ext_mev_types.json:72-78`），換一批區塊可能差很多。
- 被三明治夾到的使用者交易有 1,303 筆（`results/ext_mev_types.json:64`），約每 8 個區塊一筆。

### 4.4 檢驗：預測不成立

依「哪一類 MEV 付給 Builder 的錢最多，且 MEV 占區塊收入一半以上」把區塊分組（MEV 不到一半的歸「一般手續費為主」）：

| 區塊價值主要來自 | 區塊數 | 對手最高出價 ÷ 區塊價值（中位數） | Proposer 分潤（中位數） |
|---|---|---|---|
| 一般手續費 | 8,315 | 0.65 | 63.6% |
| 公開型 MEV | 264 | 0.81 | 78.8% |
| 　其中：原子套利 | 149 | 0.77 | 70.1% |
| 　其中：三明治 | 105 | 0.88 | 88.9% |
| 獨家型（疑似 CEX-DEX） | 50 | 0.87 | 83.8% |

出處：`results/ext_mev_types.json:111-329`。「對手最高出價」只有能比對到得標出價的區塊才有，所以該欄的區塊數較少（例如一般手續費為主的是 6,719 個）。

**這張表要小心讀**（`results/ext_mev_checks.json`）：
- MEV 為主的區塊合計只有 314 個，占 8,629 個區塊的 3.6%（`:2-4`）。
- 不同組別得標的 Builder 不一樣。三明治為主的 105 個區塊中，有 50% 是 Builder+ 與 bobTheBuilder 得標（`:62-68`），這兩家常常付得比區塊價值還多（分潤中位數 108% 與 97%，`:123-169`）。拿掉這兩家，三明治為主的分潤中位數從 88.9% 降到 78.2%（`:96-122`）。
- 用金額加總（總得標價 ÷ 總區塊價值）算，原子套利為主的區塊 Proposer 只拿 40%，一般手續費為主的是 62%（`:859-865`）：少數金額很大的原子套利區塊，Builder 留下很多。

所以比較時要固定 Builder。下表只看 Titan 得標的區塊（中位數；`:274-299`、`:607-632`、`:785-810`）：

| 區塊價值主要來自 | 區塊數 | Proposer 分潤 | 區塊價值（ETH） | Builder 留下（ETH） |
|---|---|---|---|---|
| 一般手續費 | 4,385 | 57.4% | 0.0144 | 0.0060 |
| 原子套利 | 66 | 64.4% | 0.0428 | 0.0139 |
| 三明治 | 31 | 75.7% | 0.0351 | 0.0083 |
| 疑似 CEX-DEX | 24 | 81.7% | 0.0345 | 0.0079 |

- 同一家 Builder 內比較，MEV 為主的區塊 Proposer 分得仍然比較多。
- 三明治、疑似 CEX-DEX 為主的區塊，價值約是一般區塊的 2.4 倍，Builder 留下的只多三到四成。拿中位數相減粗估，多出來的區塊價值約九成付給了 Proposer（三明治：(0.0083−0.0060) ÷ (0.0351−0.0144) ≈ 11% 被 Builder 留下）。這是中位數相減的粗估，不是逐區塊算出來的。
- **例外是原子套利**：Titan 在原子套利為主的區塊留下 0.0139 ETH，是一般區塊的兩倍多。
- 三明治 31 個、疑似 CEX-DEX 24 個，樣本很小。

![只看 Titan 得標的區塊：Proposer 分潤與 Builder 留下的金額](https://raw.githubusercontent.com/toolmenj/MEV-Sharing-Analysis-from-the-Perspective-of-the-Ultimatum-Game/main/report/figures/ext_mev_titan_by_type.png)

左圖是 Proposer 分潤的分布（箱形圖，標示中位數），右圖是每個區塊的區塊價值與 Builder 留下金額的中位數（`analysis/53_part4_titan_fig.py`）。

![各類 MEV 為主的區塊的 Proposer 分潤](https://raw.githubusercontent.com/toolmenj/MEV-Sharing-Analysis-from-the-Perspective-of-the-Ultimatum-Game/main/report/figures/ext_mev_share_by_type.png)

迴歸（分潤比例對各類 MEV 占區塊收入的比例，基準是一般手續費；6,976 個區塊，與第三部分相同的樣本與穩健標準誤，`results/ext_mev_types.json:371-421`。另外加入 Builder 固定效果、8,623 個區塊的版本，三明治、疑似 CEX-DEX、原子套利占比的係數仍為正（+0.23、+0.27、+0.09），`results/ext_mev_checks.json:939-960`）：

| 係數 | 估計值 | p 值 |
|---|---|---|
| 三明治占比 | +0.19 | < 0.001 |
| 疑似 CEX-DEX 占比 | +0.15 | < 0.001 |
| 原子套利占比 | +0.10 | < 0.001 |
| 清算占比 | +0.26 | 0.003 |
| 對手最高出價 ÷ 區塊價值 | +0.50 | < 0.001 |
| 得標者是前兩大 | −0.06 | < 0.001 |
| R² | 0.56 | |

**結果和預測相反：**
- 不論公開型或獨家型，**MEV 為主的區塊，第二名都比較接近第一名，Proposer 分得比較多**；同一家 Builder（Titan）內比較也一樣。例外是原子套利：金額大的區塊 Builder 留下很多。
- 即使控制了對手出價（係數 +0.50，與 5.1 節的 +0.52 一致），MEV 占比仍與較高的分潤相關。
- 「獨家型」也沒有那麼獨家：疑似 CEX-DEX 付給 Builder 的錢有 58.5% 出現在 Titan 得標的區塊，和 Titan 的得標市占 52.3% 差不多（`results/ext_mev_types.json:422-471`）。

**解讀.** MEV 機會大多會被送給好幾家 Builder，所以 MEV 越多的區塊，第二名的出價也跟著越高，多出來的錢大部分付給了 Proposer，正是命題 3 說的「競爭定價」。**三明治、疑似 CEX-DEX 這類 MEV 沒有讓第一名拉開差距；原子套利是例外。**

### 4.5 差距從哪裡來：兩條線索（無法下定論）

先看差距在誰身上：每個區塊 Builder 留下的錢（中位數），Titan 0.0060 ETH、BuilderNet 0.0061 ETH，Quasar 只有 0.0019 ETH（`results/ext_mev_checks.json:402-448`）。差距集中在最大的幾家 Builder。原因我們的資料無法判斷，以下兩條線索都只是推測。

**線索一：一般手續費為主的區塊差距最大.** 這些區塊的對手出價只有區塊價值的 0.65，比 MEV 為主的區塊低得多。若一般使用者的交易每家 Builder 都拿得到，第二名應該很接近第一名。我們推測，很多錢包與交易機器人會把使用者的交易**私下只送給特定 Builder**（私有訂單流），這才是第一名的優勢來源。這與 Gupta et al. (2023) 的論點一致。我們沒有交易池資料，無法直接證明哪些交易是私下送的，所以這是推測。

**線索二：各家 Builder 拿到的 MEV 很不一樣**（`results/ext_mev_types.json:422-471`）：

| Builder | 得標市占 | 原子套利收入的占比 | 三明治收入的占比 |
|---|---|---|---|
| Titan | 52.3% | 39.9% | 42.1% |
| Quasar | 19.6% | 5.2% | 1.4% |
| BuilderNet | 14.4% | 14.3% | 12.5% |
| Eureka | 5.4% | 29.3% | 0.5% |
| Builder+（btcs） | 3.1% | 8.2% | 25.5% |
| bobTheBuilder | 0.7% | 1.6% | 17.7% |

- **Quasar 贏了近兩成的區塊，但幾乎沒有 MEV**，它的優勢顯然不在 MEV，符合線索一。
- **三明治集中在兩家小 Builder**：Builder+ 與 bobTheBuilder 合計市占不到 4%，卻占三明治收入的 43%。推測它們與三明治 Searcher 有固定合作或是同一家。這是 Builder 這一層的「雙重身分」；Proposer 仍然只看得到出價，所以第一部分「Proposer 與交易內容無關」的前提不受影響。

### 4.6 Searcher → Builder：Searcher 把利潤的幾成付給 Builder

1.6 節預測：同一個機會有很多 Searcher 在搶時，Searcher 會把幾乎全部利潤付給 Builder；獨家機會則接近最後通牒。我們用「交易池合計流出的資產」量 Searcher 付錢之前的毛利，只算毛利全部是 ETH 的交易（`results/ext_mev_types.json:472-516`）：

| 種類 | 可算的筆數 | 付給 Builder ÷ 毛利（中位數） | 第 25 ～ 75 百分位 | 加總 |
|---|---|---|---|---|
| 三明治 | 236 組（占 1,272 組的 19%） | 85% | 67% ～ 94% | 88% |
| 原子套利 | 16,905 筆（占 52%） | 28% | 9% ～ 58% | 15% |

![Searcher 付給 Builder 的比例](https://raw.githubusercontent.com/toolmenj/MEV-Sharing-Analysis-from-the-Perspective-of-the-Ultimatum-Game/main/report/figures/ext_mev_builder_take.png)

- **三明治接近「競爭時出全部」**：中位數 85%，Searcher 自己只留一成多。
- **原子套利只付 28%**，比預測低很多。做套利的合約很分散（1,189 個，HHI 0.035，`results/ext_mev_types.json:79-110`），所以不是因為 Searcher 少。推測是很多套利機會其實只有少數人看得到（例如跟在私下送來的交易後面的套利，或冷門交易池），每個機會各自接近最後通牒。這是推測。
- 清算只有 7 筆能算，不報告。

### 4.7 小結

| 問題 | 結果 |
|---|---|
| MEV 占 Builder 收入多少？ | 約三分之一；三分之二是一般手續費 |
| MEV 會不會讓第一名拉開差距？ | **大致不會，和預測相反**：只看 Titan，三明治、疑似 CEX-DEX 為主的區塊價值是一般區塊的 2.4 倍，Builder 只多留三到四成，多出來的錢粗估約九成付給 Proposer；例外是原子套利（Builder 留下兩倍多）。MEV 為主的區塊只占 3.6% |
| 差距從哪裡來？ | 集中在 Titan、BuilderNet（每區塊留約 0.006 ETH，Quasar 0.002 ETH）；原因無法判斷，文獻指向私有訂單流，我們沒有交易池資料驗證 |
| Searcher 付給 Builder 幾成？ | 三明治 85%（接近競爭）；原子套利 28%（接近獨家） |

**和模型的關係：** 命題 3 仍然成立：分潤由第二名多強決定。我們原本以為 MEV 會讓第二名變弱，資料顯示大部分 MEV 反而讓第二名變強；讓第二名變弱的原因，我們的資料無法確定。

---


## 第五部分　擴展分析：把模型套到其他 MEV 分潤環節

口頭報告後，教授建議擴大分析範圍：原本只看 Builder → Proposer 一個環節、1,000 個區塊。本部分用四份公開資料，檢驗同一套模型能不能解釋其他 MEV 分潤環節。四份資料都不需要登入或金鑰，程式在 `analysis/10`–`40`，結果在 `results/ext_*.json`。

| 環節 | 提議者 → 回應者 | 資料 | 期間 | 能檢驗什麼 |
|---|---|---|---|---|
| Builder → Proposer（擴大樣本） | Builder → Proposer | 同第三部分，改成全部區塊＋10,000 個出價樣本 | 2026-11-04 ～ 11-18 | 第三部分的結論在大樣本下是否成立；集中度與分潤的關係 |
| Searcher → Builder | Searcher → Builder | Flashbots 公開的 gas 費退款紀錄，132,200 個 bundle | 約 2024 年 7–10 月 | Builder 把 Searcher 付的錢退回幾成 |
| 使用者 → Searcher | Searcher → 使用者 | Flashbots 公開的 MEV-Share 退款紀錄，83,352 筆 | 2023-04 ～ 2026-03 | 使用者拿到多少退款、Searcher 有多集中 |
| 其他鏈：Arbitrum Timeboost | 競標者 → 拍賣方 | Arbitrum 公開的全部出價（含落選者），1,768,048 筆 | 2025-04-17 ～ 2026-09-23 | 命題 3、4：得標價與第二名、競爭人數的關係 |

### 5.1 Builder → Proposer：全部區塊與 10,000 個出價樣本

**做法.** 期間與 relay 和第三部分相同（2026-11-04 ～ 11-18），只把樣本放大：
1. **全部區塊**：92,587 個有交付紀錄的區塊全部抓鏈上資料，用第三部分的方法算每個區塊的 Proposer 分潤比例（`analysis/10_fetch_chain_all.py`、`12_full_share.py`）。
2. **10,000 個出價樣本**：另外隨機抽 10,000 個區塊（亂數種子 20261123，和原本的 1,000 個是分開抽的，可能有重疊），抓下全部出價，重跑第三部分的所有檢驗（`11_fetch_bids_10k.py`，再執行 `MEV_EXT=1 python analysis/04_analyze.py`）。

**結果一：第三部分的數字在十倍、近百倍樣本下幾乎不變.**

| | 第三部分（抽 1,000 個） | 抽 10,000 個 | 全部區塊 |
|---|---|---|---|
| 能比對得標出價的區塊 | 697 | 6,897 | — |
| 對手最高出價 ÷ 得標價，中位數 | 0.9997 | 0.9997 | — |
| 差距在 5% 以內 | 73.3% | 73.1% | — |
| 能算分潤的區塊 | 855 | 8,629 | 79,758 |
| Proposer 分潤比例，中位數 | 64.2% | 64.1% | 64.0% |
| 得標者是前兩大 Builder，中位數 | 61.6% | 62.1% | 62.0% |
| 得標者不是前兩大，中位數 | 70.3% | 70.3% | 69.9% |
| 加總：得標價總和 ÷ 區塊價值總和 | 63.3% | 67.0% | 58.2% |

出處：`results/empirical.json` 與 `results/empirical_10k.json` 第 231、235、240、307、313、356、347、322 行（兩檔行號相同）；`results/ext_full_share.json` 第 12、18、50、40、22 行。

中位數非常穩定；加總的比例會跳動（58%～67%），因為它由少數價值很高的區塊主導，抽到幾個大區塊就會變。所以第三部分以中位數為主的結論不受影響。

**結果二：家數與集中度仍然沒有解釋力——不是樣本太小的問題.** 第三部分的迴歸（分潤比例對「對手最高出價 ÷ 區塊價值」、出價家數、該小時 HHI、得標者是否前兩大、區塊價值）在 10,000 個樣本重跑：

| 係數 | 1,000 個（n = 700） | 10,000 個（n = 6,976） |
|---|---|---|
| 對手最高出價 ÷ 區塊價值 | +0.56（p < 0.001） | +0.52（p < 0.001） |
| log 出價家數 | +0.04（p = 0.31） | 0.00（p = 0.999） |
| 該小時 HHI | +0.00（p = 0.97） | +0.01（p = 0.78） |
| 得標者是前兩大 | −0.06（p < 0.001） | −0.07（p < 0.001） |
| R² | 0.55 | 0.54 |

出處：`results/empirical.json:458-489`、`results/empirical_10k.json:488-519`。

樣本放大十倍後，標準誤縮小約三倍，家數與 HHI 的係數依然是零附近。所以第三部分「家數與 HHI 不顯著」不是因為樣本小而看不出來；決定分潤的確實是第二名的強度與得標者是誰。

**結果三：集中度高的時段，Proposer 分得比較少——但原因是「誰得標」.** 把 14 天切成 336 個小時，每小時算 Builder 集中度（HHI）與分潤比例中位數：

- 兩者呈負相關：Spearman 相關係數 −0.34（p < 0.001），直線斜率 −0.28，也就是 HHI 從 0.30 升到 0.40，分潤中位數約少 2.8 個百分點（`results/ext_full_share.json:84-89`）。
- 但在區塊層級同時控制「得標者是不是前兩大」與區塊價值後（79,708 個區塊），該小時 HHI 的係數只剩 +0.025（p = 0.019），方向還相反；得標者是前兩大的係數是 −0.10（p < 0.001）（`results/ext_full_share.json:110-132`）。

![集中度與分潤，每小時](https://raw.githubusercontent.com/toolmenj/MEV-Sharing-Analysis-from-the-Perspective-of-the-Ultimatum-Game/main/report/figures/ext_full_hourly.png)

解讀：集中度高的小時，就是前兩大 Builder 贏下更多區塊的小時；而前兩大得標時本來就留給 Proposer 比較少。所以「集中時段分得少」是透過「誰得標」發生的，不是集中度本身壓低了價格。這和結果二一致：**要看的是第一名和其他人的差距，不是集中度指標。**

另外要照實寫的一點：前兩大得標時，分潤的**中位數**比較低（62.0% vs 69.9%），但**加總**反而比較高（60.5% vs 53.3%，`results/ext_full_share.json:43、54`）。原因是非前兩大的 Builder 有少數價值很高、但付給 Proposer 很少的區塊（例如 Eureka 加總只有 27.7%，`results/ext_full_share.json:80`）。看「典型區塊」與看「整體的錢」會得到相反的排序。

**限制.**
- 全部區塊中有 12,780 個（13.8%）找不到付款交易而被排除（`results/ext_full_share.json:10`），比例和第三部分的 145／1,000 相近，但可能偏向特定 Builder 的付款方式。
- 仍然只有 14 天，每小時 HHI 大多落在 0.26～0.48（`results/ext_full_share.json:92-97`）；集中度明顯改變（例如某家退出）時會怎樣，這份資料回答不了。
- 每小時的比較沒有控制時段本身的差異（例如美國白天交易量大、MEV 多）。

### 5.2 Searcher → Builder：Builder 把 Searcher 付的錢退回幾成

**結構.** Searcher 把交易包成 bundle 交給 Builder，並付錢（優先費加上直接轉帳）換取被打包，這是提議；Builder 決定收不收，是回應者。Flashbots 的 Builder 在 2024 年起會在得標後，把一部分收到的錢退回給 Searcher（gas 費退款）。對照第一部分，Builder 得標後留下的是 $V_1$ 與付給 Proposer 的金額之間的差距；退款就是把這段差距的一部分還給上游。

**資料.** Flashbots 公開的 `gasfee_refund_bundles.csv`：132,200 個 bundle、4,830 個區塊（區塊高度 20,258,053 ～ 21,017,371，約 2024 年 7–10 月）。每個 bundle 有三個數字：付給 Builder 的錢、對區塊價值的邊際貢獻、退款金額。

**結果.**

| | 數值 |
|---|---|
| 退回比例（退款 ÷ 付給 Builder 的錢），中位數 | 3.2% |
| 第 25 ～ 75 百分位 | 0.7% ～ 18.0% |
| 全部加總：退款 ÷ 付款 | 13.9%（57.3 ÷ 411.2 ETH） |
| 退回不到 10% 的 bundle | 66.0% |
| 退回超過 50% 的 bundle | 10.4% |
| 依付款金額分四組的中位數（最小組 → 最大組） | 2.3%、2.9%、4.0%、4.4% |

![bundle 退回比例](https://raw.githubusercontent.com/toolmenj/MEV-Sharing-Analysis-from-the-Perspective-of-the-Ultimatum-Game/main/report/figures/ext_bundle_refund_hist.png)

**解讀.** Searcher 付給 Builder 的錢，大部分（加總約 86%）沒有退回來。這一層和 Builder → Proposer 不同：Builder 沒有為了搶 bundle 而把收入大量讓回去。

**限制.**
- 只涵蓋 Flashbots 自家的 Builder，約四個月。
- 退款規則與 BuilderNet 文件上的公式不符：照公式，同一個區塊內每個 bundle 的「退款 ÷ 邊際貢獻」應該相同，但只有 25.7% 的區塊如此。所以我們只做描述統計，不套公式。推測這段期間用的是較早的規則。
- 資料沒有 Searcher 的利潤，所以算不出「MEV 有幾成分給 Builder」。

### 5.3 使用者 → Searcher：MEV-Share 退款

**結構.** 使用者把交易送進 MEV-Share，Searcher 看到部分資訊後競標「跟在這筆交易後面」的權利，得標的 Searcher 要把一部分利潤退給使用者。這裡提議者是 Searcher，回應者是使用者；使用者的外部選項是把交易送去一般交易池（拿不到退款）。

**資料.** Flashbots 公開的 MEV-Share 每日退款檔，共 1,257 個檔。有實際退款的紀錄從 2023-04-19 到 2026-03-31，共 83,352 筆。

**結果.**
- 退給使用者的總額 4,653.7 ETH；每筆退款中位數 0.00026 ETH，平均 0.056 ETH（極少數大筆退款拉高平均）。
- 做跟單的 Searcher 位址有 1,306 個；最大的一個占 9.0% 的退款筆數，前三大占 23.1%，HHI 0.030。和 Builder 市場（HHI 0.338）比，Searcher 這一層分散得多。
- 經手這些區塊的 Builder：Titan 46.6%、beaverbuild 21.6%、BuilderNet（Flashbots）9.8%。
- 每月的 Searcher 集中度與每筆退款中位數，Spearman 相關係數為 +0.31（33 個月）。方向與「競爭越弱，使用者拿越少」相反，但月份少、關係弱；而且退款金額在 2024 年後整體下降，這個相關很可能主要來自時間趨勢。**我們不從這裡下結論。**

![MEV-Share 每月集中度與退款](https://raw.githubusercontent.com/toolmenj/MEV-Sharing-Analysis-from-the-Perspective-of-the-Ultimatum-Game/main/report/figures/ext_mevshare_monthly.png)

**限制.**
- 資料沒有 Searcher 的利潤，也沒有落選的出價，所以算不出「退款占 MEV 的幾成」，也算不出每筆交易有幾個 Searcher 在搶。
- 一個 Searcher 可能用很多位址，所以 1,306 個位址會高估家數、低估集中度。

### 5.4 其他鏈：Arbitrum Timeboost 快速通道拍賣

**結構.** Arbitrum 每 60 秒拍賣一次「快速通道」：得標者的交易可以比其他人早一點被排序。依 Arbitrum 文件，規則是密封出價、第二價格：最高者得標、付第二高價；只有一人出價時付底價。這和第一部分的命題 3 幾乎一模一樣：**得標價 = max(第二高出價, 底價)**，底價扮演外部選項 $L$ 的角色。差別是出價全部公開（含落選者），而且在第二價格拍賣中照實出價是最佳策略，所以可以把出價當作競標者心中的價值（這是假設）。

**資料.** Arbitrum 公開的全部有效出價，2025-04-17 ～ 2026-09-23，共 1,768,048 筆出價、705,322 個有人出價的輪次。另有 6.5% 的輪次沒有任何人出價。每天的最低出價都是 0.001 ETH，我們用它當底價。

**結果一：競爭人數.**
- 每輪出價人數：1 人 14.7%、2 人 35.7%、3 人 35.2%、4 人 13.3%、5 人以上 1.1%。
- 14.7% 的輪次只有一人出價、付底價，這就是「最後通牒＋外部選項」的情況。
- 共 67 個競標位址；贏最多輪的一家占 33.1%，前兩家占 62.0%，HHI 0.28。

![Timeboost 每輪人數](https://raw.githubusercontent.com/toolmenj/MEV-Sharing-Analysis-from-the-Perspective-of-the-Ultimatum-Game/main/report/figures/ext_timeboost_bidders.png)

**結果二：第二高出價 ÷ 最高出價.** 2026 年 3 月起資料的型態明顯改變，所以分兩期看（中位數）：

| 每輪人數 | 前期 2025-04 ～ 2026-02 | 後期 2026-03 ～ 2026-09 | 均勻分布假設的預測 $(n-1)/n$ |
|---|---|---|---|
| 2 人 | 0.65 | 0.31 | 0.50 |
| 3 人 | 0.66 | 0.21 | 0.67 |
| 4 人 | 0.64 | 0.20 | 0.75 |
| 5 人以上 | 0.62 | 0.20 | 0.80（以 5 人算） |
| 拍賣方拿到的比例（得標價 ÷ 最高出價，加總） | 55.2% | 23.8% | — |
| 贏最多輪的一家，得標比例 | 51.2% | 62.3% | — |

![Timeboost 依人數](https://raw.githubusercontent.com/toolmenj/MEV-Sharing-Analysis-from-the-Perspective-of-the-Ultimatum-Game/main/report/figures/ext_timeboost_ratio_by_n.png)

![Timeboost 每月](https://raw.githubusercontent.com/toolmenj/MEV-Sharing-Analysis-from-the-Perspective-of-the-Ultimatum-Game/main/report/figures/ext_timeboost_monthly.png)

**解讀.**
- **命題 4 的預測沒有出現。** 理論說人數越多，第二名越接近第一名；實際上前期比值穩定在 0.65 左右，和人數無關。和第三部分一樣，「各家實力相當」的假設不成立：前期 3 人以上的輪次中，第三名的出價中位數只有第一名的 23%，多出來的人多半只是小額出價，不會把第二名往上推。
- **後期一家獨大，拍賣方拿到的比例大幅下降。** 2026 年 3 月起，最大的一家贏了 62.3% 的輪次，第一名的出價常是第二名的 5 倍左右（後期兩人以上的輪次中，有 12.9% 的比值剛好是 0.200，前期只有 0.1%）；拍賣方拿到的比例從 55.2% 掉到 23.8%。這符合「競爭變弱 → 分潤往最後通牒的極端移動」的方向，但我們不知道 3 月發生了什麼（推測是主要競標者改變出價策略），所以**只能說方向一致，不能說是集中造成的**。
- 前期拍賣方拿到最高出價的約 55%～66%，和 MEV-Boost 中 Proposer 拿到區塊價值的 64% 很接近。兩者的量法不同（一個是出價、一個是區塊價值），只是巧合還是共同規律，需要更多市場才能判斷。

**限制.**
- 得標價是依規則從出價算出來的，沒有和鏈上的拍賣結算事件逐筆對照。
- 「出價 = 價值」是假設；競標者實際上可能壓低出價。
- 一個競標者可能用多個位址。
- 有論文指出 Arbitrum 在 2026 年 2 月 18 日大幅調高底價（AFT 2026），但我們的資料中每天的最低出價都還是 0.001 ETH，兩者對不上，原因不明。
- 依 Arbitrum 文件，Timeboost 將被新的優先費拍賣取代；我們的資料在 2026-09-23 之後就沒有了。

### 5.5 小結：四個環節放在一起看

| 環節 | 提議者之間的競爭 | 回應者拿到的比例 | 和模型的關係 |
|---|---|---|---|
| Builder → Proposer | 每個區塊約 21 家出價，但得標集中（HHI 0.34） | 64%（區塊價值；全部 79,758 個區塊的中位數也是 64%） | 價格貼著第二名，符合命題 3；實力不平均，不符合「平均時拿 95%」；樣本放大十倍後，家數與 HHI 依然沒有解釋力 |
| Searcher → Builder | 資料看不到 | 不適用：資料只有 Builder 退回 Searcher 的部分（加總 13.9%） | 只能描述，不能檢驗 |
| 使用者 → Searcher | 很分散（HHI 0.03，以位址計） | 算不出比例；總退款 4,654 ETH | 只能描述，不能檢驗 |
| Arbitrum Timeboost | 每輪 2–3 人為主；後期一家贏 62% | 前期 55%、後期 24%（最高出價） | 價格依規則等於第二名；人數效果不符合命題 4；一家獨大時拍賣方拿得少 |

共同的結論：**分潤由「第二名有多強」決定，而不是由參與家數決定**。各市場的參與者實力都很不平均，所以回應者拿到的比例遠低於「實力平均」時的理論值。當市場出現一家獨大（Timeboost 後期），回應者的比例明顯下降，方向符合第一部分「競爭消失就退回最後通牒」的預測。

---

## 6. 結論、限制與未來展望

### 6.1 回答一開始的問題

1. **均衡下 Proposer 應該分到多少？** $s^* = \max(V_2,\ L,\ \text{公平門檻})$。三股力量中最強的那個決定價格。只有一個 Builder 時是最後通牒；有競爭時，價格等於第二名的價值。
2. **鏈上資料符合嗎？** 「價格貼著第二名的出價」符合得很好。但 Proposer 只拿到約 64%，不是接近 100%——因為第一名 Builder 的區塊價值明顯高於第二名願意出的價。**MEV-Boost 是一個「價格由競爭決定、但第一名有獨家優勢」的市場**，介於完全競爭與最後通牒之間。
3. **公平偏好還在嗎？** 鏈上看不到，理論上也不需要：只要有競爭，公平偏好就不影響結果。真正需要擔心的是競爭消失的時候——那時沒有公平偏好可以保護 Proposer，只剩外部選項 $L$。
4. **第一名 Builder 的優勢從哪來？** 大致不是 MEV：三明治、疑似 CEX-DEX 這類 MEV 多出來的錢大部分付給了 Proposer（原子套利例外）。差距集中在 Titan、BuilderNet，原因我們的資料無法判斷；文獻指向只送給特定 Builder 的一般使用者交易（私有訂單流），我們沒有交易池資料可以驗證（第四部分）。

### 6.2 對 PBS 機制設計的含意

- **該監測的不是 Builder 家數或 HHI，而是第一名與第二名的差距。** 我們的資料中，每個區塊有 21 家 Builder 出價，HHI 與家數對分潤都沒有解釋力（樣本放大到 10,000 個區塊仍然如此，見 5.1）；有解釋力的是對手的出價強度與得標者是誰。Arbitrum Timeboost 也一樣：人數增加不會讓第二名更接近第一名（見 5.4）。
- **差距大致不是 MEV 造成的，私有訂單流是可能的來源（推測）。** 最大的 Builder 留下最多；第四部分逐筆分類後發現，大部分 MEV 多出來的錢會被競爭出價出掉。Gupta et al. (2023) 認為私有訂單流會造成 Builder 集中化；若是如此，要讓維護者分得更多，重點是讓使用者的交易不被單一 Builder 獨占。我們沒有交易池資料可以驗證這一點。
- **外部選項是最後的防線。** 若 Builder 市場進一步集中到競爭失效，Proposer 的保底只剩自己建塊的價值；提高 $L$（例如讓更多交易走公開交易池）等於提高這條底線。
- **減少對使用者的傷害，不必消除 MEV。** 讓使用者的交易不進公開交易池（私有送單）、或由 Searcher 競標後把利潤退還使用者（MEV-Share，5.3 節：已退給使用者 4,653.7 ETH），可以縮小三明治這類傷害，同時保留套利與清算對價格和借貸協議的作用，也保留維護者的收入。

### 6.3 和區塊鏈信任的關係

我們沒有量測信任本身，下表整理本研究的結果能回答哪些和信任有關的問題，以及把握有多大：

| 和信任有關的問題 | 我們的資料能說什麼 | 有多少把握 |
|---|---|---|
| 交易排序是不是公平、透明？ | Builder 的出價全部公開，而且價格確實由競爭決定（對手最高出價 ÷ 得標價的中位數 0.9997，3.3 節），任何人都可以驗證 | 有資料支持 |
| 會不會被少數人控制？ | 得標很集中（Titan 53%，3.2 節），第一名的領先推測來自私有訂單流（第四部分）；越多交易私下只送給少數 Builder，排序權就越集中 | 集中度有資料；私有訂單流是推測 |
| 使用者會不會被剝削？ | 10,000 個區塊中有 1,303 筆使用者交易被三明治夾到，約每 8 個區塊一筆（4.3 節）；MEV-Share 已退給使用者 4,653.7 ETH（5.3 節），代表有機制可以減少傷害 | 有資料，但沒有量到受害金額 |
| 維護者有沒有足夠誘因？ | 交給 Builder 時，驗證者拿到的約是自己建塊的 2.5 倍（3.5 節） | 有資料；但「報酬夠不夠維持去中心化」沒有研究 |

若越來越多交易私下只送給少數 Builder，排序權就會集中：這不只讓維護者分得少，也可能削弱使用者對區塊鏈中立性的信任。Builder 出價公開、價格由競爭決定，是目前機制中可以驗證、值得保留的部分。驗證者報酬與去中心化之間的關係，本研究沒有檢驗。

### 6.4 限制

- **$V$ 的量測是毛額**：Builder 事後退給訂單流提供者的錢量不到，所以 Builder 留下的三成多是上限。
- **出價資料不完整**：兩個 relay 的出價清單被截斷在 500 筆，兩個 relay 連不上；約三成抽樣區塊找不到得標出價的時間。
- **145／1,000 個區塊因付款方式無法辨識而被排除**（全部區塊中是 12,780／92,587，13.8%），可能偏向特定 Builder。
- **對手的出價不等於對手的價值**：Builder 不一定把自己的價值全部出完，所以我們量到的是 $V_2$ 的下界。
- **$L$ 只有粗略代理**，結論對它敏感。
- **以太坊資料只有 14 天**：第五部分已把樣本擴大到全部 92,587 個區塊，但期間沒變，每小時 HHI 只在 0.26～0.48 之間波動，無法檢驗「市場結構明顯改變時分潤如何變化」。Timeboost 有 17 個月的資料，也看到了結構改變（2026 年 3 月），但原因不明，不能當成因果證據。
- **MEV 分類規則是我們自己寫的**（第四部分）：沒有對照現成的標註資料（ZeroMEV 的服務已停止、EigenPhi 需付費），也還沒有人工抽查（程式列出了每類 5 筆供核對，但尚未逐筆檢查）；CEX-DEX 的另一邊在鏈外，只能標「疑似」；「其他」裡可能藏有沒抓到的 MEV；Searcher 的毛利只算得出獲利全部是 ETH 的交易（三明治 19%、原子套利 52%）；「私有訂單流」沒有交易池資料可以直接驗證。
- **第五部分的其他環節只能描述**：Searcher → Builder 與使用者 → Searcher 的公開資料沒有利潤與落選出價，算不出分潤比例，也無法檢驗命題。

### 6.5 未來展望

- 把 Searcher → Builder 與 Builder → Proposer 兩層串成一個模型。
- 加入重複賽局與聲譽：Builder 每 12 秒就遇到一次同樣的對手。
- 拉長資料期間（跨越 Builder 市占明顯變動的時期），並用交易層級資料估計每個區塊的 $L$。
- 檢驗驗證者報酬與去中心化的關係：分潤高低是否影響驗證者集中到大型質押池，以及使用者交易被私下送給少數 Builder 的比例。

---

## 參考資料

- Güth, W., Schmittberger, R., & Schwarze, B. (1982). An experimental analysis of ultimatum bargaining. *Journal of Economic Behavior & Organization*, 3(4), 367–388.
- Fehr, E., & Schmidt, K. M. (1999). A theory of fairness, competition, and cooperation. *The Quarterly Journal of Economics*, 114(3), 817–868.
- Roth, A. E., Prasnikar, V., Okuno-Fujiwara, M., & Zamir, S. (1991). Bargaining and market behavior in Jerusalem, Ljubljana, Pittsburgh, and Tokyo: An experimental study. *American Economic Review*, 81(5), 1068–1095.
- Daian, P., et al. (2020). Flash Boys 2.0: Frontrunning in decentralized exchanges, miner extractable value, and consensus instability. *IEEE Symposium on Security and Privacy*.
- Heimbach, L., Kiffer, L., Ferreira Torres, C., & Wattenhofer, R. (2023). Ethereum's proposer-builder separation: Promises and realities. *ACM Internet Measurement Conference*.
- Gupta, T., Pai, M. M., & Resnick, M. (2023). The centralizing effects of private order flow on proposer-builder separation. *Advances in Financial Technologies (AFT)*.
- Öz, B., Sui, D., Thiery, T., & Matthes, F. (2024). Who wins Ethereum block building auctions and why? *Advances in Financial Technologies (AFT)*.
- Flashbots. MEV-Boost 文件與 Relay Data API 規格。https://docs.flashbots.net/ 、https://flashbots.github.io/relay-specs/
- Ethereum Foundation. Proposer-builder separation. https://ethereum.org/en/roadmap/pbs/
- Flashbots. 公開資料（MEV-Share 退款、gas 費退款紀錄）。https://flashbots-data.s3.us-east-2.amazonaws.com/
- BuilderNet. Refunds. https://buildernet.org/docs/refunds
- Offchain Labs. How to use Timeboost（Arbitrum 文件）。https://docs.arbitrum.io/how-arbitrum-works/timeboost/how-to-use-timeboost
- TimeBoost: Do Ahead-of-Time Auctions Work? arXiv:2511.18328. https://arxiv.org/abs/2511.18328

---

## 附錄：檔案與重現方式

| 路徑 | 內容 |
|---|---|
| `analysis/model_check.py` | 第一、二部分的數值核對與理論圖 → `results/model_check.json` |
| `analysis/01_fetch_delivered.py` | 抓 14 天的交付紀錄 |
| `analysis/02_fetch_bids.py` | 抽 1,000 個區塊抓全部出價 |
| `analysis/03_fetch_chain.py`、`03b_fetch_payment.py` | 抓區塊內容、餘額、付款交易 |
| `analysis/04_analyze.py` | 整理、檢驗、迴歸、畫圖 → `results/empirical.json`、`data/processed/slots.csv` |
| `analysis/10_fetch_chain_all.py`、`11_fetch_bids_10k.py`、`12_full_share.py` | 第五部分 5.1：全部區塊的鏈上資料、10,000 個區塊的出價、全部區塊的分潤分析 → `results/ext_full_share.json`；`MEV_EXT=1` 時 `04_analyze.py` 改用擴大樣本 → `results/empirical_10k.json` |
| `analysis/20_fetch_timeboost.py`、`21_analyze_timeboost.py` | 第五部分 5.4：Arbitrum Timeboost 全部出價 → `results/ext_timeboost.json` |
| `analysis/30_bundle_refunds.py` | 第五部分 5.2：gas 費退款 → `results/ext_bundle_refunds.json` |
| `analysis/40_mevshare.py` | 第五部分 5.3：MEV-Share 退款 → `results/ext_mevshare.json` |
| `analysis/50_fetch_block_txs.py`、`51_mev_types.py`（共用 `mev_txlib.py`、`mev_classify.py`） | 第四部分：抓 10,000 個區塊的逐筆交易、依 MEV 種類分類與分析 → `results/ext_mev_types.json` |
| `analysis/52_part4_checks.py`、`53_part4_titan_fig.py` | 第四部分穩健性檢查（誰得標、同一家 Builder 內比較、Builder 留下的金額）→ `results/ext_mev_checks.json`；只看 Titan 的圖 → `figures/ext_mev_titan_by_type.png` |
| `slides/build_slides.js` | 產生簡報 `report/MEV_最後通牒賽局_簡報.pptx` |

報告中的實證數字都出自 `results/empirical.json`（第五部分出自 `results/ext_*.json`），理論核對數字出自 `results/model_check.json`。

**授權**　凡是我們獨立推導的公式或概念，或我們寫的程式碼，都可供後人自由使用。

---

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
