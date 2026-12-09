// 產生「第三部分　鏈上資料實證」的詳細版簡報：report/MEV_第三部分_鏈上資料實證.pptx
// 用法：cd slides && npm install && node build_part3.js
// 數字出處：results/empirical.json（與 report/report.md 第三部分相同）
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");

const SKILL_THEME = process.env.PPTX_APPLY_THEME; // 選用：套用佈景主題色的工具路徑
const OUT = process.env.PPTX_OUT || path.join(__dirname, "..", "report", "MEV_第三部分_鏈上資料實證.pptx"); // PPTX_OUT：選用，改輸出到別處
const hist = JSON.parse(fs.readFileSync(path.join(__dirname, "hist_complete.json"), "utf8")); // 只用出價清單完整的 relay；由 make_hist_complete.py 產生

const FONT = "Microsoft JhengHei";
const THEME = {
  name: "MEV Ultimatum",
  headFontFace: FONT,
  bodyFontFace: FONT,
  colors: {
    dk1: "1E1633", lt1: "FFFFFF", dk2: "3B2A6B", lt2: "F1EEF9",
    accent1: "5B3FA8", // 紫：Builder／主色
    accent2: "E8912D", // 琥珀：競爭、第二名
    accent3: "14897A", // 青綠：Proposer
    accent4: "C7446A", // 玫瑰：警示、但是
    accent5: "7C8098", // 灰
    accent6: "2E6FBF", // 藍
    hlink: "5B3FA8", folHlink: "7C8098",
  },
};
const H = THEME.colors;

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9"; // 10 x 5.625 吋
pres.theme = { headFontFace: FONT, bodyFontFace: FONT };
pres.title = "第三部分　鏈上資料實證";
pres.author = "區塊鏈導論 第四組";
const C = pres.SchemeColor;
const FOOT = "第三部分　鏈上資料實證｜最後通牒賽局視角下的 MEV 分潤分析｜第四組";

pres.defineSlideMaster({
  title: "TITLE_DARK",
  background: { color: H.dk1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 1.5, w: 8.8, h: 1.5, fontFace: FONT, fontSize: 38, bold: true, color: C.background1, align: "left", valign: "top", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.6, y: 3.2, w: 8.8, h: 0.9, fontFace: FONT, fontSize: 18, color: C.background2, align: "left", valign: "top", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: H.lt1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.3, w: 9.0, h: 0.75, fontFace: FONT, fontSize: 28, bold: true, color: C.text1, align: "left", valign: "middle", margin: 0 }, text: "" } },
    { text: { text: FOOT, options: { x: 0.5, y: 5.2, w: 7.5, h: 0.3, fontFace: FONT, fontSize: 10, color: C.accent5, margin: 0, isTextBox: true } } },
  ],
  slideNumber: { x: 9.0, y: 5.2, w: 0.5, h: 0.3, fontFace: FONT, fontSize: 10, color: H.accent5, align: "right" },
});
pres.defineSlideMaster({
  title: "CLOSING_DARK",
  background: { color: H.dk1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.35, w: 9.0, h: 0.8, fontFace: FONT, fontSize: 28, bold: true, color: C.background1, align: "left", valign: "middle", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: 9.0, y: 5.2, w: 0.5, h: 0.3, fontFace: FONT, fontSize: 10, color: H.accent5, align: "right" },
});

// ---------- 小工具 ----------
let _n = 0;
const nm = (p) => `${p}-${++_n}`;
function T(slide, text, o) {
  slide.addText(text, { fontFace: FONT, fontSize: 14, color: C.text1, margin: 0, valign: "top", isTextBox: true, objectName: nm("text"), ...o });
}
function card(slide, x, y, w, h, fill, o = {}) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, {
    x, y, w, h, rectRadius: 0.08, fill: { color: fill }, line: { color: fill, width: 0 },
    shadow: o.shadow === false ? undefined : { type: "outer", color: "1E1633", opacity: 0.12, blur: 6, offset: 2, angle: 90 },
    objectName: nm("card"),
  });
}
function pill(slide, text, x, y, w, h, fill, o = {}) {
  slide.addText(text, {
    shape: pres.shapes.ROUNDED_RECTANGLE, rectRadius: h / 2, x, y, w, h, fill: { color: fill }, line: { color: fill, width: 0 },
    fontFace: FONT, fontSize: o.fontSize || 14, bold: true, color: o.color || C.background1, align: "center", valign: "middle", margin: 0,
    objectName: nm("pill"),
  });
}
function block(slide, text, x, y, w, h, fill, o = {}) {
  slide.addText(text, {
    shape: pres.shapes.RECTANGLE, x, y, w, h, fill: { color: fill }, line: { color: fill, width: 0 },
    fontFace: FONT, fontSize: o.fontSize || 14, bold: true, color: C.background1, align: "center", valign: "middle", margin: 0,
    objectName: nm("block"),
  });
}
function num(slide, n, x, y, fill) {
  slide.addText(String(n), { shape: pres.shapes.OVAL, x, y, w: 0.42, h: 0.42, fill: { color: fill }, line: { color: fill, width: 0 }, fontFace: FONT, fontSize: 14, bold: true, color: C.background1, align: "center", valign: "middle", margin: 0, objectName: nm("num") });
}
const chartBase = () => ({
  catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", titleFontFace: "+mn-lt",
  catAxisLabelColor: H.dk1, valAxisLabelColor: H.accent5, dataLabelColor: H.dk1, titleColor: H.dk1,
  catAxisLabelFontSize: 11, valAxisLabelFontSize: 10, dataLabelFontSize: 11, titleFontSize: 13,
  valGridLine: { color: "E3E0EE", size: 0.75 }, catGridLine: { style: "none" },
  showLegend: false, showTitle: true,
});

const WHO = "鄧杰修";
const note = (sec, script) => `【講者】${WHO}　【建議時間】${sec}\n\n${script}`;
const SEC = { a: "資料與量法", b: "兩個主要發現", c: "其他預測與小結" };

// ================= 1. 封面 =================
pres.addSection({ title: SEC.a });
{
  const s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: SEC.a });
  s.addText("第三部分\n鏈上資料實證", { placeholder: "title" });
  s.addText("模型說得標價等於第二名的價值——拿 14 天的公開出價資料來檢驗", { placeholder: "body" });
  pill(s, "得標價貼著對手", 0.6, 4.35, 2.3, 0.5, C.accent2);
  pill(s, "但 Proposer 只拿 64%", 3.1, 4.35, 2.9, 0.5, C.accent3);
  T(s, "兩件事同時成立，並不矛盾", { x: 6.2, y: 4.4, w: 3.4, h: 0.4, fontSize: 14, color: C.background2, valign: "middle" });
  s.addNotes(note("15 秒", "前面兩部分講的是理論：得標價等於競爭、外部選項、公平門檻三者取最大，而鏈上應該是競爭在決定。\n這一部分我們拿真實的鏈上資料來檢驗。先講結論：得標價確實貼著對手的最高出價，但 Proposer 分潤比例只有 64%。這兩件事聽起來矛盾，其實不矛盾，等一下用一個例子說明。"));
}

// ================= 人物關係 =================
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: SEC.a });
  s.addText("人物關係：誰出價、誰選、錢怎麼流", { placeholder: "title" });
  const roles = [
    { t: "Searcher", c: C.accent6, d: "找賺錢機會（如套利），把交易和小費交給 Builder。" },
    { t: "Builder", c: C.accent1, d: "把交易組成區塊，出價買「這次用我的區塊」。很多家同時出價。" },
    { t: "relay", c: C.accent5, d: "拍賣場：收所有出價，把最高的交給 Proposer。出價資料公開。" },
    { t: "Proposer", c: C.accent3, d: "這 12 秒輪到出塊的驗證者。軟體 MEV-Boost 自動選最高出價。" },
  ];
  roles.forEach((r, i) => {
    const x = 0.5 + i * 2.333;
    card(s, x, 1.25, 2.0, 1.45, C.background1);
    pill(s, r.t, x + 0.15, 1.38, 1.7, 0.38, r.c, { fontSize: 14 });
    T(s, r.d, { x: x + 0.15, y: 1.85, w: 1.7, h: 0.8, fontSize: 11 });
    if (i < 3) s.addShape(pres.shapes.LINE, { x: x + 2.04, y: 1.57, w: 0.25, h: 0, line: { color: H.accent5, width: 2, endArrowType: "triangle" }, objectName: nm("arrow") });
  });
  // 錢怎麼流
  T(s, "區塊價值", { x: 0.5, y: 2.9, w: 1.3, h: 0.36, fontSize: 13, bold: true, valign: "middle" });
  T(s, "Builder 收到的全部", { x: 0.5, y: 3.26, w: 1.3, h: 0.36, fontSize: 10, color: C.accent5 });
  block(s, "得標價：Builder 付給 Proposer（中位數 64%）", 1.9, 2.92, 4.864, 0.68, C.accent3, { fontSize: 13 });
  block(s, "Builder 留下（毛額）", 6.764, 2.92, 2.736, 0.68, C.accent1, { fontSize: 13 });
  // 對應最後通牒
  T(s, "對應到最後通牒賽局——注意名字相反：Proposer 是「向全鏈提出區塊」的人，在賽局裡是回應者", { x: 0.5, y: 3.78, w: 9.0, h: 0.3, fontSize: 12, bold: true, color: C.accent4, valign: "middle" });
  const maps = [
    { g: "提議者", who: "Builder", d: "決定出價多少，也就是這個區塊的錢怎麼分", c: C.accent1 },
    { g: "回應者", who: "Proposer", d: "接受出價；或不接受、自己建塊（外部選項 L）", c: C.accent3 },
  ];
  maps.forEach((m, i) => {
    const x = 0.5 + i * 4.6;
    card(s, x, 4.15, 4.4, 0.82, C.background2, { shadow: false });
    pill(s, m.g, x + 0.15, 4.37, 0.95, 0.38, m.c, { fontSize: 12 });
    T(s, `= ${m.who}`, { x: x + 1.2, y: 4.15, w: 1.15, h: 0.82, fontSize: 14, bold: true, valign: "middle" });
    T(s, m.d, { x: x + 2.35, y: 4.15, w: 1.95, h: 0.82, fontSize: 11, valign: "middle" });
  });
  s.addNotes(note("40 秒", "先把人物關係講清楚。\n一個區塊的產生有四個角色。Searcher 寫程式找賺錢的機會，例如套利，把交易連同小費交給 Builder。Builder 把很多交易組成一個完整的區塊，然後出價，意思是「這次用我的區塊，我付你這麼多」。很多家 Builder 會同時出價。relay 是中間的拍賣場，收所有出價，把最高的交給 Proposer，而且出價資料是公開的，我們的資料就是從這裡抓的。Proposer 是這 12 秒輪到出塊的驗證者，他裝的軟體 MEV-Boost 會自動選最高出價。\n錢的流向：使用者和 Searcher 付的手續費與小費都進到 Builder 手上，這個總數我們叫區塊價值。Builder 把其中一部分付給 Proposer，叫得標價。得標價除以區塊價值，就是 Proposer 分潤比例，我們量到中位數是 64%。\n最後是最容易搞混的地方：對應到最後通牒賽局，提議者是 Builder，因為是他決定出價多少；回應者是 Proposer，他只能接受，或是不接受、自己建塊。Proposer 這個名字指的是向整條鏈提出區塊，跟分錢的提議無關，角色剛好相反。"));
}

// ================= 2. 四個預測 =================
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: SEC.a });
  s.addText("要檢驗的四個預測", { placeholder: "title" });
  const rows = [
    { p: "得標價 ≈ 對手最高出價", how: "每個區塊比較：得標價 對 其他 Builder 的最高出價", c: C.accent2 },
    { p: "對手越強，Proposer 分潤比例越高", how: "算 得標價 ÷ 區塊價值，再用迴歸看什麼因素有解釋力", c: C.accent3 },
    { p: "外部選項 L 很少是決定價格的因素", how: "用「Proposer 自己建塊的區塊」估計 L，再和出價比較", c: C.accent1 },
    { p: "鏈上看不到公平偏好", how: "看分潤比例很低的區塊，有沒有照樣被採用", c: C.accent4 },
  ];
  rows.forEach((r, i) => {
    const y = 1.3 + i * 0.92;
    card(s, 0.5, y, 9.0, 0.78, C.background2, { shadow: false });
    num(s, i + 1, 0.68, y + 0.18, r.c);
    T(s, r.p, { x: 1.3, y, w: 3.7, h: 0.78, fontSize: 15, bold: true, valign: "middle" });
    T(s, r.how, { x: 5.1, y, w: 4.25, h: 0.78, fontSize: 12, color: C.accent5, valign: "middle" });
  });
  s.addNotes(note("30 秒", "模型給了四個可以拿資料檢驗的預測。\n第一，得標價應該貼著對手的最高出價，因為第一名只要比第二名多出一點點就贏。\n第二，對手越強，Proposer 分到的比例越高。\n第三，Proposer 自己建塊這個外部選項，很少是決定價格的因素。\n第四，鏈上看不到公平偏好，分得再少也會被接受。\n右邊是我們各自用什麼方法檢驗。接下來一個一個看。"));
}

// ================= 3. 資料 =================
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: SEC.a });
  s.addText("資料：14 天、92,587 個區塊的公開出價", { placeholder: "title" });
  const stats = [
    { big: "14 天", lab: "2026/11/4 – 11/18\n7 個 relay 的公開資料" },
    { big: "92,587", lab: "個經 MEV-Boost 成交的區塊" },
    { big: "1,000", lab: "個抽樣區塊看全部出價\n每個約 5,400 筆" },
    { big: "21 家", lab: "每個區塊出價的\nBuilder 數（中位數）" },
  ];
  stats.forEach((st, i) => {
    const x = 0.5 + (i % 2) * 2.3;
    const y = 1.3 + Math.floor(i / 2) * 1.85;
    card(s, x, y, 2.1, 1.65, C.background1);
    T(s, st.big, { x: x + 0.15, y: y + 0.15, w: 1.8, h: 0.6, fontSize: 26, bold: true, color: C.accent1, valign: "middle" });
    T(s, st.lab, { x: x + 0.15, y: y + 0.8, w: 1.8, h: 0.75, fontSize: 12, color: C.accent5 });
  });
  s.addChart(pres.charts.BAR, [{ name: "得標市占", labels: ["Titan", "Quasar", "BuilderNet", "Eureka", "bombora"], values: [53.0, 18.4, 12.7, 7.6, 3.3] }], {
    x: 5.3, y: 1.25, w: 4.2, h: 3.1, barDir: "col", chartColors: [H.accent1], ...chartBase(),
    title: "得標 Builder 的市占（%）", showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", valAxisMinVal: 0, valAxisMaxVal: 60, valAxisHidden: true, barGapWidthPct: 60,
    objectName: nm("chart"),
  });
  T(s, "得標很集中（前三家 84%），但每個區塊都有很多家在搶。", { x: 5.3, y: 4.45, w: 4.2, h: 0.55, fontSize: 14, bold: true });
  s.addNotes(note("45 秒", "資料全部是公開的。MEV-Boost 的 relay 會公布每個區塊最後成交的出價，還有所有 Builder 送過的出價。\n我們抓了 11 月 4 號到 18 號共 14 天，7 個 relay，一共 92,587 個成交的區塊，占這段期間所有出塊時段的 92%。\n再從裡面隨機抽 1,000 個，把每個區塊的所有出價都抓下來，一個區塊大約有 5,400 筆出價。\n右邊是得標的市占：Titan 一家就 53%，前三家合計 84%，集中度指標 HHI 是 0.34，算高度集中。\n但是注意左下角：每個區塊有出價的 Builder 中位數是 21 家。得標很集中，可是每個區塊都有很多家在搶。這正好對應模型說的：要看第二名多強，不是看家數。\n（備用：7 個 relay 是 ultrasound、Titan、Aestus、bloXroute regulated、Flashbots、Agnostic、ETHGas；另外兩個連不上沒有納入。）"));
}

// ================= 4. 怎麼量 =================
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: SEC.a });
  s.addText("怎麼量：每個區塊算三個數字", { placeholder: "title" });
  const cols = [
    { t: "得標價", m: "對應模型的得標價", c: C.accent3, d: "relay 公布的、得標的 Builder 付給 Proposer 的金額。" },
    { t: "對手最高出價", m: "用來估計第二名的價值 V₂", c: C.accent2, d: "得標那筆出價送達的當下，其他 Builder 仍有效的最高出價。每家只算最後一筆；同一家的多把金鑰合併（79 把歸成 26 家）。" },
    { t: "區塊價值 V", m: "用來估計第一名的價值 V₁", c: C.accent1, d: "Builder 收款位址在這個區塊前後的餘額變化，加回付給 Proposer 的金額。也就是流進 Builder 手上的全部手續費與小費。" },
  ];
  cols.forEach((k, i) => {
    const x = 0.5 + i * 3.075;
    card(s, x, 1.3, 2.85, 2.4, C.background1);
    pill(s, k.t, x + 0.2, 1.48, 2.45, 0.46, k.c, { fontSize: 15 });
    T(s, k.m, { x: x + 0.2, y: 2.05, w: 2.45, h: 0.3, fontSize: 11, color: C.accent5 });
    T(s, k.d, { x: x + 0.2, y: 2.4, w: 2.45, h: 1.35, fontSize: 12 });
  });
  card(s, 0.5, 4.05, 9.0, 0.9, C.background2, { shadow: false });
  T(s, [
    { text: "對手最高出價 ÷ 得標價", options: { bold: true, color: C.accent2 } },
    { text: "　→ 檢驗預測一（模型預測 = 1）", options: { breakLine: true } },
    { text: "Proposer 分潤比例 = 得標價 ÷ 區塊價值", options: { bold: true, color: C.accent3 } },
    { text: "　→ 檢驗預測二" },
  ], { x: 0.7, y: 4.05, w: 8.6, h: 0.9, fontSize: 14, valign: "middle" });
  s.addNotes(note("40 秒", "每個區塊我們算三個數字。\n第一個是得標價，relay 直接公布，就是得標的 Builder 付給 Proposer 多少錢。\n第二個是對手最高出價，用來估計第二名的價值。做法是看得標那筆出價送達的當下，其他 Builder 還有效的最高出價。這裡有兩個細節：Builder 的新出價會取代舊的，而且可以改低，所以每一家只算最後一筆；同一家 Builder 會用很多把金鑰，我們用區塊的收款位址把 79 把金鑰歸成 26 家，才不會把自己人當成對手。\n第三個是區塊價值，用來估計第一名的價值。做法是查 Builder 收款位址在這個區塊前後的餘額變化，再加回付給 Proposer 的錢。\n有了這三個數字，就可以算下面兩個比值：對手最高出價除以得標價，檢驗預測一；得標價除以區塊價值，就是 Proposer 分潤比例，檢驗預測二。"));
}

// ================= 5. 發現一 =================
pres.addSection({ title: SEC.b });
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: SEC.b });
  s.addText("發現一：得標價幾乎等於對手最高出價", { placeholder: "title" });
  T(s, "對手最高出價 ÷ 得標價（中位數）", { x: 0.5, y: 1.3, w: 3.6, h: 0.35, fontSize: 14, color: C.accent5 });
  T(s, "0.993", { x: 0.5, y: 1.65, w: 3.6, h: 0.9, fontSize: 54, bold: true, color: C.accent2, valign: "middle" });
  const rows = [
    { v: "67%", d: "的區塊，兩者差距在 5% 以內" },
    { v: "0.9%", d: "的區塊，對手不到得標價一半（接近最後通牒）" },
    { v: "347", d: "個區塊：只用出價清單完整的 3 個 relay" },
  ];
  rows.forEach((r, i) => {
    const y = 2.7 + i * 0.78;
    card(s, 0.5, y, 3.6, 0.66, C.background2, { shadow: false });
    T(s, r.v, { x: 0.65, y, w: 1.05, h: 0.66, fontSize: 18, bold: true, color: C.accent1, valign: "middle" });
    T(s, r.d, { x: 1.75, y, w: 2.25, h: 0.66, fontSize: 12, valign: "middle" });
  });
  s.addChart(pres.charts.BAR, [{ name: "區塊數", labels: hist.labels, values: hist.counts }], {
    x: 4.4, y: 1.25, w: 5.1, h: 3.4, barDir: "col", chartColors: [H.accent2], ...chartBase(),
    title: `對手最高出價 ÷ 得標價的分布（${hist.n} 個區塊）`, showValue: false, valAxisHidden: false, barGapWidthPct: 20, valAxisMinVal: 0, catAxisLabelFontSize: 10,
    objectName: nm("chart"),
  });
  T(s, "只用出價清單完整的 relay，在同一個 relay 內比較。每格寬 0.02，標的是下限。", { x: 4.4, y: 4.7, w: 5.1, h: 0.3, fontSize: 11, color: C.accent5 });
  s.addNotes(note("60 秒", "第一個發現。理論說第一名只要比第二名多出一點點就贏，所以得標價應該貼著對手的最高出價，兩者的比值應該是 1。\n這裡我們只用出價清單完整的三個 relay，bloXroute、Flashbots、Agnostic，而且只在同一個 relay 裡面比，一共 347 個區塊。另外兩個大的 relay 每個區塊最多只給 500 筆出價，清單不完整，所以不用。\n結果中位數是 0.993，也就是得標價只比對手最高出價高不到 1%。67% 的區塊兩者差距在 5% 以內。對手不到得標價一半、也就是接近最後通牒的區塊，只有 0.9%。\n右邊的分布圖可以看到，大多數都擠在 1 附近。\n所以價格是競爭決定的，得標價幾乎就是第二名願意出的價。\n（備用：仍有大約一成的區塊對手比得標價高 1% 以上，推測是出價送達和 Proposer 選定之間有時間差。如果把七個 relay 全部用上，是 697 個區塊、中位數 0.9997，結論一樣。）"));
}

// ================= 6. 例子 =================
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: SEC.b });
  s.addText("用一個例子看：為什麼貼著對手，還是只分到 64%", { placeholder: "title" });
  const X0 = 2.3, U = 0.036; // 每 1 單位的寬度（吋）
  T(s, "第一名的 Builder\n這個區塊能賺到", { x: 0.5, y: 1.35, w: 1.7, h: 0.6, fontSize: 12, valign: "middle" });
  block(s, "100", X0, 1.35, 100 * U, 0.6, C.accent1, { fontSize: 18 });
  T(s, "第二名的 Builder\n這個區塊能賺到", { x: 0.5, y: 2.15, w: 1.7, h: 0.6, fontSize: 12, valign: "middle" });
  block(s, "64", X0, 2.15, 64 * U, 0.6, C.accent2, { fontSize: 18 });
  T(s, "少了只送給第一名的交易", { x: X0 + 64 * U + 0.1, y: 2.15, w: 1.25, h: 0.6, fontSize: 10, color: C.accent5, valign: "middle" });
  s.addShape(pres.shapes.LINE, { x: X0 + 64 * U, y: 1.25, w: 0, h: 2.95, line: { color: H.accent5, width: 1, dashType: "dash" }, objectName: nm("guide") });
  T(s, "結果：第一名出\n64 多一點就贏", { x: 0.5, y: 3.5, w: 1.7, h: 0.6, fontSize: 12, bold: true, valign: "middle" });
  block(s, "Proposer 拿 64", X0, 3.5, 64 * U, 0.6, C.accent3, { fontSize: 14 });
  block(s, "第一名留下 36", X0 + 64 * U, 3.5, 36 * U, 0.6, C.accent1, { fontSize: 12 });
  T(s, "數字為示意，64 取自實際的 Proposer 分潤比例中位數。", { x: 0.5, y: 4.55, w: 5.6, h: 0.3, fontSize: 11, color: C.accent5 });

  const pts = [
    { h: "發現一", d: "得標價 ≈ 64，貼著第二名的出價", c: C.accent2 },
    { h: "發現二", d: "Proposer 分潤比例 = 64 ÷ 100 = 64%", c: C.accent3 },
    { h: "所以", d: "競爭只把價格推到第二名的水準；第一名領先的那一段不用吐出來", c: C.accent4 },
  ];
  pts.forEach((p, i) => {
    const y = 1.3 + i * 1.15;
    card(s, 6.3, y, 3.2, 1.0, C.background2, { shadow: false });
    T(s, p.h, { x: 6.45, y: y + 0.1, w: 2.9, h: 0.28, fontSize: 12, bold: true, color: p.c });
    T(s, p.d, { x: 6.45, y: y + 0.38, w: 2.9, h: 0.56, fontSize: 12 });
  });
  s.addNotes(note("45 秒", "在看第二個發現之前，先用一個例子。\n假設某個區塊，第一名的 Builder 能賺到 100，第二名只能賺到 64，因為有些交易只送給第一名，第二名拿不到。\n第二名最多願意出到 64，再多就賠錢。所以第一名只要出 64 多一點點就贏了。\n結果是：得標價大約 64，貼著第二名的出價，這就是發現一。Proposer 拿 64，第一名留下 36，Proposer 分潤比例是 64 除以 100，也就是 64%，這就是發現二。\n所以兩件事同時成立：競爭只會把價格推到第二名的水準，第一名比第二名多出來的那一段，不用吐出來。"));
}

// ================= 7. 發現二 =================
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: SEC.b });
  s.addText("發現二：但 Proposer 分潤比例只有 64%", { placeholder: "title" });
  s.addChart(pres.charts.BAR, [{ name: "Proposer 分潤比例（中位數）", labels: ["Titan", "BuilderNet", "Eureka", "Quasar", "bombora", "Builder+"], values: [57.8, 61.9, 65.9, 76.7, 90.1, 108.2] }], {
    x: 0.5, y: 1.25, w: 5.3, h: 3.4, barDir: "col", chartColors: [H.accent3], ...chartBase(),
    title: "各 Builder 得標時的 Proposer 分潤比例（%）", showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", valAxisMinVal: 0, valAxisMaxVal: 125, valAxisHidden: true, barGapWidthPct: 60,
    objectName: nm("chart"),
  });
  T(s, "市占最大的 Titan 留下最多；小 Builder 幾乎全交出，甚至倒貼。", { x: 0.5, y: 4.7, w: 5.3, h: 0.3, fontSize: 11, color: C.accent5 });
  T(s, "Proposer 分潤比例（中位數，855 個區塊）", { x: 6.2, y: 1.3, w: 3.3, h: 0.35, fontSize: 12, color: C.accent5 });
  T(s, "64%", { x: 6.2, y: 1.65, w: 3.3, h: 0.9, fontSize: 54, bold: true, color: C.accent3, valign: "middle" });
  const rows = [
    { v: "20.9%", d: "的區塊低於 50%" },
    { v: "2.1%", d: "的區塊低於 20%" },
    { v: "4.3%", d: "的區塊高於 100%（Builder 倒貼）" },
  ];
  rows.forEach((r, i) => {
    const y = 2.65 + i * 0.5;
    T(s, r.v, { x: 6.2, y, w: 0.95, h: 0.42, fontSize: 16, bold: true, color: C.accent1, valign: "middle" });
    T(s, r.d, { x: 7.2, y, w: 2.3, h: 0.42, fontSize: 12, valign: "middle" });
  });
  card(s, 6.2, 4.2, 3.3, 0.8, C.background2, { shadow: false });
  T(s, "注意：Builder 留下的是毛額，事後退給訂單流提供者的部分量不到。", { x: 6.35, y: 4.2, w: 3.0, h: 0.8, fontSize: 12, valign: "middle", color: C.accent4 });
  s.addNotes(note("60 秒", "回到資料。可以算分潤比例的有 855 個區塊，Proposer 分潤比例的中位數是 64%，平均 65%。\n這比實驗室裡最後通牒的四到五成高，但離完全競爭的 100% 還很遠。\n分布很散：兩成的區塊低於 50%，2% 低於 20%，還有 4% 超過 100%，也就是 Builder 倒貼。\n左邊的圖是不同 Builder 的差別。市占最大的 Titan 得標時，Proposer 只拿到 58%；市占第二的 Quasar 是 77%；小的 Builder 像 bombora 交出 90%；Builder+ 超過 100%，是在倒貼搶市占。\n為什麼第一名能領先這麼多？我們推測是得標的 Builder 有對手拿不到的獨家訂單流，但這一點我們沒有直接驗證，是推測。\n一定要提醒：Builder 留下的三成多是毛額。他們事後還會把一部分退給提供訂單的人，退款通常不在同一個區塊裡，我們量不到。所以三成多是上限，不能說 Builder 賺三成。\n（備用：1,000 個抽樣區塊中有 145 個找不到付款交易，推測是用合約內部轉帳付款，量不到，已排除。）"));
}

// ================= 8. 迴歸 =================
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: SEC.b });
  s.addText("什麼決定分潤比例：是對手多強，不是有幾家", { placeholder: "title" });
  // 效果換算（係數出處 results/empirical.json:468-492）：0.562×0.1、−0.060、−0.0256×ln2、0.0372×ln2、0.0037×0.04，再乘 100
  s.addChart(pres.charts.BAR, [{
    name: "Proposer 分潤比例的變化（百分點）",
    labels: ["對手比較強", "前兩大 Builder 得標", "區塊價值變 2 倍", "出價的 Builder 變 2 倍", "市場更集中"],
    values: [5.6, -6.0, -1.8, 2.6, 0.0],
  }], {
    x: 0.5, y: 1.2, w: 5.8, h: 3.3, barDir: "bar", ...chartBase(),
    chartColors: [H.accent3, H.accent4, H.accent4, "B9BCCB", "B9BCCB"],
    title: "Proposer 分潤比例會變多少（百分點）", showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "+0.0;-0.0;0.0",
    catAxisOrientation: "maxMin", catAxisLabelPos: "low", valAxisHidden: true, valAxisMinVal: -9, valAxisMaxVal: 9, barGapWidthPct: 45,
    objectName: nm("chart"),
  });
  const legend = [
    { c: C.accent3, h: "綠色、紅色：有影響", d: "統計上顯著：純屬巧合的機率不到 1%。綠色是分得更多，紅色是分得更少。" },
    { c: C.accent5, h: "灰色：看不出影響", d: "不顯著：可能只是碰巧。長條有長度，不代表真的有關。" },
    { c: C.accent1, h: "結論", d: "有影響：對手多強、誰得標、區塊多值錢。看不出影響：Builder 有幾家、市場集不集中。" },
  ];
  legend.forEach((g, i) => {
    const y = 1.25 + i * 1.08;
    card(s, 6.5, y, 3.0, 0.98, C.background2, { shadow: false });
    T(s, g.h, { x: 6.65, y: y + 0.08, w: 2.7, h: 0.28, fontSize: 12, bold: true, color: g.c, valign: "middle" });
    T(s, g.d, { x: 6.65, y: y + 0.36, w: 2.7, h: 0.58, fontSize: 10 });
  });
  T(s, "「對手比較強」指對手最高出價多占區塊價值 10 個百分點；「市場更集中」指 HHI 高 0.04（約等於這段期間每日 HHI 的變動範圍）。700 個區塊的迴歸。", { x: 0.5, y: 4.58, w: 9.0, h: 0.45, fontSize: 10, color: C.accent5 });
  s.addNotes(note("45 秒", "接著看，什麼因素能解釋分潤比例的高低。我們用迴歸，意思是把五個因素放在一起比，看每一個在其他條件相同時，和分潤比例有沒有關係。\n圖上每一條，是那件事不一樣的時候，Proposer 分潤比例會變多少個百分點。往右是分得更多，往左是分得更少。\n先說顏色。綠色和紅色是有影響，灰色是看不出影響。有影響，是統計上顯著：這個關係如果其實不存在、只是剛好抽到，機率不到 1%，所以我們相信它是真的。看不出影響，是不顯著：資料不足以說它有關，但不等於證明無關。\n上面三條有影響。第一，對手比較強，Proposer 分得比較多：對手最高出價多占區塊價值 10 個百分點，分潤比例多大約 5.6 個百分點。方向符合預測二。\n第二，得標的如果是前兩大 Builder，Proposer 少拿大約 6 個百分點。\n第三，區塊比較值錢，Proposer 分得比較少：區塊價值變成 2 倍，分潤比例少大約 1.8 個百分點。意思是大額的 MEV 出現時，拿到它的 Builder 領先幅度變大，那個區塊就更接近最後通牒。\n重點是下面兩條灰色的：出價的 Builder 變成 2 倍，圖上有 2.6 個百分點，但這可能只是碰巧；市場集中度幾乎是 0。兩個都看不出影響。這呼應模型的結論：決定分潤的是第二名有多強，不是市場上有幾家。\n要誠實說：集中度在這 14 天幾乎沒有變化，所以看不出影響，有一部分是因為資料本身沒有變異。\n（備用，被問到再講：迴歸係數依序是 0.56、負 0.06、負 0.026、0.037、0.004；R 平方 0.55；係數 0.56 不到 1，是因為對手的出價不是它真實價值的完美代理。）"));
}

// ================= 9. 外部選項與公平偏好 =================
pres.addSection({ title: SEC.c });
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: SEC.c });
  s.addText("外部選項與公平偏好：都不是主角", { placeholder: "title" });
  // 左：外部選項
  pill(s, "預測三：外部選項 L", 0.5, 1.25, 2.5, 0.4, C.accent1, { fontSize: 13 });
  T(s, "3.7%", { x: 0.5, y: 1.75, w: 1.7, h: 0.75, fontSize: 36, bold: true, color: C.accent1, valign: "middle" });
  T(s, "的區塊，L 高於對手最高出價。\n自己建塊約值 0.0030 ETH，得標價中位數 0.0076 ETH。", { x: 2.25, y: 1.75, w: 3.1, h: 0.75, fontSize: 11, valign: "middle" });
  s.addChart(pres.charts.BAR, [{ name: "L 才是決定因素的區塊（%）", labels: ["0.001", "0.002", "0.005", "0.01", "0.02"], values: [0, 0, 21.7, 62.7, 86.7] }], {
    x: 0.5, y: 2.55, w: 4.85, h: 2.15, barDir: "col", chartColors: [H.accent1], ...chartBase(),
    title: "假設不同的 L（ETH）時，由 L 定價的區塊比例（%）", titleFontSize: 11, showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", valAxisMinVal: 0, valAxisMaxVal: 100, valAxisHidden: true, barGapWidthPct: 60,
    objectName: nm("chart"),
  });
  T(s, "結論對 L 的假設很敏感：L 是估計值，不是量到的。", { x: 0.5, y: 4.72, w: 4.85, h: 0.3, fontSize: 11, color: C.accent4 });
  // 右：公平偏好
  pill(s, "預測四：公平偏好", 5.8, 1.25, 2.3, 0.4, C.accent4, { fontSize: 13 });
  const rows = [
    { v: "2.1%", d: "的區塊分潤比例低於 20%，照樣被採用" },
    { v: "20.9%", d: "的區塊低於 50%，也都被採用" },
  ];
  rows.forEach((r, i) => {
    const y = 1.8 + i * 0.85;
    card(s, 5.8, y, 3.7, 0.72, C.background2, { shadow: false });
    T(s, r.v, { x: 5.95, y, w: 1.05, h: 0.72, fontSize: 18, bold: true, color: C.accent4, valign: "middle" });
    T(s, r.d, { x: 7.05, y, w: 2.35, h: 0.72, fontSize: 12, valign: "middle" });
  });
  T(s, [
    { text: "MEV-Boost 自動選最高出價，Proposer 沒有機會說「不公平」。", options: { breakLine: true } },
    { text: "但 64% 看起來還算公平，單看分潤分布排除不了公平偏好；要靠發現一和各 Builder 的差異才能說這是競爭的結果。" },
  ], { x: 5.8, y: 3.55, w: 3.7, h: 1.45, fontSize: 12, paraSpaceAfter: 6 });
  s.addNotes(note("50 秒", "剩下兩個預測。\n先看外部選項，也就是 Proposer 不理 Builder、自己建塊能賺多少。這個數字沒辦法直接觀察，我們的做法是：隨機抽 3,000 個區塊，其中 225 個沒有任何 relay 的成交紀錄，當作是 Proposer 自己建的。這些區塊的價值中位數是 0.0030 ETH，而 MEV-Boost 得標價的中位數是 0.0076 ETH，大約是 2.5 倍。\n用 0.0030 當外部選項，只有 3.7% 的區塊外部選項比對手最高出價還高。也就是九成五以上的區塊是競爭在定價。\n但是看下面的圖：這個結論對假設很敏感。如果外部選項其實是 0.005，就有兩成的區塊是它在定價；0.01 的話超過六成。所以要說清楚這是估計值。\n再看公平偏好。實驗室裡分不到兩成的出價常常被拒絕，但鏈上分潤比例低於 20% 的區塊有 2.1%，全部照樣被採用。機制上 MEV-Boost 本來就是自動選最高出價，Proposer 沒有機會拒絕。\n要補一句：64% 本身看起來還算公平，所以單看分潤分布，排除不了公平偏好。我們是靠發現一，價格貼著對手出價，還有不同 Builder 之間的差異，才說這是競爭的結果。"));
}

// ================= 10. 小結 =================
{
  const s = pres.addSlide({ masterName: "CLOSING_DARK", sectionTitle: SEC.c });
  s.addText("小結：四個預測的結果，與三個限制", { placeholder: "title" });
  const res = [
    { p: "得標價 ≈ 對手最高出價", r: "成立", d: "比值中位數 0.993（完整的 relay）", c: C.accent3 },
    { p: "對手越強，分潤比例越高", r: "方向成立", d: "但分潤比例中位數只有 64%", c: C.accent2 },
    { p: "外部選項很少決定價格", r: "成立，但敏感", d: "3.7% 的區塊；但對 L 的假設敏感", c: C.accent2 },
    { p: "鏈上看不到公平偏好", r: "成立", d: "低分潤的區塊照樣被採用", c: C.accent3 },
  ];
  res.forEach((r, i) => {
    const y = 1.35 + i * 0.9;
    num(s, i + 1, 0.5, y + 0.1, C.accent1);
    T(s, r.p, { x: 1.1, y, w: 3.0, h: 0.34, fontSize: 14, bold: true, color: C.background1, valign: "middle" });
    T(s, r.d, { x: 1.1, y: y + 0.34, w: 3.9, h: 0.3, fontSize: 11, color: C.background2, valign: "middle" });
    pill(s, r.r, 4.15, y + 0.03, 1.15, 0.3, r.c, { fontSize: 11 });
  });
  card(s, 5.8, 1.35, 3.7, 2.75, H.dk2, { shadow: false });
  T(s, "要記得的限制", { x: 6.0, y: 1.5, w: 3.3, h: 0.35, fontSize: 14, bold: true, color: C.background1 });
  T(s, [
    { text: "Builder 留下的三成多是毛額，退給訂單流提供者的部分量不到。", options: { bullet: true, breakLine: true } },
    { text: "發現一只用出價清單完整的 3 個 relay（347 個區塊）；另外兩個大 relay 的清單被截斷，沒有使用。", options: { bullet: true, breakLine: true } },
    { text: "只有 14 天；145 個抽樣區塊量不到付款，已排除；外部選項 L 是估計值。", options: { bullet: true } },
  ], { x: 6.0, y: 1.9, w: 3.3, h: 2.1, fontSize: 12, color: C.background2, paraSpaceAfter: 8 });
  s.addNotes(note("30 秒", "總結這一部分。\n四個預測裡，第一個成立：得標價貼著對手最高出價。第二個方向成立：對手越強分潤越高，但 Proposer 分潤比例中位數只有 64%，前兩大 Builder 留下更多。第三個成立，但對外部選項的假設敏感。第四個成立：低分潤的區塊照樣被採用。\n三個限制：Builder 留下的是毛額；發現一只用了出價清單完整的三個 relay；資料只有 14 天，外部選項是估計值。\n所以從資料看，該擔心的不是 Builder 有幾家，而是第一名和第二名的差距有多大。接下來交給周家釩，講我們怎麼用智能合約重現最後通牒賽局。"));
}

(async () => {
  await pres.writeFile({ fileName: OUT });
  if (SKILL_THEME && fs.existsSync(SKILL_THEME)) {
    const { applyTheme } = require(SKILL_THEME);
    await applyTheme(OUT, THEME);
    console.log("已套用佈景主題色");
  }
  console.log("已輸出", OUT);
})();
