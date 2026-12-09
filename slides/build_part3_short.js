// 產生「第三部分　鏈上資料實證」的 5 張版：report/MEV_第三部分_鏈上資料實證_5張.pptx
// 用法：cd slides && npm install && node build_part3_short.js
// 數字出處：results/empirical.json（與 report/report.md 第三部分相同）。詳細的 11 張版見 build_part3.js。
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");

const SKILL_THEME = process.env.PPTX_APPLY_THEME; // 選用：套用佈景主題色的工具路徑
const OUT = process.env.PPTX_OUT || path.join(__dirname, "..", "report", "MEV_第三部分_鏈上資料實證_5張.pptx");
const hist = JSON.parse(fs.readFileSync(path.join(__dirname, "hist_complete.json"), "utf8")); // 只用出價清單完整的 relay；由 make_hist_complete.py 產生

const FONT = "Microsoft JhengHei";
const THEME = {
  name: "MEV Ultimatum",
  headFontFace: FONT,
  bodyFontFace: FONT,
  colors: {
    dk1: "1E1633", lt1: "FFFFFF", dk2: "3B2A6B", lt2: "F1EEF9",
    accent1: "5B3FA8", accent2: "E8912D", accent3: "14897A", accent4: "C7446A", accent5: "7C8098", accent6: "2E6FBF",
    hlink: "5B3FA8", folHlink: "7C8098",
  },
};
const H = THEME.colors;

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9"; // 10 x 5.625 吋
pres.theme = { headFontFace: FONT, bodyFontFace: FONT };
pres.title = "第三部分　鏈上資料實證（5 張版）";
pres.author = "區塊鏈導論 第四組";
const C = pres.SchemeColor;
const FOOT = "第三部分　鏈上資料實證｜最後通牒賽局視角下的 MEV 分潤分析｜第四組";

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
const SEC = "鏈上資料實證";
pres.addSection({ title: SEC });

// ================= 1. 人物關係 =================
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: SEC });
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
  T(s, "區塊價值", { x: 0.5, y: 2.9, w: 1.3, h: 0.36, fontSize: 13, bold: true, valign: "middle" });
  T(s, "Builder 收到的全部", { x: 0.5, y: 3.26, w: 1.3, h: 0.36, fontSize: 10, color: C.accent5 });
  block(s, "得標價：Builder 付給 Proposer（中位數 64%）", 1.9, 2.92, 4.864, 0.68, C.accent3, { fontSize: 13 });
  block(s, "Builder 留下（毛額）", 6.764, 2.92, 2.736, 0.68, C.accent1, { fontSize: 13 });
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
  s.addNotes(note("35 秒", "前面講的是理論，這一部分拿真實的鏈上資料來檢驗。先把人物關係講清楚。\n一個區塊的產生有四個角色。Searcher 找賺錢的機會，把交易連同小費交給 Builder。Builder 把交易組成區塊，然後出價，意思是「這次用我的區塊，我付你這麼多」，而且很多家同時出價。relay 是中間的拍賣場，把最高的出價交給 Proposer，出價資料是公開的，我們的資料就是從這裡抓的。Proposer 是這 12 秒輪到出塊的驗證者，軟體會自動選最高出價。\n錢的流向：手續費和小費都進到 Builder 手上，這個總數叫區塊價值。Builder 把其中一部分付給 Proposer，叫得標價。得標價除以區塊價值，就是 Proposer 分潤比例。\n最容易搞混的地方：對應到最後通牒賽局，提議者是 Builder，回應者是 Proposer，名字剛好相反。"));
}

// ================= 2. 資料與量法 =================
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: SEC });
  s.addText("資料：14 天的公開出價，每個區塊算三個數字", { placeholder: "title" });
  const stats = [
    { big: "14 天", lab: "2026/11/4 – 11/18\n7 個 relay 的公開資料" },
    { big: "92,587", lab: "個經 MEV-Boost\n成交的區塊" },
    { big: "1,000", lab: "個抽樣區塊看全部出價\n每個約 5,400 筆" },
    { big: "21 家", lab: "每個區塊出價的\nBuilder 數（中位數）" },
  ];
  stats.forEach((st, i) => {
    const x = 0.5 + (i % 2) * 2.0;
    const y = 1.3 + Math.floor(i / 2) * 1.4;
    card(s, x, y, 1.85, 1.25, C.background1);
    T(s, st.big, { x: x + 0.12, y: y + 0.1, w: 1.65, h: 0.5, fontSize: 22, bold: true, color: C.accent1, valign: "middle" });
    T(s, st.lab, { x: x + 0.12, y: y + 0.62, w: 1.65, h: 0.55, fontSize: 10, color: C.accent5 });
  });
  T(s, "得標很集中（Titan 53%、前三家 84%），但每個區塊都有很多家在搶。", { x: 0.5, y: 4.15, w: 3.85, h: 0.8, fontSize: 13, bold: true, valign: "middle" });

  const ms = [
    { t: "得標價", c: C.accent3, d: "relay 公布的、得標的 Builder 付給 Proposer 的金額。" },
    { t: "對手最高出價", c: C.accent2, d: "得標當下，其他 Builder 仍有效的最高出價。用來估計第二名的價值。" },
    { t: "區塊價值", c: C.accent1, d: "Builder 錢包在這個區塊多了多少，加回付出的得標價。用來估計第一名的價值。" },
  ];
  ms.forEach((m, i) => {
    const y = 1.3 + i * 1.02;
    card(s, 4.75, y, 4.75, 0.9, C.background2, { shadow: false });
    pill(s, m.t, 4.9, y + 0.25, 1.55, 0.4, m.c, { fontSize: 12 });
    T(s, m.d, { x: 6.6, y, w: 2.8, h: 0.9, fontSize: 11, valign: "middle" });
  });
  T(s, [
    { text: "對手最高出價 ÷ 得標價", options: { bold: true, color: C.accent2 } },
    { text: "　→ 發現一", options: { breakLine: true } },
    { text: "得標價 ÷ 區塊價值 = Proposer 分潤比例", options: { bold: true, color: C.accent3 } },
    { text: "　→ 發現二" },
  ], { x: 4.75, y: 4.4, w: 4.75, h: 0.6, fontSize: 12, valign: "middle" });
  s.addNotes(note("40 秒", "資料全部是公開的。我們抓了 11 月 4 號到 18 號共 14 天、7 個 relay，一共 92,587 個成交的區塊。再隨機抽 1,000 個，把每個區塊的全部出價抓下來，一個區塊大約有 5,400 筆。\n得標很集中，Titan 一家 53%，前三家 84%。但每個區塊有出價的 Builder 中位數是 21 家，也就是每個區塊都有很多家在搶。\n右邊是每個區塊算的三個數字。得標價，relay 直接公布。對手最高出價，是得標當下其他 Builder 還有效的最高出價，用來估計第二名的價值。區塊價值，是去鏈上查 Builder 的錢包在這個區塊前後多了多少，再加回付出去的得標價，用來估計第一名的價值。\n有了這三個數字就能算兩個比值，分別對應接下來的兩個發現。\n（備用：每家 Builder 只算最後一筆出價，因為出價可以改低；同一家的多把金鑰合併，79 把歸成 26 家。）"));
}

// ================= 3. 發現一 =================
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: SEC });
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
  T(s, "只用出價清單完整的 relay，在同一個 relay 內比較。每格寬 0.02，標的是下限。", { x: 4.4, y: 4.7, w: 5.1, h: 0.3, fontSize: 10, color: C.accent5 });
  s.addNotes(note("50 秒", "第一個發現。理論說第一名只要比第二名多出一點點就贏，所以得標價應該貼著對手的最高出價，兩者的比值應該是 1。\n這裡我們只用出價清單完整的三個 relay，bloXroute、Flashbots、Agnostic，而且只在同一個 relay 裡面比，一共 347 個區塊。另外兩個大的 relay 每個區塊最多只給 500 筆出價，清單不完整，所以不用。\n結果中位數是 0.993，也就是得標價只比對手最高出價高不到 1%。67% 的區塊兩者差距在 5% 以內。對手不到得標價一半、也就是接近最後通牒的區塊，只有 0.9%。\n右邊的分布圖可以看到，大多數都擠在 1 附近。\n所以價格是競爭決定的，得標價幾乎就是第二名願意出的價。\n（備用：仍有大約一成的區塊對手比得標價高 1% 以上，推測是出價送達和 Proposer 選定之間有時間差。如果把七個 relay 全部用上，是 697 個區塊、中位數 0.9997，結論一樣。）"));
}

// ================= 4. 發現二 =================
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: SEC });
  s.addText("發現二：但 Proposer 分潤比例只有 64%", { placeholder: "title" });
  // 左上：例子
  const X0 = 2.1, U = 0.035;
  T(s, "第一名的 Builder\n能賺到", { x: 0.5, y: 1.28, w: 1.5, h: 0.5, fontSize: 11, valign: "middle" });
  block(s, "100", X0, 1.28, 100 * U, 0.5, C.accent1, { fontSize: 16 });
  T(s, "第二名的 Builder\n能賺到", { x: 0.5, y: 1.9, w: 1.5, h: 0.5, fontSize: 11, valign: "middle" });
  block(s, "64", X0, 1.9, 64 * U, 0.5, C.accent2, { fontSize: 16 });
  T(s, "結果：第一名出\n64 多一點就贏", { x: 0.5, y: 2.65, w: 1.5, h: 0.5, fontSize: 11, bold: true, valign: "middle" });
  block(s, "Proposer 拿 64", X0, 2.65, 64 * U, 0.5, C.accent3, { fontSize: 13 });
  block(s, "留下 36", X0 + 64 * U, 2.65, 36 * U, 0.5, C.accent1, { fontSize: 12 });
  s.addShape(pres.shapes.LINE, { x: X0 + 64 * U, y: 1.2, w: 0, h: 2.03, line: { color: H.accent5, width: 1, dashType: "dash" }, objectName: nm("guide") });
  // 左下：各 Builder
  T(s, "各 Builder 得標時的 Proposer 分潤比例（中位數）", { x: 0.5, y: 3.45, w: 5.1, h: 0.3, fontSize: 11, color: C.accent5, valign: "middle" });
  const bs = [
    { n: "Titan\n市占第 1", v: "58%" },
    { n: "Quasar\n市占第 2", v: "77%" },
    { n: "bombora", v: "90%" },
    { n: "Builder+\n倒貼", v: "108%" },
  ];
  bs.forEach((b, i) => {
    const x = 0.5 + i * 1.3;
    card(s, x, 3.8, 1.2, 1.15, C.background2, { shadow: false });
    T(s, b.v, { x, y: 3.88, w: 1.2, h: 0.55, fontSize: 20, bold: true, color: C.accent3, align: "center", valign: "middle" });
    T(s, b.n, { x: x + 0.05, y: 4.43, w: 1.1, h: 0.45, fontSize: 10, color: C.accent5, align: "center", valign: "middle" });
  });
  // 右
  T(s, "Proposer 分潤比例（中位數，855 個區塊）", { x: 6.1, y: 1.3, w: 3.4, h: 0.35, fontSize: 12, color: C.accent5 });
  T(s, "64%", { x: 6.1, y: 1.6, w: 3.4, h: 0.9, fontSize: 54, bold: true, color: C.accent3, valign: "middle" });
  T(s, [
    { text: "和發現一不矛盾：", options: { bold: true, breakLine: true } },
    { text: "競爭只把價格推到第二名的水準；第一名領先的那一段不用吐出來。", options: { breakLine: true } },
    { text: "市占越大的 Builder，留下越多。" },
  ], { x: 6.1, y: 2.6, w: 3.4, h: 1.45, fontSize: 13, paraSpaceAfter: 4 });
  card(s, 6.1, 4.15, 3.4, 0.8, C.background2, { shadow: false });
  T(s, "注意：Builder 留下的是毛額，事後退給訂單流提供者的部分量不到。", { x: 6.25, y: 4.15, w: 3.1, h: 0.8, fontSize: 12, valign: "middle", color: C.accent4 });
  s.addNotes(note("55 秒", "第二個發現比較意外。既然價格貼著第二名，Proposer 應該拿很多才對。但 Proposer 分潤比例，也就是得標價除以區塊價值，中位數只有 64%。\n用左上角的例子說明為什麼不矛盾。假設第一名的 Builder 這個區塊能賺 100，第二名只能賺 64，因為有些交易只送給第一名。第二名最多出到 64，第一名出 64 多一點就贏。所以得標價貼著第二名，這是發現一；Proposer 拿 64、第一名留下 36，分潤比例 64%，這是發現二。競爭只會把價格推到第二名的水準，第一名領先的那一段不用吐出來。\n左下角是不同 Builder 的差別：市占第一的 Titan 得標時，Proposer 只拿 58%；Quasar 是 77%；小的 bombora 交出 90%；Builder+ 超過 100%，是在倒貼搶市占。\n為什麼第一名能領先這麼多，我們推測是獨家訂單流，但沒有直接驗證。\n一定要提醒：Builder 留下的三成多是毛額，事後退給訂單提供者的部分量不到，不能說 Builder 賺三成。"));
}

// ================= 5. 小結 =================
{
  const s = pres.addSlide({ masterName: "CLOSING_DARK", sectionTitle: SEC });
  s.addText("小結：四個預測的結果，與三個限制", { placeholder: "title" });
  const res = [
    { p: "得標價 ≈ 對手最高出價", r: "成立", d: "比值中位數 0.993（完整的 relay）", c: C.accent3 },
    { p: "對手越強，分潤比例越高", r: "方向成立", d: "但中位數只有 64%；家數與集中度看不出影響", c: C.accent2 },
    { p: "外部選項很少決定價格", r: "成立，但敏感", d: "約 3.7% 的區塊；外部選項是估計值", c: C.accent2 },
    { p: "鏈上看不到公平偏好", r: "成立", d: "分潤低於 20% 的區塊（2.1%）照樣被採用", c: C.accent3 },
  ];
  res.forEach((r, i) => {
    const y = 1.35 + i * 0.9;
    num(s, i + 1, 0.5, y + 0.1, C.accent1);
    T(s, r.p, { x: 1.1, y, w: 3.0, h: 0.34, fontSize: 14, bold: true, color: C.background1, valign: "middle" });
    T(s, r.d, { x: 1.1, y: y + 0.34, w: 4.4, h: 0.3, fontSize: 11, color: C.background2, valign: "middle" });
    pill(s, r.r, 4.15, y + 0.03, 1.15, 0.3, r.c, { fontSize: 11 });
  });
  card(s, 5.8, 1.35, 3.7, 2.75, H.dk2, { shadow: false });
  T(s, "要記得的限制", { x: 6.0, y: 1.5, w: 3.3, h: 0.35, fontSize: 14, bold: true, color: C.background1 });
  T(s, [
    { text: "Builder 留下的三成多是毛額，退給訂單流提供者的部分量不到。", options: { bullet: true, breakLine: true } },
    { text: "發現一只用出價清單完整的 3 個 relay（347 個區塊）；另外兩個大 relay 的清單被截斷，沒有使用。", options: { bullet: true, breakLine: true } },
    { text: "只有 14 天；145 個抽樣區塊量不到付款，已排除；外部選項 L 是估計值。", options: { bullet: true } },
  ], { x: 6.0, y: 1.9, w: 3.3, h: 2.1, fontSize: 12, color: C.background2, paraSpaceAfter: 8 });
  T(s, "該監測的是第一名和第二名的差距，不是 Builder 有幾家。", { x: 5.8, y: 4.25, w: 3.7, h: 0.7, fontSize: 14, bold: true, color: C.background1, valign: "middle" });
  s.addNotes(note("30 秒", "總結這一部分，理論給的四個預測：\n第一，得標價貼著對手最高出價，成立。\n第二，對手越強分潤越高，方向成立，但 Proposer 分潤比例中位數只有 64%。我們也用迴歸看過，Builder 的家數和市場集中度都看不出影響，有影響的是對手的強度。\n第三，Proposer 自己建塊這個外部選項，大約只在 3.7% 的區塊可能決定價格；但這是估計值，假設改一下結論就會變。\n第四，分潤低於兩成的區塊照樣被採用，鏈上看不到公平偏好。\n三個限制：Builder 留下的是毛額；發現一只用了出價清單完整的三個 relay；資料只有 14 天。\n所以該監測的是第一名和第二名的差距，不是 Builder 有幾家。接下來交給周家釩。"));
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
