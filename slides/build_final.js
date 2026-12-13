// 產生期末簡報：report/MEV_最後通牒賽局_期末簡報.pptx（不指定講者，約 10 分鐘）
// 用法：cd slides && npm install && node build_final.js
// 顏色一律用色碼（不用佈景主題代號，避免 PowerPoint 套預設主題後變色）
// 數字出處：report/report.md 與 results/*.json（每張講稿末尾標註）
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");

const SKILL_THEME = process.env.PPTX_APPLY_THEME; // 選用：套用佈景主題色的工具路徑
const OUT = path.join(__dirname, "..", "report", "MEV_最後通牒賽局_期末簡報.pptx");
const hist = JSON.parse(fs.readFileSync(path.join(__dirname, "hist.json"), "utf8"));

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
    accent6: "2E6FBF", // 藍：Searcher
    hlink: "5B3FA8", folHlink: "7C8098",
  },
};
const H = THEME.colors;

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9"; // 10 x 5.625 吋
pres.theme = { headFontFace: FONT, bodyFontFace: FONT };
pres.title = "最後通牒賽局視角下的 MEV 分潤分析";
pres.author = "區塊鏈導論 第四組";
const C = pres.SchemeColor;
const FOOT = "最後通牒賽局視角下的 MEV 分潤分析｜第四組";

pres.defineSlideMaster({
  title: "TITLE_DARK",
  background: { color: H.dk1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 1.5, w: 8.8, h: 1.5, fontFace: FONT, fontSize: 38, bold: true, color: H.lt1, align: "left", valign: "top", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.6, y: 3.2, w: 8.8, h: 0.9, fontFace: FONT, fontSize: 18, color: H.lt2, align: "left", valign: "top", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: H.lt1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.3, w: 9.0, h: 0.75, fontFace: FONT, fontSize: 28, bold: true, color: H.dk1, align: "left", valign: "middle", margin: 0 }, text: "" } },
    { text: { text: FOOT, options: { x: 0.5, y: 5.2, w: 6, h: 0.3, fontFace: FONT, fontSize: 10, color: H.accent5, margin: 0, isTextBox: true } } },
  ],
  slideNumber: { x: 9.0, y: 5.2, w: 0.5, h: 0.3, fontFace: FONT, fontSize: 10, color: H.accent5, align: "right" },
});
pres.defineSlideMaster({
  title: "CLOSING_DARK",
  background: { color: H.dk1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.35, w: 9.0, h: 0.8, fontFace: FONT, fontSize: 28, bold: true, color: H.lt1, align: "left", valign: "middle", margin: 0 }, text: "" } },
  ],
  slideNumber: { x: 9.0, y: 5.2, w: 0.5, h: 0.3, fontFace: FONT, fontSize: 10, color: H.accent5, align: "right" },
});

// ---------- 小工具 ----------
let _n = 0;
const nm = (p) => `${p}-${++_n}`;
function T(slide, text, o) {
  slide.addText(text, { fontFace: FONT, fontSize: 14, color: H.dk1, margin: 0, valign: "top", isTextBox: true, objectName: nm("text"), ...o });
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
    fontFace: FONT, fontSize: o.fontSize || 14, bold: true, color: o.color || H.lt1, align: "center", valign: "middle", margin: 0,
    objectName: nm("pill"),
  });
}
function arrow(slide, x1, y, x2, color) {
  slide.addShape(pres.shapes.LINE, { x: x1, y, w: x2 - x1, h: 0, line: { color: color || H.accent5, width: 2, endArrowType: "triangle" }, objectName: nm("arrow") });
}
function num(slide, n, x, y, fill) {
  slide.addText(String(n), { shape: pres.shapes.OVAL, x, y, w: 0.42, h: 0.42, fill: { color: fill }, line: { color: fill, width: 0 }, fontFace: FONT, fontSize: 14, bold: true, color: H.lt1, align: "center", valign: "middle", margin: 0, objectName: nm("num") });
}
const chartBase = () => ({
  catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", titleFontFace: "+mn-lt",
  catAxisLabelColor: H.dk1, valAxisLabelColor: H.accent5, dataLabelColor: H.dk1, titleColor: H.dk1,
  catAxisLabelFontSize: 11, valAxisLabelFontSize: 10, dataLabelFontSize: 11, titleFontSize: 13,
  valGridLine: { color: "E3E0EE", size: 0.75 }, catGridLine: { style: "none" },
  showLegend: false, showTitle: true,
});

// ---------- 講稿（不指定講者） ----------
const note = (sec, script) => `【建議時間】${sec}\n\n${script}`;

// ================= 1. 封面 =================
pres.addSection({ title: "開場" });
{
  const s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "開場" });
  s.addText("最後通牒賽局視角下的\nMEV 分潤分析", { placeholder: "title" });
  s.addText("區塊鏈導論　第四組｜鄧杰修、曾士育、林玎揚、周家釩", { placeholder: "body" });
  pill(s, "Searcher", 0.6, 4.35, 1.5, 0.5, H.accent6);
  arrow(s, 2.2, 4.6, 2.9, H.lt2);
  pill(s, "Builder", 3.0, 4.35, 1.5, 0.5, H.accent1);
  arrow(s, 4.6, 4.6, 5.3, H.lt2);
  pill(s, "Proposer", 5.4, 4.35, 1.5, 0.5, H.accent3);
  T(s, "一個區塊賺到的錢，怎麼分？", { x: 7.1, y: 4.4, w: 2.6, h: 0.4, fontSize: 14, color: H.lt2, valign: "middle" });
  s.addNotes(note("15 秒", "大家好，我們是第四組。我們用「最後通牒賽局」這個經典的談判模型，來看以太坊上一個區塊賺到的錢，是怎麼在 Searcher、Builder、Proposer 之間分的。"));
}

// ================= 2. 立場與結論 =================
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "開場" });
  s.addText("我們站在維護者這邊：MEV 有多少分給驗證者？", { placeholder: "title" });
  card(s, 0.5, 1.2, 9.0, 0.9, H.lt2, { shadow: false });
  T(s, [
    { text: "立場　", options: { bold: true, color: H.accent3 } },
    { text: "驗證者把區塊交給 Builder，拿到的錢約是自己建塊的 " },
    { text: "2.5 倍", options: { bold: true, color: H.accent3 } },
    { text: "。MEV 是維護者的重要收入，我們研究它有多少能透過競爭分給維護者。" },
  ], { x: 0.75, y: 1.2, w: 8.5, h: 0.9, fontSize: 15, valign: "middle" });
  const cards = [
    { tag: "理論", color: H.accent1, big: "第二名", desc: "得標價等於第二名 Builder 願意出的價，不看家數" },
    { tag: "資料", color: H.accent2, big: "0.9997", desc: "對手最高出價 ÷ 得標價的中位數，價格貼著第二名" },
    { tag: "但是", color: H.accent4, big: "64%", desc: "Proposer 只拿到區塊價值的 64%，第一名留三成多" },
    { tag: "原因", color: H.accent3, big: "不是 MEV", desc: "MEV 為主的區塊反而分最多；差距推測來自私有訂單流" },
  ];
  cards.forEach((c, i) => {
    const x = 0.5 + i * 2.3;
    card(s, x, 2.35, 2.1, 2.6, H.lt1);
    pill(s, c.tag, x + 0.2, 2.55, 0.9, 0.34, c.color, { fontSize: 12 });
    T(s, c.big, { x: x + 0.15, y: 3.0, w: 1.85, h: 0.65, fontSize: 24, bold: true, color: c.color, valign: "middle" });
    T(s, c.desc, { x: x + 0.2, y: 3.75, w: 1.75, h: 1.1, fontSize: 12 });
  });
  s.addNotes(note("45 秒", "先講立場和結論。\n我們站在維護區塊鏈的驗證者這一邊。驗證者把區塊外包給專業的 Builder，拿到的錢大約是自己建塊的 2.5 倍，所以 MEV 是維護者的重要收入。我們研究的是：這份價值有多少能分到維護者手上。\n結論四句話：第一，理論上 Proposer 拿到的是第二名 Builder 願意出的價。第二，資料上，得標價和對手出價的比值是 0.9997，理論成立。第三，但 Proposer 只拿到 64%，第一名 Builder 留下三成多。第四，我們把一萬個區塊的交易逐筆分類，發現讓第一名領先的不是 MEV，MEV 多的區塊反而競爭最激烈；差距推測來自私下只送給特定 Builder 的一般交易。\n（出處：report.md 3.5 節、3.3 節、3.4 節、第四部分）"));
}

// ================= 3. 最後通牒賽局 =================
pres.addSection({ title: "模型與公平偏好" });
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "模型與公平偏好" });
  s.addText("最後通牒賽局：理論說全拿，人卻會分一半", { placeholder: "title" });
  pill(s, "提議者", 0.5, 1.45, 1.5, 0.6, H.accent1);
  arrow(s, 2.1, 1.75, 3.9, H.accent5);
  T(s, "「給你 s，我留 V − s」", { x: 2.0, y: 1.3, w: 2.0, h: 0.35, fontSize: 12, align: "center", color: H.accent5 });
  pill(s, "回應者", 4.0, 1.45, 1.5, 0.6, H.accent3);
  card(s, 0.5, 2.5, 2.35, 1.3, H.lt2, { shadow: false });
  T(s, "接受", { x: 0.7, y: 2.62, w: 1.9, h: 0.35, fontSize: 14, bold: true, color: H.accent3 });
  T(s, "提議者拿 V − s\n回應者拿 s", { x: 0.7, y: 3.0, w: 1.9, h: 0.7, fontSize: 14 });
  card(s, 3.15, 2.5, 2.35, 1.3, H.lt2, { shadow: false });
  T(s, "拒絕", { x: 3.35, y: 2.62, w: 1.9, h: 0.35, fontSize: 14, bold: true, color: H.accent4 });
  T(s, "兩個人都拿 0", { x: 3.35, y: 3.0, w: 1.9, h: 0.7, fontSize: 14 });
  T(s, "只玩一次、不能討價還價。回應者只能說好或不好。", { x: 0.5, y: 4.1, w: 5.0, h: 0.6, fontSize: 14, color: H.accent5 });
  card(s, 6.0, 1.3, 3.5, 1.6, H.lt1);
  T(s, "理論預測回應者拿到", { x: 6.25, y: 1.42, w: 3.0, h: 0.35, fontSize: 14, color: H.accent5 });
  T(s, "≈ 0%", { x: 6.25, y: 1.8, w: 3.0, h: 0.95, fontSize: 44, bold: true, color: H.accent1, valign: "middle" });
  card(s, 6.0, 3.15, 3.5, 1.6, H.lt1);
  T(s, "真人實驗中的提議", { x: 6.25, y: 3.27, w: 3.0, h: 0.35, fontSize: 14, color: H.accent5 });
  T(s, "40–50%", { x: 6.25, y: 3.65, w: 3.0, h: 0.95, fontSize: 44, bold: true, color: H.accent2, valign: "middle" });
  T(s, "低於 20% 的提議常被拒絕（Güth et al., 1982）", { x: 6.0, y: 4.85, w: 3.5, h: 0.3, fontSize: 10, color: H.accent5 });
  s.addNotes(note("35 秒", "最後通牒賽局：有一筆錢 V，提議者決定分多少 s 給回應者。回應者只能接受或拒絕，拒絕兩個人都拿 0。\n理論上回應者有拿總比沒有好，所以提議者幾乎全拿。但真人實驗中，提議多半落在四到五成，低於兩成的常被拒絕，因為人會在乎公平。"));
}

// ================= 4. MEV 對應 =================
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "模型與公平偏好" });
  s.addText("MEV 是那塊餅，分餅就是鏈上版的最後通牒", { placeholder: "title" });
  const roles = [
    { name: "Searcher", color: H.accent6, desc: "找到賺錢機會\n（套利、清算）" },
    { name: "Builder", color: H.accent1, desc: "把交易組成區塊\n向 Proposer 出價" },
    { name: "Proposer", color: H.accent3, desc: "這 12 秒的出塊者\n（驗證者）選一個上鏈" },
  ];
  roles.forEach((r, i) => {
    const x = 0.5 + i * 3.4;
    pill(s, r.name, x, 1.3, 2.2, 0.6, r.color, { fontSize: 16 });
    T(s, r.desc, { x, y: 2.0, w: 2.2, h: 0.7, fontSize: 14, align: "center" });
    if (i < 2) {
      arrow(s, x + 2.3, 1.6, x + 3.3, H.accent5);
      T(s, "分多少？", { x: x + 2.2, y: 1.2, w: 1.2, h: 0.3, fontSize: 12, align: "center", color: H.accent2, bold: true });
    }
  });
  T(s, "和教科書不一樣的三件事", { x: 0.5, y: 3.0, w: 9, h: 0.4, fontSize: 16, bold: true });
  const diffs = [
    { t: "很多提議者", d: "每個區塊有很多家 Builder 同時出價" },
    { t: "回應者有外部選項", d: "Proposer 可以不理 Builder，自己建塊，拿到 L" },
    { t: "公開且重複", d: "出價公開、可以一直加價，每 12 秒一次" },
  ];
  diffs.forEach((d, i) => {
    const x = 0.5 + i * 3.1;
    card(s, x, 3.5, 2.8, 1.4, H.lt2, { shadow: false });
    num(s, i + 1, x + 0.2, 3.68, H.accent2);
    T(s, d.t, { x: x + 0.75, y: 3.68, w: 1.9, h: 0.42, fontSize: 15, bold: true, valign: "middle" });
    T(s, d.d, { x: x + 0.2, y: 4.2, w: 2.4, h: 0.6, fontSize: 13 });
  });
  s.addNotes(note("35 秒", "MEV 是靠排交易順序多賺到的錢，它就是要分的那塊餅。Searcher 找到機會，交給 Builder；Builder 把交易組成區塊，向 Proposer 出價；Proposer 只能用或不用，這就是最後通牒。我們主要研究 Builder 對 Proposer 這一層。\n和教科書不一樣的有三件事：很多家 Builder 同時出價、Proposer 可以自己建塊、出價公開而且每 12 秒重複一次。"));
}

// ================= 5. 模型三步 =================
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "模型與公平偏好" });
  s.addText("模型：每加一個條件，Proposer 就多拿一點", { placeholder: "title" });
  const steps = [
    { cond: "只有一家 Builder", pay: "0", why: "教科書版本：再少也得接受", y: 2.1, color: H.accent5 },
    { cond: "＋ 有外部選項 L", pay: "L", why: "至少要付到自己建塊能賺的錢", y: 1.75, color: H.accent3 },
    { cond: "＋ 多家 Builder 競爭", pay: "max(V₂, L)", why: "第二名最多出到 V₂，第一名只要比他高一點", y: 1.4, color: H.accent2 },
  ];
  steps.forEach((st, i) => {
    const x = 0.5 + i * 3.1;
    const h = 4.1 - st.y;
    card(s, x, st.y, 2.8, h, H.lt1);
    num(s, i + 1, x + 0.2, st.y + 0.18, st.color);
    T(s, st.cond, { x: x + 0.75, y: st.y + 0.18, w: 1.95, h: 0.42, fontSize: 14, bold: true, valign: "middle" });
    T(s, "得標價 =", { x: x + 0.2, y: st.y + 0.68, w: 2.4, h: 0.3, fontSize: 13, color: H.accent5 });
    T(s, st.pay, { x: x + 0.2, y: st.y + 0.95, w: 2.4, h: 0.5, fontSize: 26, bold: true, color: st.color, valign: "middle" });
    T(s, st.why, { x: x + 0.2, y: st.y + 1.5, w: 2.4, h: 0.45, fontSize: 12, color: H.accent5 });
  });
  card(s, 0.5, 4.35, 9.0, 0.65, H.dk1, { shadow: false });
  T(s, [{ text: "得標價 = 第二名的價值。", options: { bold: true, color: H.accent2 } }, { text: "重點不是 Builder 有幾家，而是第二名有多強。", options: { color: H.lt1 } }], { x: 0.75, y: 4.35, w: 8.5, h: 0.65, fontSize: 15, valign: "middle" });
  s.addNotes(note("55 秒", "模型分三步。V1 是第一名 Builder 的區塊價值，V2 是第二名的。\n第一步，只有一家 Builder、Proposer 沒有外部選項：教科書的最後通牒，得標價是 0。\n第二步，Proposer 可以自己建塊賺到 L：Builder 至少要付 L，也只付剛好 L。\n第三步，多家 Builder 競爭：第二名最多出到 V2，第一名只要比他高一點就贏，所以得標價是 V2 和 L 取大的。MEV-Boost 的出價公開、可以加價，像公開喊價的拍賣，所以這個結果不需要假設大家知道彼此的價值。\n重點：Proposer 分多少，看第二名有多強。第二名跟第一名差不多，Proposer 幾乎全拿；第二名很弱，就退回最後通牒。\n（出處：report.md 命題 1–3）"));
}

// ================= 6. 公平偏好 =================
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "模型與公平偏好" });
  s.addText("公平偏好：有競爭時就不重要了", { placeholder: "title" });
  T(s, "在乎公平的回應者，會拒絕太低的出價", { x: 0.5, y: 1.3, w: 4.2, h: 0.4, fontSize: 16, bold: true });
  T(s, "Fehr–Schmidt 模型：吃虧會不舒服，程度用 α 表示。接受的最低門檻是", { x: 0.5, y: 1.75, w: 4.2, h: 0.6, fontSize: 14 });
  card(s, 0.5, 2.45, 4.2, 0.75, H.lt2, { shadow: false });
  T(s, "門檻 = α ÷ (1 + 2α) × V", { x: 0.5, y: 2.45, w: 4.2, h: 0.75, fontSize: 20, bold: true, color: H.accent1, align: "center", valign: "middle" });
  s.addTable(
    [
      [{ text: "在乎程度 α", options: { bold: true, color: H.lt1, fill: { color: H.accent1 } } }, { text: "0.5", options: { bold: true, color: H.lt1, fill: { color: H.accent1 } } }, { text: "1", options: { bold: true, color: H.lt1, fill: { color: H.accent1 } } }, { text: "4", options: { bold: true, color: H.lt1, fill: { color: H.accent1 } } }],
      ["最低要拿到", "25%", "33%", "44%"],
    ],
    { x: 0.5, y: 3.4, w: 4.2, colW: [1.8, 0.8, 0.8, 0.8], rowH: 0.4, fontFace: FONT, fontSize: 14, color: H.dk1, align: "center", valign: "middle", border: { type: "solid", color: "D9D4EA", pt: 0.75 }, objectName: nm("table") }
  );
  T(s, "門檻永遠不到一半。只要第二名的價值超過第一名的一半，公平偏好就沒有作用。", { x: 0.5, y: 4.35, w: 4.2, h: 0.65, fontSize: 14, color: H.accent5 });
  s.addChart(pres.charts.BAR, [{ name: "公平門檻有作用的機率", labels: ["1 家", "2 家", "3 家", "5 家", "10 家"], values: [100, 33.3, 11.2, 1.2, 0.0] }], {
    x: 5.1, y: 1.25, w: 4.4, h: 3.75, barDir: "col", chartColors: [H.accent1], ...chartBase(),
    title: "公平門檻真的有作用的機率（α = 1，%）", showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", valAxisMinVal: 0, valAxisMaxVal: 110, valAxisHidden: true, barGapWidthPct: 60,
    objectName: nm("chart"),
  });
  s.addNotes(note("45 秒", "實驗告訴我們人會在乎公平，所以我們把 Fehr 和 Schmidt 1999 年的公平偏好模型加進來。吃虧會不舒服，程度用 alpha 表示；回應者能接受的最低門檻是 alpha 除以 1 加 2 alpha 乘上 V，alpha 是 0.5 時要 25%，alpha 是 4 時要 44%。\n重點是門檻永遠不到一半。加上競爭以後，只要第二名的價值超過第一名的一半，競爭價格就已經比公平門檻高，公平偏好完全沒作用。右邊的模擬：一家 Builder 時門檻一定有作用，五家時剩 1%，十家就是 0。\n（出處：report.md 命題 5–8、results/model_check.json）"));
}

// ================= 7. 三股力量 =================
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "模型與公平偏好" });
  s.addText("三股力量，最強的那個決定得標價", { placeholder: "title" });
  T(s, "得標價 = max(", { x: 0.2, y: 1.3, w: 2.5, h: 0.6, fontSize: 21, bold: true, valign: "middle", align: "right" });
  pill(s, "競爭 V₂", 2.85, 1.3, 1.7, 0.6, H.accent2, { fontSize: 16 });
  pill(s, "外部選項 L", 4.75, 1.3, 1.7, 0.6, H.accent3, { fontSize: 16 });
  pill(s, "公平門檻", 6.65, 1.3, 1.7, 0.6, H.accent1, { fontSize: 16 });
  T(s, ")", { x: 8.45, y: 1.3, w: 0.4, h: 0.6, fontSize: 24, bold: true, valign: "middle" });
  const forces = [
    { t: "競爭", c: H.accent2, d: "第二名的 Builder 願意出多少\n鏈上通常是這個最大" },
    { t: "外部選項", c: H.accent3, d: "Proposer 自己建塊能賺多少\n競爭消失時的最後防線" },
    { t: "公平門檻", c: H.accent1, d: "回應者覺得太少就拒絕\n鏈上由程式自動選最高價" },
  ];
  forces.forEach((f, i) => {
    const x = 0.5 + i * 3.1;
    card(s, x, 2.2, 2.8, 1.25, H.lt2, { shadow: false });
    T(s, f.t, { x: x + 0.2, y: 2.3, w: 2.4, h: 0.35, fontSize: 15, bold: true, color: f.c });
    T(s, f.d, { x: x + 0.2, y: 2.68, w: 2.4, h: 0.7, fontSize: 13 });
  });
  T(s, "要拿資料檢驗的四件事", { x: 0.5, y: 3.7, w: 9, h: 0.35, fontSize: 15, bold: true });
  const preds = ["得標價 ≈ 對手最高出價", "對手越強，Proposer 分得越多", "外部選項很少是決定得標價的因素", "鏈上看不到公平偏好的痕跡"];
  preds.forEach((p, i) => {
    const x = 0.5 + (i % 2) * 4.6;
    const y = 4.15 + Math.floor(i / 2) * 0.48;
    num(s, i + 1, x, y, H.dk2);
    T(s, p, { x: x + 0.55, y, w: 3.9, h: 0.42, fontSize: 14, valign: "middle" });
  });
  s.addNotes(note("30 秒", "整理成一條式子：得標價等於競爭、外部選項、公平門檻三者取最大。在 Builder 互相競爭的市場，競爭這一項最大。反過來說，競爭消失時，鏈上沒有公平偏好可以保護 Proposer，只剩自己建塊。\n由此得到四個可以用資料檢驗的預測。"));
}

// ================= 8. 資料 =================
pres.addSection({ title: "鏈上資料實證" });
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "鏈上資料實證" });
  s.addText("資料：14 天、92,587 個區塊的公開出價", { placeholder: "title" });
  const stats = [
    { big: "14 天", lab: "2026/11/4 – 11/18\n7 個 relay 的公開資料" },
    { big: "92,587", lab: "個經 MEV-Boost 成交的\n區塊，全部算分潤" },
    { big: "10,000", lab: "個抽樣區塊看全部出價\n並逐筆分類交易" },
    { big: "21 家", lab: "每個區塊出價的\nBuilder 數（中位數）" },
  ];
  stats.forEach((st, i) => {
    const x = 0.5 + (i % 2) * 2.3;
    const y = 1.3 + Math.floor(i / 2) * 1.85;
    card(s, x, y, 2.1, 1.65, H.lt1);
    T(s, st.big, { x: x + 0.15, y: y + 0.15, w: 1.8, h: 0.6, fontSize: 26, bold: true, color: H.accent1, valign: "middle" });
    T(s, st.lab, { x: x + 0.15, y: y + 0.8, w: 1.8, h: 0.75, fontSize: 12, color: H.accent5 });
  });
  s.addChart(pres.charts.BAR, [{ name: "得標市占", labels: ["Titan", "Quasar", "BuilderNet", "Eureka", "bombora"], values: [53.0, 18.4, 12.7, 7.6, 3.3] }], {
    x: 5.3, y: 1.25, w: 4.2, h: 3.1, barDir: "col", chartColors: [H.accent1], ...chartBase(),
    title: "得標 Builder 的市占（%）", showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", valAxisMinVal: 0, valAxisMaxVal: 60, valAxisHidden: true, barGapWidthPct: 60,
    objectName: nm("chart"),
  });
  T(s, "得標很集中（前三家 84%），但每個區塊都有很多家在搶。", { x: 5.3, y: 4.45, w: 4.2, h: 0.55, fontSize: 14, bold: true });
  s.addNotes(note("40 秒", "資料全部公開。我們抓了 11 月 4 日到 18 日共 14 天、7 個 relay 的 92,587 個成交區塊，全部都算了分潤；再隨機抽 10,000 個區塊，抓下所有出價，也把區塊裡每一筆交易抓下來分類。\n右邊是得標市占：Titan 一家 53%，前三家 84%，非常集中。但每個區塊有出價的 Builder 中位數是 21 家。得標集中，可是每個區塊都有很多家在搶，正好對應模型說的：要看第二名多強，不是看家數。\n（出處：report.md 3.1、3.2、5.1 節）"));
}

// ================= 9. 發現一 =================
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "鏈上資料實證" });
  s.addText("發現一：得標價幾乎等於對手最高出價", { placeholder: "title" });
  T(s, "對手最高出價 ÷ 得標價（中位數）", { x: 0.5, y: 1.3, w: 3.6, h: 0.35, fontSize: 14, color: H.accent5 });
  T(s, "0.9997", { x: 0.5, y: 1.65, w: 3.6, h: 1.0, fontSize: 54, bold: true, color: H.accent2, valign: "middle" });
  const rows = [
    { v: "73%", d: "的區塊，兩者差距在 5% 以內" },
    { v: "0.4%", d: "的區塊，對手不到得標價一半（接近最後通牒）" },
  ];
  rows.forEach((r, i) => {
    const y = 2.9 + i * 0.95;
    card(s, 0.5, y, 3.6, 0.8, H.lt2, { shadow: false });
    T(s, r.v, { x: 0.65, y, w: 1.05, h: 0.8, fontSize: 20, bold: true, color: H.accent1, valign: "middle" });
    T(s, r.d, { x: 1.75, y, w: 2.25, h: 0.8, fontSize: 13, valign: "middle" });
  });
  s.addChart(pres.charts.BAR, [{ name: "區塊數", labels: hist.labels, values: hist.counts }], {
    x: 4.4, y: 1.25, w: 5.1, h: 3.4, barDir: "col", chartColors: [H.accent2], ...chartBase(),
    title: `對手最高出價 ÷ 得標價（${hist.n} 個區塊；每格寬 0.02，標下界）`, showValue: false, valAxisHidden: false, barGapWidthPct: 20, valAxisMinVal: 0, catAxisLabelFontSize: 9, catAxisLabelRotate: 0,
    objectName: nm("chart"),
  });
  T(s, "模型預測比值 = 1。10,000 個區塊重算：0.9997、73.1%，幾乎不變。", { x: 4.4, y: 4.7, w: 5.1, h: 0.3, fontSize: 11, color: H.accent5 });
  s.addNotes(note("45 秒", "第一個預測：得標價應該貼近對手的最高出價。我們算「得標當下，其他 Builder 還有效的最高出價」除以得標價，模型預測是 1。\n結果中位數 0.9997，73% 的區塊差距在 5% 以內，接近最後通牒的只有 0.4%。樣本放大到 10,000 個區塊，數字幾乎不變。所以價格是競爭決定的。\n被問到時可補充：圖上大於 1 的部分是兩個 relay 出價清單被截斷在 500 筆；只用資料完整的 relay 重算，中位數 0.993，結論一樣。\n（出處：report.md 3.3、5.1 節）"));
}

// ================= 10. 發現二 =================
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "鏈上資料實證" });
  s.addText("發現二：但 Proposer 只拿到 64%", { placeholder: "title" });
  s.addChart(pres.charts.BAR, [{ name: "Proposer 分潤比例（中位數）", labels: ["Titan", "BuilderNet", "Eureka", "Quasar", "bombora", "Builder+"], values: [57.8, 61.9, 65.9, 76.7, 90.1, 108.2] }], {
    x: 0.5, y: 1.25, w: 5.3, h: 3.4, barDir: "col", chartColors: [H.accent3], ...chartBase(),
    title: "各 Builder 得標時的 Proposer 分潤比例（%）", showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", valAxisMinVal: 0, valAxisMaxVal: 125, valAxisHidden: true, barGapWidthPct: 60,
    objectName: nm("chart"),
  });
  T(s, "市占最大的 Titan 留下最多；小 Builder 幾乎全交出，甚至倒貼。", { x: 0.5, y: 4.7, w: 5.3, h: 0.3, fontSize: 11, color: H.accent5 });
  T(s, "Proposer 分潤比例（中位數）", { x: 6.2, y: 1.3, w: 3.3, h: 0.35, fontSize: 14, color: H.accent5 });
  T(s, "64%", { x: 6.2, y: 1.65, w: 3.3, h: 1.0, fontSize: 54, bold: true, color: H.accent3, valign: "middle" });
  T(s, [
    { text: "全部 79,758 個可算的區塊：仍是 64%。", options: { breakLine: true, bold: true } },
    { text: "比實驗室的四到五成高，但離 100% 還很遠：第一名的區塊比第二名願意出的價值高一截。" },
  ], { x: 6.2, y: 2.75, w: 3.3, h: 1.4, fontSize: 13, paraSpaceAfter: 6 });
  card(s, 6.2, 4.2, 3.3, 0.8, H.lt2, { shadow: false });
  T(s, "第一名憑什麼？下一段用交易分類回答。", { x: 6.35, y: 4.2, w: 3.0, h: 0.8, fontSize: 13, bold: true, valign: "middle", color: H.accent4 });
  s.addNotes(note("50 秒", "第二個發現：既然價格貼著第二名，Proposer 應該拿很多才對。但得標價除以區塊價值，中位數只有 64%。全部 79,758 個能算的區塊重算，也還是 64%。\n這和第一個發現不矛盾：價格等於第二名願意出的價，但第一名的區塊本身就比第二名值錢，第二名大約只有第一名的六成多。\n左圖是各 Builder 的差別：市占最大的 Titan，Proposer 只拿 58%；小 Builder 像 bombora 交出 90%，Builder+ 甚至倒貼。迴歸也顯示 Builder 家數和集中度不顯著，有解釋力的是對手出價強度和得標者是不是前兩大。\n另外兩個預測：外部選項只在約 4% 的區塊可能是決定因素；分潤低於 20% 的區塊照樣被採用，看不到公平偏好。\n被問到時補充：Builder 留下的三成多是毛額，事後退給訂單流提供者的部分量不到。\n（出處：report.md 3.4–3.6、5.1 節）"));
}

// ================= 11. MEV 來源（一） =================
pres.addSection({ title: "MEV 來源與 Builder 競爭" });
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "MEV 來源與 Builder 競爭" });
  s.addText("全部 MEV 依種類拆開：哪一種拉開差距？", { placeholder: "title" });
  const kinds = [
    { tag: "公開型", color: H.accent2, ex: "原子套利、三明治、清算", how: "Searcher 把同一筆送給多家 Builder", eff: "V₁、V₂ 一起變大\n→ 差距不變，Proposer 分得多" },
    { tag: "獨家型", color: H.accent4, ex: "疑似 CEX-DEX 套利", how: "只送給特定 Builder", eff: "只有 V₁ 變大\n→ 差距變大，退回最後通牒" },
  ];
  kinds.forEach((k, i) => {
    const y = 1.3 + i * 1.85;
    card(s, 0.5, y, 4.6, 1.65, H.lt1);
    pill(s, k.tag, 0.7, y + 0.18, 1.1, 0.36, k.color, { fontSize: 13 });
    T(s, k.ex, { x: 1.95, y: y + 0.18, w: 3.0, h: 0.36, fontSize: 13, bold: true, valign: "middle" });
    T(s, k.how, { x: 0.7, y: y + 0.65, w: 4.2, h: 0.3, fontSize: 12, color: H.accent5 });
    T(s, k.eff, { x: 0.7, y: y + 0.95, w: 4.2, h: 0.65, fontSize: 13 });
  });
  s.addChart(pres.charts.BAR, [{ name: "占 Builder 收入", labels: ["一般手續費", "清算", "原子套利", "三明治", "疑似 CEX-DEX", "意圖結算"], values: [67.3, 18.3, 10.1, 2.6, 1.5, 0.1] }], {
    x: 5.4, y: 1.25, w: 4.1, h: 3.3, barDir: "bar", chartColors: [H.accent1], ...chartBase(),
    title: "Builder 收入來源（%）", showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", valAxisMinVal: 0, valAxisMaxVal: 80, valAxisHidden: true, barGapWidthPct: 40, catAxisOrientation: "maxMin",
    objectName: nm("chart"),
  });
  T(s, "10,000 個區塊、約 291 萬筆交易逐筆分類；MEV 約占三分之一。", { x: 5.4, y: 4.6, w: 4.1, h: 0.4, fontSize: 12, color: H.accent5 });
  s.addNotes(note("50 秒", "前面的區塊價值已經包含全部 MEV，但只是一個總數。這一段把它拆開：10,000 個區塊、約 291 萬筆交易，每一筆都分類成三明治、原子套利、清算、意圖結算、疑似 CEX-DEX 套利，或一般交易。逐筆加總和前面量到的區塊價值對得上。\n右圖是 Builder 收入的來源：三分之二是一般手續費，MEV 約占三分之一；清算的比例很不穩，最大的一筆就占清算的一半。\n拆開後要問：哪一種錢會拉開第一名和第二名的差距？模型告訴我們，要看這筆錢是不是每家 Builder 都拿得到。公開型，例如套利、三明治、清算：Searcher 會把同一筆交易送給很多家 Builder，第一名和第二名一起變大，差距不變。獨家型，例如中心化交易所和鏈上之間的套利：只送給特定 Builder，只有第一名變大，差距拉開，就會退回最後通牒。\n（出處：report.md 4.1–4.3 節、results/ext_mev_types.json:20-63）"));
}

// ================= 12. MEV 來源（二） =================
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "MEV 來源與 Builder 競爭" });
  s.addText("結果相反：MEV 多的區塊，Proposer 分得更多", { placeholder: "title" });
  s.addChart(pres.charts.BAR, [{ name: "Proposer 分潤（中位數）", labels: ["一般手續費為主", "原子套利為主", "疑似 CEX-DEX 為主", "三明治為主"], values: [63.6, 70.1, 83.8, 88.9] }], {
    x: 0.5, y: 1.25, w: 5.0, h: 3.4, barDir: "col", chartColors: [H.accent3], ...chartBase(),
    title: "區塊價值主要來自…時的 Proposer 分潤（%）", showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", valAxisMinVal: 0, valAxisMaxVal: 100, valAxisHidden: true, barGapWidthPct: 50, catAxisLabelFontSize: 10,
    objectName: nm("chart"),
  });
  T(s, "區塊數：8,315／149／50／105", { x: 0.5, y: 4.7, w: 5.0, h: 0.3, fontSize: 11, color: H.accent5 });
  T(s, [
    { text: "MEV 是大家搶得到的", options: { bold: true, breakLine: true } },
    { text: "MEV 為主的區塊，第二名更接近第一名（對手出價 ÷ 區塊價值 0.81–0.87，一般手續費為主只有 0.65）。" },
  ], { x: 5.8, y: 1.3, w: 3.7, h: 1.5, fontSize: 13, paraSpaceAfter: 4 });
  card(s, 5.8, 2.9, 3.7, 1.15, H.lt2, { shadow: false });
  T(s, [
    { text: "線索：Quasar", options: { bold: true, color: H.accent1, breakLine: true } },
    { text: "贏了 19.6% 的區塊，卻只拿到 5% 的套利、1% 的三明治收入。" },
  ], { x: 5.95, y: 2.95, w: 3.45, h: 1.05, fontSize: 12, valign: "middle" });
  card(s, 5.8, 4.15, 3.7, 0.85, H.dk1, { shadow: false });
  T(s, "差距推測來自只送給特定 Builder 的一般交易（私有訂單流）", { x: 5.95, y: 4.15, w: 3.45, h: 0.85, fontSize: 12, bold: true, color: H.lt1, valign: "middle" });
  s.addNotes(note("60 秒", "結果和預測相反。左圖把區塊依「價值主要來自哪一類」分組：一般手續費為主的區塊，Proposer 只拿 64%；原子套利為主 70%；疑似 CEX-DEX 為主 84%；三明治為主 89%。\n原因是 MEV 多半大家都搶得到：MEV 為主的區塊，第二名的出價占區塊價值 0.81 到 0.87，一般手續費為主的只有 0.65。迴歸控制對手出價和得標者以後，MEV 占比越高，分潤仍越高。\n那差距從哪來？線索是 Quasar：它贏了將近兩成的區塊，卻幾乎沒有 MEV。我們推測，很多錢包和交易機器人把使用者的交易私下只送給特定 Builder，這才是第一名的優勢。這與 Gupta 等人 2023 年的論點一致。我們沒有交易池資料，所以這是推測。\n被問到時可補充：三明治收入有 43% 集中在兩家市占不到 4% 的小 Builder；Searcher 把利潤付給 Builder 的比例，三明治 85%、原子套利 28%。\n（出處：report.md 4.4–4.6 節、results/ext_mev_types.json:111-471）"));
}

// ================= 13. 擴展 =================
pres.addSection({ title: "擴展與結論" });
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "擴展與結論" });
  s.addText("同一個模型，套到別的拍賣也成立", { placeholder: "title" });
  s.addChart(pres.charts.BAR, [
    { name: "拍賣方拿到的比例", labels: ["前期\n2025/4–2026/2", "後期\n2026/3–9"], values: [55.2, 23.8] },
    { name: "最大一家的得標比例", labels: ["前期\n2025/4–2026/2", "後期\n2026/3–9"], values: [51.2, 62.3] },
  ], {
    x: 0.5, y: 1.25, w: 5.0, h: 3.4, barDir: "col", chartColors: [H.accent3, H.accent4], ...chartBase(),
    title: "Arbitrum Timeboost：一家獨大後（%）", showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0", valAxisMinVal: 0, valAxisMaxVal: 75, valAxisHidden: true, barGapWidthPct: 50,
    showLegend: true, legendPos: "b", legendFontFace: FONT, legendFontSize: 11,
    objectName: nm("chart"),
  });
  const ext = [
    { big: "= 第二名", c: H.accent2, d: "Arbitrum 的拍賣規則就是付第二高價；我們看了 177 萬筆公開出價（含落選者）" },
    { big: "4,654 ETH", c: H.accent3, d: "使用者不在研究範圍，只提一句：MEV-Share 已退給使用者這麼多" },
  ];
  ext.forEach((e, i) => {
    const y = 1.3 + i * 1.75;
    card(s, 5.8, y, 3.7, 1.55, H.lt1);
    T(s, e.big, { x: 6.0, y: y + 0.12, w: 3.3, h: 0.6, fontSize: 24, bold: true, color: e.c, valign: "middle" });
    T(s, e.d, { x: 6.0, y: y + 0.75, w: 3.3, h: 0.75, fontSize: 12 });
  });
  s.addNotes(note("40 秒", "我們把同一個模型套到其他地方。Arbitrum 鏈上的 Timeboost 每 60 秒拍賣一次交易優先權，規則就是付第二高價。前期拍賣方拿到最高出價的 55%；2026 年 3 月以後一家獨大，最大一家贏了 62% 的輪次，拍賣方的比例掉到 24%。方向符合模型：競爭變弱，就往最後通牒退。但我們不知道 3 月發生了什麼，所以只能說方向一致，不能說是因果。\n使用者不在我們的研究範圍，只提一句：MEV-Share 已經退給使用者 4,654 ETH。\n（出處：report.md 5.3、5.4 節）"));
}

// ================= 14. 結論 =================
{
  const s = pres.addSlide({ masterName: "CLOSING_DARK", sectionTitle: "擴展與結論" });
  s.addText("結論：盯緊第一名和第二名的差距", { placeholder: "title" });
  const pts = [
    { h: "理論", d: "得標價 = 競爭、外部選項、公平門檻取最大；有競爭時就是第二名的價值。" },
    { h: "資料", d: "價格貼著第二名（0.9997），但 Proposer 只拿 64%，第一名留三成多。" },
    { h: "來源", d: "讓第一名領先的不是 MEV；MEV 為主的區塊反而分最多。推測是私有訂單流。" },
    { h: "含意", d: "要讓維護者分得更多，該盯的是第一名和第二名的差距，不是 Builder 有幾家。" },
  ];
  pts.forEach((p, i) => {
    const y = 1.3 + i * 0.8;
    num(s, i + 1, 0.5, y + 0.04, H.accent2);
    T(s, p.h, { x: 1.1, y, w: 0.9, h: 0.5, fontSize: 17, bold: true, color: H.accent2, valign: "middle" });
    T(s, p.d, { x: 2.0, y, w: 7.5, h: 0.7, fontSize: 14, color: H.lt1, valign: "middle" });
  });
  T(s, "限制：資料只有 14 天；Builder 留下的是毛額；MEV 分類規則是自己寫的；私有訂單流沒有交易池資料可直接驗證。", { x: 0.5, y: 4.6, w: 8.4, h: 0.5, fontSize: 12, color: H.accent5 });
  s.addNotes(note("50 秒", "總結四點。\n理論：得標價是競爭、外部選項、公平門檻三者取最大，有競爭時就是第二名的價值。\n資料：價格確實貼著第二名，但 Proposer 只拿到 64%，第一名 Builder 留下三成多。\n來源：讓第一名領先的不是 MEV，MEV 多的區塊競爭最激烈、Proposer 分最多；差距推測來自只送給特定 Builder 的一般交易。\n含意：要讓維護區塊鏈的驗證者分得更多，該盯的不是 Builder 有幾家，而是第一名和第二名的差距。對使用者的傷害不在我們的研究範圍，有 MEV-Share 這類機制可以減少。\n限制是資料只有 14 天、Builder 留下的是毛額、MEV 分類規則是我們自己寫的、私有訂單流沒辦法直接驗證。謝謝大家。\n（出處：report.md 第 6 節）"));
}

// ================= 附錄：名詞小抄 =================
pres.addSection({ title: "附錄" });
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "附錄" });
  s.addText("附錄：名詞小抄", { placeholder: "title" });
  const hd = (t) => ({ text: t, options: { bold: true, color: H.lt1, fill: { color: H.accent1 } } });
  const L = (t) => ({ text: t, options: { bold: true, align: "left" } });
  const D = (t) => ({ text: t, options: { align: "left" } });
  s.addTable(
    [
      [hd("名詞"), hd("白話解釋")],
      [L("MEV"), D("靠決定交易的排列順序多賺到的錢（例如套利）")],
      [L("Searcher／Builder"), D("找 MEV 機會的人／專門組區塊、向 Proposer 出價的人")],
      [L("Proposer"), D("這 12 秒輪到出塊的驗證者（維護者），選一個區塊上鏈")],
      [L("MEV-Boost／relay"), D("Builder 和 Proposer 之間的拍賣場與中間人，出價資料公開")],
      [L("區塊價值 V"), D("Builder 從這個區塊能賺到的錢；第一名、第二名分別是 V₁、V₂")],
      [L("Proposer 分潤比例"), D("得標價 ÷ 區塊價值")],
      [L("對手最高出價"), D("得標當下，其他 Builder 仍有效的最高出價（用來估計 V₂）")],
      [L("外部選項 L"), D("Proposer 不理 Builder、自己建塊能賺到的錢")],
      [L("公開型／獨家型 MEV"), D("每家 Builder 都拿得到的／只有特定 Builder 拿得到的")],
      [L("三明治、原子套利"), D("夾住使用者的交易賺價差／一筆交易內繞一圈賺價差")],
      [L("CEX-DEX 套利"), D("中心化交易所和鏈上交易池之間的價差套利，一邊在鏈外")],
      [L("私有訂單流"), D("使用者交易不進公開交易池，只私下送給特定 Builder")],
    ],
    { x: 0.5, y: 1.15, w: 9.0, colW: [2.3, 6.7], rowH: 0.3, fontFace: FONT, fontSize: 12, color: H.dk1, valign: "middle", border: { type: "solid", color: "D9D4EA", pt: 0.75 }, objectName: nm("table") }
  );
  s.addNotes("備用頁：有人問名詞時翻到這頁。上台前每個人先看這一頁。");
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
