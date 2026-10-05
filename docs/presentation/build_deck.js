// NeuroLens FYP-2 mid evaluation deck. Run: node build_deck.js  ->  NeuroLens_FYP2_Mid.pptx
// Animations are added afterwards by add_animations.ps1 (PowerPoint COM), which pptxgenjs cannot write.
const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const lu = require("react-icons/lu");
const fs = require("fs");
const path = require("path");
const { applyTheme } = require("./apply_theme");

const HERE = __dirname;
const IMG = (f) => path.join(HERE, "img", f);
const BRAND = path.join(HERE, "..", "brand");
const SHAP = JSON.parse(fs.readFileSync(path.join(HERE, "..", "..", "ml", "reports", "shap_report.json"), "utf8"));

const THEME = {
  name: "NeuroLens",
  headFontFace: "Segoe UI Semibold",
  bodyFontFace: "Segoe UI",
  colors: {
    dk1: "15222B", lt1: "FFFFFF", dk2: "4A5863", lt2: "F4F7F7",
    accent1: "0E6B66", accent2: "1F4E9C", accent3: "B23A3A", accent4: "2E7D4F", accent5: "9A6212", accent6: "7A8791",
    hlink: "1F4E9C", folHlink: "4A5863",
  },
};
const HEX = { ink: "15222B", ink2: "4A5863", muted: "7A8791", line: "D8E0E3", teal: "0E6B66", soft: "E1F1EF", blue: "1F4E9C",
  red: "B23A3A", redBg: "FBE6E4", green: "2E7D4F", greenBg: "E3F3E9", amber: "9A6212", amberBg: "FBF0DC", bg: "F4F7F7", white: "FFFFFF" };

async function icon(name, color = "#FFFFFF", size = 256) {
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(lu[name], { color, size, strokeWidth: 2 }));
  const buf = await sharp(Buffer.from(svg)).png().toBuffer();
  return "image/png;base64," + buf.toString("base64");
}

(async () => {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5
  pres.title = "NeuroLens: FYP-2 Mid Evaluation";
  pres.author = "Fasih Shahid Abbasi, Hamza Ijaz, Ifrah Naseem";
  pres.company = "FAST-NUCES Islamabad";
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  const C = pres.SchemeColor;
  const W = 13.333, H = 7.5;

  // ---- layouts --------------------------------------------------------------------------------------------------
  pres.defineSlideMaster({
    title: "NL_TITLE", background: { color: HEX.white },
    objects: [{ placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.45, w: 7.3, h: 1.9, fontSize: 30, bold: true, color: C.text1, valign: "top", align: "left", margin: 0 }, text: "" } }],
  });
  pres.defineSlideMaster({
    title: "NL_CONTENT", background: { color: HEX.white },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.4, w: 10.6, h: 0.85, fontSize: 30, bold: true, color: C.text1, valign: "middle", align: "left", margin: 0 }, text: "" } },
      { image: { path: path.join(BRAND, "neurolens_logo.png"), x: 11.35, y: 0.5, w: 1.45, h: 0.48 } },
      { image: { path: path.join(BRAND, "nuces_logo.png"), x: 0.6, y: 6.93, w: 0.34, h: 0.34 } },
      { text: { text: "FYP S26-022-R  ·  FAST School of Computing, NUCES Islamabad", options: { x: 1.02, y: 6.95, w: 6, h: 0.3, fontSize: 10, color: HEX.muted, fontFace: "Segoe UI", margin: 0 } } },
    ],
    slideNumber: { x: 12.45, y: 6.95, w: 0.5, h: 0.3, fontSize: 10, color: HEX.muted, fontFace: "Segoe UI" },
  });
  pres.defineSlideMaster({
    title: "NL_DIVIDER", background: { color: HEX.soft },
    objects: [{ placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.6, w: 8.2, h: 1.4, fontSize: 44, bold: true, color: C.accent1, valign: "bottom", align: "left", margin: 0 }, text: "" } }],
  });

  // Team and supervision, as on the university's FYP documents.
  const credits = (s, x, y, heading) => {
    const team = [["Fasih Shahid Abbasi", "22I-2235"], ["Hamza Ijaz", "22I-2330"], ["Ifrah Naseem", "22I-2354"]];
    s.addText(heading, { x, y, w: 7.3, h: 0.34, fontSize: 13, bold: true, color: HEX.teal, margin: 0, isTextBox: true, objectName: "credits-h" });
    s.addTable(team.map(([n, r]) => [{ text: n, options: { bold: true } }, { text: r, options: { color: HEX.ink2 } }]),
      { x, y: y + 0.42, w: 4.6, colW: [3.0, 1.6], fontSize: 13, color: HEX.ink, rowH: 0.3, margin: [1, 0, 1, 0], border: { type: "none" }, objectName: "credits-team" });
    s.addText([
      { text: "Supervisor: ", options: { bold: true, color: HEX.ink } }, { text: "Dr. Qurat Ul Ain, Assistant Professor, Dept. of AI & DS", options: { breakLine: true } },
      { text: "Co-supervisor: ", options: { bold: true, color: HEX.ink } }, { text: "Mr. Muhammad Owais Idrees", options: { breakLine: true } },
      { text: "FAST School of Computing, National University of Computer & Emerging Sciences, Islamabad", options: {} },
    ], { x, y: y + 1.42, w: 7.3, h: 1.05, fontSize: 12, color: HEX.ink2, paraSpaceAfter: 3, margin: 0, valign: "top", isTextBox: true, objectName: "credits-sup" });
  };
  const step = (s, label, x, y, w = 2.4) => s.addText(label, { x, y, w, h: 0.32, fontSize: 11, bold: true, color: HEX.teal, charSpacing: 2, margin: 0, isTextBox: true, objectName: "eyebrow" });
  const notes = (s, t) => s.addNotes(t);
  const iconDot = async (s, name, x, y, d = 0.62, bg = HEX.teal, fg = "#FFFFFF") => {
    s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: bg }, line: { color: bg }, objectName: `icon-bg-${name}` });
    s.addImage({ data: await icon(name, fg), x: x + d * 0.22, y: y + d * 0.22, w: d * 0.56, h: d * 0.56, objectName: `icon-${name}` });
  };
  const card = (s, x, y, w, h, fill = HEX.bg, name = "card") => s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.12, fill: { color: fill }, line: { color: fill }, objectName: name });
  const chartText = { catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", titleFontFace: "+mn-lt",
    catAxisLabelColor: HEX.ink2, valAxisLabelColor: HEX.muted, dataLabelColor: HEX.ink, catAxisLabelFontSize: 12, valAxisLabelFontSize: 10, dataLabelFontSize: 12 };

  // ---- 1. Title -------------------------------------------------------------------------------------------------
  pres.addSection({ title: "Overview" });
  let s = pres.addSlide({ masterName: "NL_TITLE", sectionTitle: "Overview" });
  s.addImage({ path: path.join(BRAND, "neurolens_logo.png"), x: 0.8, y: 0.9, w: 4.2, h: 1.4, objectName: "logo" });
  s.addImage({ path: path.join(BRAND, "nuces_logo.png"), x: 6.75, y: 0.95, w: 1.3, h: 1.3, objectName: "nuces" });
  s.addText("Smartphone drawing-based screening for Parkinson's and Alzheimer's disease with explainable machine learning", { placeholder: "title" });
  credits(s, 0.8, 4.55, "FYP-2 Mid Evaluation  ·  S26-022-R (R&D)");
  s.addShape(pres.shapes.OVAL, { x: 8.55, y: 0.6, w: 6.6, h: 6.6, fill: { color: HEX.soft }, line: { color: HEX.soft }, objectName: "halo" });
  s.addImage({ path: IMG("phone_20_results_top.png"), x: 10.55, y: 0.75, w: 2.62, h: 5.6, objectName: "phone-results" });
  s.addImage({ path: IMG("phone_11_spiral_drawn.png"), x: 8.55, y: 1.35, w: 2.62, h: 5.6, objectName: "phone-spiral" });
  notes(s, "~15 s. Introduce the team and the one-line idea: six short drawings on an ordinary phone, two screening results, and an explanation of every score.");

  // ---- 2. Goals ---------------------------------------------------------------------------------------------------
  s = pres.addSlide({ masterName: "NL_CONTENT", sectionTitle: "Overview" });
  s.addText("Screen for two diseases from six drawings on a phone", { placeholder: "title" });
  step(s, "WHY", 0.6, 1.55);
  const why = [
    ["LuActivity", "Early signs live in movement", "Tremor, slowness and planning errors change how people draw, often before a diagnosis."],
    ["LuLock", "Today's tools are out of reach", "Most studies need pressure-sensitive tablets or clinic visits."],
    ["LuEye", "Black boxes are hard to trust", "Image models give a number but not the reason behind it."],
  ];
  for (let i = 0; i < why.length; i++) {
    const y = 1.95 + i * 1.5;
    await iconDot(s, why[i][0], 0.6, y, 0.62, HEX.soft, "#0E6B66");
    s.addText(why[i][1], { x: 1.42, y: y - 0.04, w: 4.2, h: 0.4, fontSize: 17, bold: true, color: HEX.ink, margin: 0, isTextBox: true, objectName: `why-h${i}` });
    s.addText(why[i][2], { x: 1.42, y: y + 0.38, w: 4.2, h: 0.75, fontSize: 14, color: HEX.ink2, margin: 0, valign: "top", isTextBox: true, objectName: `why-t${i}` });
  }
  step(s, "OUR OBJECTIVES", 6.4, 1.55);
  const goals = [
    ["LuSmartphone", "One app, two diseases", "6 drawing tasks on any smartphone, finger only: spiral, wave and three lines (Parkinson's); back-and-forth line, clock at 11:10 and shape memory (Alzheimer's)"],
    ["LuSigma", "30 pressure-free features", "14 Parkinson's + 16 Alzheimer's features from position and time alone"],
    ["LuLayers", "Ensemble per disease", "Random Forest + SVM + XGBoost, soft voting, nested cross-validation"],
    ["LuScanEye", "Every score explained", "SHAP per feature and per activity, plus heatmaps on the user's own drawing"],
  ];
  for (let i = 0; i < goals.length; i++) {
    const x = 6.4 + (i % 2) * 3.3, y = 1.95 + Math.floor(i / 2) * 2.45;
    card(s, x, y, 3.1, 2.25, HEX.bg, `goal-card${i}`);
    await iconDot(s, goals[i][0], x + 0.25, y + 0.25, 0.55);
    s.addText(goals[i][1], { x: x + 0.25, y: y + 0.92, w: 2.65, h: 0.38, fontSize: 15, bold: true, color: HEX.ink, margin: 0, isTextBox: true, objectName: `goal-h${i}` });
    s.addText(goals[i][2], { x: x + 0.25, y: y + 1.3, w: 2.65, h: 0.88, fontSize: 11, color: HEX.ink2, margin: 0, valign: "top", isTextBox: true, objectName: `goal-t${i}` });
  }
  notes(s, "1 minute. The why on the left, then the four objectives from the proposal: dual-disease screening on a phone, 30 pressure-free features, the RF+SVM+XGBoost ensemble, and explanations for every score.");

  // ---- 3. Faculty feedback ----------------------------------------------------------------------------------------
  pres.addSection({ title: "Feedback" });
  s = pres.addSlide({ masterName: "NL_CONTENT", sectionTitle: "Feedback" });
  s.addText("Faculty feedback from the FYP-1 final evaluation", { placeholder: "title" });
  const fb = [
    ["[Panel comment 1 — from the evaluation sheet]", "[What we changed]"],
    ["[Panel comment 2]", "[What we changed]"],
    ["[Panel comment 3]", "[What we changed]"],
  ];
  for (let i = 0; i < fb.length; i++) {
    const y = 1.6 + i * 1.7;
    card(s, 0.6, y, 5.6, 1.45, HEX.bg, `fb-q${i}`);
    await iconDot(s, "LuUsers", 0.85, y + 0.42, 0.6, HEX.white, "#4A5863");
    s.addText(fb[i][0], { x: 1.65, y: y + 0.2, w: 4.35, h: 1.05, fontSize: 14, color: HEX.ink2, italic: true, margin: 0, valign: "middle", isTextBox: true, objectName: `fb-qt${i}` });
    s.addShape(pres.shapes.RIGHT_ARROW, { x: 6.38, y: y + 0.5, w: 0.5, h: 0.45, fill: { color: HEX.teal }, line: { color: HEX.teal }, objectName: `fb-arrow${i}` });
    card(s, 7.05, y, 5.7, 1.45, HEX.soft, `fb-a${i}`);
    await iconDot(s, "LuCircleCheck", 7.3, y + 0.42, 0.6);
    s.addText(fb[i][1], { x: 8.1, y: y + 0.2, w: 4.45, h: 1.05, fontSize: 14, color: HEX.ink, margin: 0, valign: "middle", isTextBox: true, objectName: `fb-at${i}` });
  }
  notes(s, "1 minute. Read each panel comment and the change we made. (Fill in from the FYP-1 final evaluation feedback.)");

  // ---- 4. Pipeline ------------------------------------------------------------------------------------------------
  pres.addSection({ title: "Progress" });
  s = pres.addSlide({ masterName: "NL_CONTENT", sectionTitle: "Progress" });
  s.addText("From six drawings to an explained result", { placeholder: "title" });
  const stages = [
    ["LuPenLine", "6 drawing tasks", "Spiral, wave, 3 lines,\nback-and-forth line,\nclock 11:10, memory"],
    ["LuSpline", "Touch strokes", "x, y in mm, time in ms,\nfinger up/down;\nno pressure needed"],
    ["LuSigma", "30 features + extras", "Speed, jerk, pauses,\nspiral/wave geometry,\nclock and memory content"],
    ["LuLayers", "Ensembles", "RF + SVM + XGBoost\nper disease; clock\nand memory scores"],
    ["LuScanEye", "Explained report", "Risk level, SHAP per\nactivity, heatmap on\nthe drawing"],
  ];
  for (let i = 0; i < stages.length; i++) {
    const x = 0.6 + i * 2.5;
    card(s, x, 1.75, 2.2, 3.05, i === 4 ? HEX.soft : HEX.bg, `stage-card${i}`);
    await iconDot(s, stages[i][0], x + 0.75, 2.0, 0.7);
    s.addText(stages[i][1], { x: x + 0.12, y: 2.85, w: 1.96, h: 0.45, fontSize: 15, bold: true, color: HEX.ink, align: "center", margin: 0, isTextBox: true, objectName: `stage-h${i}` });
    s.addText(stages[i][2], { x: x + 0.12, y: 3.35, w: 1.96, h: 1.3, fontSize: 12, color: HEX.ink2, align: "center", valign: "top", margin: 0, isTextBox: true, objectName: `stage-t${i}` });
    if (i < 4) s.addShape(pres.shapes.RIGHT_ARROW, { x: x + 2.23, y: 3.1, w: 0.25, h: 0.3, fill: { color: HEX.teal }, line: { color: HEX.teal }, objectName: `stage-arrow${i}` });
  }
  step(s, "STACK", 0.6, 5.2);
  const stack = [["LuSmartphone", "React Native (Expo) app"], ["LuServer", "Python FastAPI"], ["LuDatabase", "MongoDB"], ["LuShieldCheck", "JWT + AES-256 at rest"], ["LuRocket", "Render deployment"]];
  for (let i = 0; i < stack.length; i++) {
    const x = 0.6 + i * 2.5;
    await iconDot(s, stack[i][0], x, 5.62, 0.48, HEX.soft, "#0E6B66");
    s.addText(stack[i][1], { x: x + 0.58, y: 5.62, w: 1.85, h: 0.48, fontSize: 12, color: HEX.ink, margin: 0, valign: "middle", isTextBox: true, objectName: `stack${i}` });
  }
  notes(s, "~40 s. Walk left to right: the app records strokes in millimetres and milliseconds, the server computes the 30 proposal features, one ensemble per disease scores them, and SHAP plus heatmaps explain the result. Bottom row: the integrated stack.");

  // ---- 5. Progress since FYP-1 -----------------------------------------------------------------------------------
  s = pres.addSlide({ masterName: "NL_CONTENT", sectionTitle: "Progress" });
  s.addText("Built and verified since FYP-1", { placeholder: "title" });
  const mods = [
    ["LuDatabase", "5 datasets integrated", "ParkinsonHW, PaHaW, UCI spiral, DARWIN, CDT.v3; dataset-to-disease mapping corrected"],
    ["LuSigma", "All 30 proposal features", "Plus 5 extra Parkinson's measures, kept only after a fair in-CV check"],
    ["LuLayers", "Ensembles, nested CV", "Parkinson's 90.0% (AUC 0.956); Alzheimer's 80.0% (AUC 0.875)"],
    ["LuClock", "Clock analyser", "Digit reader trained on 35,859 real clock digits; hands at 11:10; AUC 0.805"],
    ["LuShapes", "Memory analyser", "Shape recall, position, size and completion from the 5-shape task"],
    ["LuScanEye", "Explainability", "SHAP per activity, heatmaps, plain-language biomarkers"],
    ["LuShieldCheck", "Secure backend", "MongoDB, per-session JWT, AES-256-GCM encryption, delete-my-data"],
    ["LuSmartphone", "Mobile app, end to end", "6 tasks, calibration, results; full flow tested automatically"],
  ];
  for (let i = 0; i < mods.length; i++) {
    const x = 0.6 + (i % 4) * 3.07, y = 1.6 + Math.floor(i / 4) * 2.45;
    card(s, x, y, 2.87, 2.2, HEX.bg, `mod-card${i}`);
    await iconDot(s, mods[i][0], x + 0.22, y + 0.22, 0.52);
    s.addImage({ data: await icon("LuCircleCheck", "#2E7D4F"), x: x + 2.38, y: y + 0.25, w: 0.3, h: 0.3, objectName: `mod-check${i}` });
    s.addText(mods[i][1], { x: x + 0.22, y: y + 0.88, w: 2.45, h: 0.38, fontSize: 14, bold: true, color: HEX.ink, margin: 0, isTextBox: true, objectName: `mod-h${i}` });
    s.addText(mods[i][2], { x: x + 0.22, y: y + 1.28, w: 2.45, h: 0.85, fontSize: 11, color: HEX.ink2, margin: 0, valign: "top", isTextBox: true, objectName: `mod-t${i}` });
  }
  s.addText([{ text: "33 automated tests passing", options: { bold: true, color: HEX.teal } }, { text: "  ·  features, models, SHAP additivity, clock, memory, heatmaps, API security, full app walkthrough", options: { color: HEX.ink2 } }],
    { x: 0.6, y: 6.6, w: 11.5, h: 0.4, fontSize: 12, margin: 0, isTextBox: true, objectName: "tests" });
  notes(s, "~50 s. Eight modules, all working and integrated. Mention one fix the panel will care about: the original plan mapped DARWIN, an Alzheimer's dataset, to Parkinson's; we corrected it. Close on the automated tests.");

  // ---- 6. The app -------------------------------------------------------------------------------------------------
  s = pres.addSlide({ masterName: "NL_CONTENT", sectionTitle: "Progress" });
  s.addText("The app: draw, upload, get an explained result", { placeholder: "title" });
  const phones = [["phone_11_spiral_drawn.png", "Guided tasks", "Templates sized in mm after a card calibration"],
    ["phone_11_clock_drawn.png", "Clock at 11:10", "Numbers, hands and timing analysed"],
    ["phone_10_memory_view.png", "Shape memory", "5 shapes for 60 s, then redrawn"],
    ["phone_20_results_top.png", "Explained result", "Risk level, activity shares, biomarkers"]];
  for (let i = 0; i < phones.length; i++) {
    const x = 0.75 + i * 3.15;
    s.addImage({ path: IMG(phones[i][0]), x: x + 0.25, y: 1.45, w: 2.2, h: 4.7, objectName: `app-phone${i}` });
    s.addText(phones[i][1], { x, y: 6.2, w: 2.7, h: 0.35, fontSize: 14, bold: true, color: HEX.ink, align: "center", margin: 0, isTextBox: true, objectName: `app-h${i}` });
    s.addText(phones[i][2], { x, y: 6.55, w: 2.7, h: 0.35, fontSize: 11, color: HEX.ink2, align: "center", margin: 0, isTextBox: true, objectName: `app-t${i}` });
  }
  notes(s, "~30 s. Real screenshots from the integrated build. Say: we will show it live in the demo.");

  // ---- 7. Remaining work ------------------------------------------------------------------------------------------
  pres.addSection({ title: "Remaining work" });
  s = pres.addSlide({ masterName: "NL_CONTENT", sectionTitle: "Remaining work" });
  s.addText("Remaining work until the final evaluation", { placeholder: "title" });
  const todo = [
    ["LuMail", "Data access", ["DARWIN-RAW raw signals (Cassino)", "NHATS clock drawings with diagnosis", "Johns Hopkins NLS handwriting"]],
    ["LuUsers", "Volunteer study", ["Ethics approval and consent", "Healthy reference for lines and memory", "Per-device calibration (10 healthy users)"]],
    ["LuSmartphone", "Cross-device test", ["5+ Android and 3+ iOS phones", "Target: < 10% feature variation", "Template-relative wave height"]],
    ["LuRocket", "Release and thesis", ["Deploy API on Render + MongoDB Atlas", "Android build (APK)", "Thesis, final demo"]],
  ];
  s.addShape(pres.shapes.LINE, { x: 0.9, y: 2.12, w: 11.5, h: 0, line: { color: HEX.line, width: 2 }, objectName: "timeline" });
  for (let i = 0; i < todo.length; i++) {
    const x = 0.6 + i * 3.07;
    await iconDot(s, todo[i][0], x + 0.05, 1.8, 0.64);
    s.addText(todo[i][1], { x, y: 2.65, w: 2.85, h: 0.4, fontSize: 16, bold: true, color: HEX.ink, margin: 0, isTextBox: true, objectName: `todo-h${i}` });
    s.addText(todo[i][2].map((t, k) => ({ text: t, options: { bullet: true, breakLine: k < todo[i][2].length - 1 } })),
      { x, y: 3.15, w: 2.85, h: 1.6, fontSize: 13, color: HEX.ink2, paraSpaceAfter: 6, margin: 0, valign: "top", isTextBox: true, objectName: `todo-t${i}` });
  }
  card(s, 0.6, 5.2, 12.15, 1.25, HEX.soft, "todo-goal");
  await iconDot(s, "LuTarget", 0.85, 5.5, 0.62);
  s.addText([{ text: "Goal for the final evaluation: ", options: { bold: true, color: HEX.teal } },
    { text: "the clock score trained on real Alzheimer's diagnoses, results validated on our own volunteers across devices, and the app installable on a phone.", options: { color: HEX.ink } }],
    { x: 1.65, y: 5.3, w: 10.9, h: 1.05, fontSize: 15, margin: 0, valign: "middle", isTextBox: true, objectName: "todo-goal-t" });
  notes(s, "1 minute. Four work streams. Emails for DARWIN-RAW and Johns Hopkins are drafted; NHATS needs only registration. The volunteer study needs ethics approval first.");

  // ---- 8. Divider -------------------------------------------------------------------------------------------------
  pres.addSection({ title: "Results" });
  s = pres.addSlide({ masterName: "NL_DIVIDER", sectionTitle: "Results" });
  s.addText("Demo and preliminary results", { placeholder: "title" });
  s.addText("Live demo first, then the methodology, results, verification and comparison with published work.", { x: 0.8, y: 4.2, w: 7.5, h: 0.8, fontSize: 16, color: HEX.ink2, margin: 0, valign: "top", isTextBox: true, objectName: "divider-sub" });
  s.addImage({ path: path.join(BRAND, "neurolens_mark.png"), x: 9.0, y: 1.4, w: 3.9, h: 3.9, objectName: "mark" });
  notes(s, "Switch to the live demo here (app in the browser at phone size, or Expo Go on a phone), then come back for the results.");

  // ---- 9. Methodology ---------------------------------------------------------------------------------------------
  s = pres.addSlide({ masterName: "NL_CONTENT", sectionTitle: "Results" });
  s.addText("Methodology and evaluation metrics", { placeholder: "title" });
  const hdr = (t) => ({ text: t, options: { bold: true, color: HEX.white, fill: { color: HEX.teal } } });
  const rows = [
    [hdr("Dataset"), hdr("Used for"), hdr("People")],
    ["ParkinsonHW (PLOS ONE 2025), finger on phone", "Parkinson's model", "58 (28 PD)"],
    ["PaHaW (Drotár), pen tablet, pressure removed", "External test", "75 (37 PD)"],
    ["DARWIN (Cilia 2022), lines + clock tasks", "Alzheimer's model", "174 (89 AD)"],
    ["CDT.v3 clock scans, NHATS 0–5 score", "Clock score", "2,980 drawings"],
    ["MNIST + real clock digits from CDT.v3", "Clock digit reader", "35,859 digits"],
  ];
  s.addTable(rows, { x: 0.6, y: 1.55, w: 7.3, colW: [3.9, 1.9, 1.5], fontSize: 13, color: HEX.ink, border: { type: "solid", pt: 0.75, color: HEX.line }, rowH: 0.7, margin: [3, 6, 3, 6], objectName: "datasets" });
  step(s, "VALIDATION PROTOCOL", 8.35, 1.55, 4);
  const proto = [
    ["LuShuffle", "Nested cross-validation", "Inner 5-fold grid search, outer 10-fold × 3 repeats"],
    ["LuUsers", "No person in train and test", "Clock reader trained on one half of people, scored on the other"],
    ["LuTarget", "Screening threshold", "Chosen for ≥ 80% sensitivity"],
    ["LuListChecks", "Metrics", "Accuracy, AUC, sensitivity, specificity, QWK, 95% CI, permutation test"],
  ];
  for (let i = 0; i < proto.length; i++) {
    const y = 1.95 + i * 1.18;
    await iconDot(s, proto[i][0], 8.35, y, 0.52, HEX.soft, "#0E6B66");
    s.addText(proto[i][1], { x: 9.05, y: y - 0.04, w: 3.7, h: 0.36, fontSize: 14, bold: true, color: HEX.ink, margin: 0, isTextBox: true, objectName: `proto-h${i}` });
    s.addText(proto[i][2], { x: 9.05, y: y + 0.32, w: 3.7, h: 0.6, fontSize: 11.5, color: HEX.ink2, margin: 0, valign: "top", isTextBox: true, objectName: `proto-t${i}` });
  }
  s.addText("Pressure, tilt and in-air movement are never used: a phone screen cannot measure them.", { x: 0.6, y: 6.1, w: 7.3, h: 0.5, fontSize: 13, italic: true, color: HEX.ink2, margin: 0, isTextBox: true, objectName: "no-pressure" });
  notes(s, "~40 s. Datasets matched to each disease, and the protocol: nested CV so hyperparameters never see the test fold, person-level separation for the clock reader, and the metrics. Stress: no pressure features anywhere.");

  // ---- 10. Parkinson's results -------------------------------------------------------------------------------------
  s = pres.addSlide({ masterName: "NL_CONTENT", sectionTitle: "Results" });
  s.addText("Parkinson's: 90% accuracy from phone finger drawings", { placeholder: "title" });
  const allPD = SHAP.models.pd_plus.all_models;
  const algos = ["LogReg", "RandomForest", "XGBoost", "SVM", "Ensemble"];
  s.addChart(pres.charts.BAR, [{ name: "AUC", labels: ["Logistic reg.", "Random Forest", "XGBoost", "SVM", "Ensemble (ours)"], values: algos.map((a) => allPD[a].auc) }], {
    x: 0.5, y: 1.45, w: 7.4, h: 4.6, barDir: "col", chartColors: ["9FC9C5", "9FC9C5", "9FC9C5", "9FC9C5", HEX.teal], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.000",
    valAxisMinVal: 0.8, valAxisMaxVal: 1.0, valAxisLabelFormatCode: "0.00", valGridLine: { color: "E4EAEC", size: 0.75 }, catGridLine: { style: "none" }, showLegend: false,
    showTitle: true, title: "AUC by algorithm, nested CV (spiral + wave, 58 people)", titleFontSize: 13, titleColor: HEX.ink, ...chartText, objectName: "pd-chart",
  });
  const pdStats = [["90.0%", "accuracy", "95% CI 81–97%"], ["0.956", "AUC", "95% CI 0.886–0.999"], ["86% / 97%", "sensitivity / specificity", "at the screening threshold"]];
  for (let i = 0; i < pdStats.length; i++) {
    const y = 1.5 + i * 1.55;
    card(s, 8.3, y, 4.45, 1.35, i === 0 ? HEX.soft : HEX.bg, `pd-stat${i}`);
    s.addText(pdStats[i][0], { x: 8.55, y: y + 0.12, w: 4, h: 0.65, fontSize: 32, bold: true, color: HEX.teal, margin: 0, isTextBox: true, objectName: `pd-stat-n${i}` });
    s.addText([{ text: pdStats[i][1], options: { bold: true, color: HEX.ink, breakLine: true } }, { text: pdStats[i][2], options: { color: HEX.ink2 } }],
      { x: 8.55, y: y + 0.75, w: 4, h: 0.55, fontSize: 11, margin: 0, isTextBox: true, objectName: `pd-stat-l${i}` });
  }
  s.addText("Proposal's 14 features alone: 79.7% (AUC 0.837). Adding 5 extra movement measures, chosen fairly inside cross-validation, lifts it to 91.1% (AUC 0.959).",
    { x: 0.6, y: 6.25, w: 12.1, h: 0.55, fontSize: 12, color: HEX.ink2, margin: 0, isTextBox: true, objectName: "pd-note" });
  notes(s, "~45 s. The ensemble is the best of the five algorithms on AUC. Quote the confidence interval: 58 people means the true accuracy is somewhere between 81 and 97%. The extra measures were checked fairly, so the gain is real.");

  // ---- 11. Alzheimer's + clock + memory ---------------------------------------------------------------------------
  s = pres.addSlide({ masterName: "NL_CONTENT", sectionTitle: "Results" });
  s.addText("Alzheimer's: risk model, clock score and memory score", { placeholder: "title" });
  const adCards = [
    ["LuBrain", "Alzheimer's risk", "80.0%", "accuracy · AUC 0.875", "DARWIN back-and-forth line + clock timing, 174 people; 95% CI 74–86%"],
    ["LuClock", "Clock score (0–5)", "0.805", "AUC for impaired clocks", "8 proposal clock features, 1,486 drawings of people never used in training; QWK 0.48"],
    ["LuShapes", "Memory score (0–100)", "4", "proposal features", "Recall, position, size, completion. No public dataset: design thresholds until volunteer data"],
  ];
  for (let i = 0; i < adCards.length; i++) {
    const x = 0.6 + i * 4.1;
    card(s, x, 1.5, 3.85, 2.75, i === 0 ? HEX.soft : HEX.bg, `ad-card${i}`);
    await iconDot(s, adCards[i][0], x + 0.25, 1.72, 0.52);
    s.addText(adCards[i][1], { x: x + 0.9, y: 1.78, w: 2.8, h: 0.4, fontSize: 14, bold: true, color: HEX.ink, margin: 0, isTextBox: true, objectName: `ad-h${i}` });
    s.addText(adCards[i][2], { x: x + 0.25, y: 2.38, w: 3.4, h: 0.6, fontSize: 30, bold: true, color: HEX.teal, margin: 0, isTextBox: true, objectName: `ad-n${i}` });
    s.addText(adCards[i][3], { x: x + 0.25, y: 2.98, w: 3.4, h: 0.3, fontSize: 12, bold: true, color: HEX.ink, margin: 0, isTextBox: true, objectName: `ad-l${i}` });
    s.addText(adCards[i][4], { x: x + 0.25, y: 3.3, w: 3.4, h: 0.85, fontSize: 11, color: HEX.ink2, margin: 0, valign: "top", isTextBox: true, objectName: `ad-t${i}` });
  }
  s.addChart(pres.charts.BAR, [{ name: "AUC", labels: ["+ faint-scan fix", "+ new hand finder", "+ real clock digits", "Baseline"], values: [0.805, 0.797, 0.761, 0.759] }], {
    x: 0.5, y: 4.45, w: 7.6, h: 2.6, barDir: "bar", chartColors: [HEX.teal], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.000",
    valAxisMinVal: 0.7, valAxisMaxVal: 0.85, valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" }, showLegend: false,
    showTitle: true, title: "Clock score AUC on held-out people, step by step", titleFontSize: 12, titleColor: HEX.ink, ...chartText, objectName: "clock-chart",
  });
  s.addText("Most impaired clocks in the data have wrong hands, so the hand finder brought the biggest gain; fixing light pencil scans helped every feature.",
    { x: 8.4, y: 4.75, w: 4.35, h: 1.6, fontSize: 13, color: HEX.ink2, margin: 0, valign: "top", isTextBox: true, objectName: "clock-note" });
  notes(s, "~45 s. Three outputs for Alzheimer's, as in the proposal's hybrid design: the risk model, the clock score and the memory score. The chart shows the clock score improving step by step on people it never saw.");

  // ---- 12. Verification -------------------------------------------------------------------------------------------
  s = pres.addSlide({ masterName: "NL_CONTENT", sectionTitle: "Results" });
  s.addText("Are the numbers real? Four checks", { placeholder: "title" });
  s.addChart(pres.charts.BAR, [
    { name: "Real labels", labels: ["Parkinson's", "Alzheimer's"], values: [0.939, 0.870] },
    { name: "Shuffled labels (100×)", labels: ["Parkinson's", "Alzheimer's"], values: [0.493, 0.509] },
  ], {
    x: 0.5, y: 1.45, w: 5.6, h: 4.3, barDir: "col", barGrouping: "clustered", chartColors: [HEX.teal, "B9C7CC"], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00",
    valAxisMinVal: 0, valAxisMaxVal: 1, valAxisLabelFormatCode: "0.0", valGridLine: { color: "E4EAEC", size: 0.75 }, catGridLine: { style: "none" }, showLegend: true, legendPos: "b", legendFontFace: "+mn-lt", legendFontSize: 11, legendColor: HEX.ink2,
    showTitle: true, title: "Permutation test: AUC falls to chance (p = 0.01)", titleFontSize: 13, titleColor: HEX.ink, ...chartText, objectName: "perm-chart",
  });
  const checks = [
    ["LuShuffle", "No leakage", "With shuffled labels both models fall to chance, so accuracy comes from real drawing patterns."],
    ["LuChartColumn", "Honest uncertainty", "95% confidence intervals: Parkinson's 81–97%, Alzheimer's 74–86%."],
    ["LuBadgeCheck", "Fair feature choice", "Extra measures chosen inside CV: 91.1% vs 90.0% deployed. No optimism."],
    ["LuSmartphone", "Other devices", "Tablet-trained model ranks phone patients at AUC 0.82; 10 healthy users per device lift accuracy 57% → 71%."],
  ];
  for (let i = 0; i < checks.length; i++) {
    const y = 1.5 + i * 1.3;
    await iconDot(s, checks[i][0], 6.6, y, 0.55);
    s.addText(checks[i][1], { x: 7.35, y: y - 0.04, w: 5.4, h: 0.36, fontSize: 15, bold: true, color: HEX.ink, margin: 0, isTextBox: true, objectName: `chk-h${i}` });
    s.addText(checks[i][2], { x: 7.35, y: y + 0.33, w: 5.4, h: 0.75, fontSize: 12, color: HEX.ink2, margin: 0, valign: "top", isTextBox: true, objectName: `chk-t${i}` });
  }
  notes(s, "~40 s. The panel asks whether results are valid. Permutation test: retrained 100 times on shuffled labels, AUC drops to 0.5. Confidence intervals. Fair feature choice. Cross-device: features transfer; each new device needs a short healthy calibration — that is our final-phase plan.");

  // ---- 13. Explainability -----------------------------------------------------------------------------------------
  s = pres.addSlide({ masterName: "NL_CONTENT", sectionTitle: "Results" });
  s.addText("Every score is explained, down to the drawing", { placeholder: "title" });
  s.addImage({ path: IMG("heatmap_compare.png"), x: 0.5, y: 1.5, w: 7.3, h: 4.1, objectName: "heatmaps" });
  s.addText("Red: parts of the line behind the features that raised the risk. Orange circle: a pause. Patients' drawings light up 5–6× more than healthy drawings.",
    { x: 0.6, y: 5.7, w: 7.1, h: 0.7, fontSize: 12, color: HEX.ink2, margin: 0, isTextBox: true, objectName: "heat-note" });
  const imp = SHAP.models.pd_plus.importance.slice(0, 6);
  const shortName = (r) => {
    const m = { "how much drawing speed varies": "Speed variability", "share of wobble in the 4–7 Hz tremor band": "Tremor band (4–7 Hz)",
      "speed peaks per second (higher when drawing briskly)": "Speed peaks / s", "small wobbles around the intended wave": "Wave wobble",
      "average jerk (sudden changes in acceleration)": "Average jerk", "strongest jerks (99th percentile)": "Strongest jerks",
      "how irregular the jerk is": "Jerk irregularity", "overall jerkiness, adjusted for size and time": "Overall jerkiness" };
    return `${m[r.measure] || r.measure} (${r.task})`;
  };
  s.addChart(pres.charts.BAR, [{ name: "mean |SHAP|", labels: imp.map(shortName).reverse(), values: imp.map((r) => r.mean_abs_shap).reverse() }], {
    x: 8.0, y: 1.45, w: 4.85, h: 3.6, barDir: "bar", chartColors: [HEX.blue], showValue: false,
    valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" }, showLegend: false,
    showTitle: true, title: "Top measures (mean |SHAP|)", titleFontSize: 12, titleColor: HEX.ink, ...chartText, catAxisLabelFontSize: 10, objectName: "shap-chart",
  });
  const share = SHAP.models.pd_plus.activity_share_pct;
  card(s, 8.15, 5.25, 4.6, 1.15, HEX.soft, "share-card");
  s.addText([{ text: `Spiral ${Math.round(share.spiral)}%  ·  Wave ${Math.round(share.wave)}%`, options: { bold: true, color: HEX.teal, fontSize: 18, breakLine: true } },
    { text: "share of the explanation by activity (SHAP)", options: { color: HEX.ink2, fontSize: 11 } }],
    { x: 8.4, y: 5.35, w: 4.2, h: 0.95, margin: 0, valign: "middle", isTextBox: true, objectName: "share-t" });
  notes(s, "~40 s. SHAP splits each score across features and activities; it adds up exactly to the probability. The heatmap puts the explanation on the user's own drawing: compare the Parkinson's spiral with the healthy one.");

  // ---- 14. Literature ---------------------------------------------------------------------------------------------
  s = pres.addSlide({ masterName: "NL_CONTENT", sectionTitle: "Results" });
  s.addText("Comparison with published work", { placeholder: "title" });
  const yes = { text: "Yes", options: { color: HEX.green, bold: true } }, no = { text: "No", options: { color: HEX.muted } };
  const ours = (t) => ({ text: t, options: { bold: true, color: HEX.teal } });
  const lit = [
    [hdr("Study"), hdr("Data"), hdr("Method"), hdr("Result"), hdr("Explains"), hdr("Phone")],
    ["ParkinsonHW authors, PLOS ONE 2025", "Same 58-person phone data", "1D-CNN + BiGRU", "91.2% acc", no, yes],
    [ours("NeuroLens (Parkinson's)"), "Same 58-person phone data", "RF+SVM+XGB, pressure-free", ours("90.0% · AUC 0.956"), yes, yes],
    ["Sahin & Aydin 2025", "NewHandPD images", "Multi-branch CNN", "97.9% acc", no, no],
    ["Razaq et al. 2025", "56 people, scanned images", "RGB-fusion CNN", "98.7% acc", no, no],
    ["Impedovo et al. 2018", "Tablet, early PD", "Dynamic features", "74.8% acc", "Partly", no],
    ["DARWIN-RAW study, 2026", "DARWIN, all 25 tasks, pen", "Segment-level deep model", "AUC 0.958", "Partly", no],
    [ours("NeuroLens (Alzheimer's)"), "DARWIN, 2 phone-like tasks", "RF+SVM+XGB", ours("80.0% · AUC 0.875"), yes, yes],
    ["Hosseini-Kivanani et al. 2024", "58 people, HC / MCI / AD", "CNN / RNN", "82% acc · AUC 0.86", no, no],
    ["Chen et al. 2020", "Clock drawings, 1,315 people", "Deep CNN", "96.7% acc", no, no],
    [ours("NeuroLens (clock score)"), "CDT.v3, 1,486 held-out", "8 transparent features", ours("AUC 0.805"), yes, yes],
  ];
  s.addTable(lit, { x: 0.6, y: 1.45, w: 12.15, colW: [3.0, 2.85, 2.55, 1.85, 0.95, 0.95], fontSize: 11, color: HEX.ink, border: { type: "solid", pt: 0.75, color: HEX.line }, rowH: 0.4, margin: [2, 6, 2, 6], objectName: "lit" });
  s.addText("Only the ParkinsonHW row uses the same data as ours: we match the deep model (90.0% vs 91.2%) while staying explainable and pressure-free. Image-based studies use different, small datasets, so their numbers are not directly comparable.",
    { x: 0.6, y: 6.25, w: 12.15, h: 0.6, fontSize: 11.5, color: HEX.ink2, margin: 0, isTextBox: true, objectName: "lit-note" });
  notes(s, "~40 s. The fair comparison is the first two rows: same phone dataset, our explainable ensemble is within about one point of the authors' deep model. Image models report higher accuracy on different, small image sets and give no explanation. No other study does both diseases on a phone.");

  // ---- 15. Thanks -------------------------------------------------------------------------------------------------
  s = pres.addSlide({ masterName: "NL_TITLE", sectionTitle: "Results" });
  s.addImage({ path: path.join(BRAND, "neurolens_logo.png"), x: 0.8, y: 0.9, w: 4.2, h: 1.4, objectName: "logo" });
  s.addImage({ path: path.join(BRAND, "nuces_logo.png"), x: 6.75, y: 0.95, w: 1.3, h: 1.3, objectName: "nuces" });
  s.addText("Thank you", { x: 0.8, y: 2.6, w: 7, h: 0.9, fontSize: 44, bold: true, color: HEX.ink, margin: 0, isTextBox: true, objectName: "thanks" });
  s.addText("Questions and live demo  ·  NeuroLens is a research screening tool, not a diagnosis.", { x: 0.8, y: 3.5, w: 7.4, h: 0.4, fontSize: 14, color: HEX.teal, bold: true, margin: 0, isTextBox: true, objectName: "thanks-sub" });
  credits(s, 0.8, 4.3, "FYP-2 Mid Evaluation  ·  S26-022-R (R&D)");
  s.addShape(pres.shapes.OVAL, { x: 8.55, y: 0.6, w: 6.6, h: 6.6, fill: { color: HEX.soft }, line: { color: HEX.soft }, objectName: "halo" });
  s.addImage({ path: IMG("phone_21_results_1.png"), x: 9.6, y: 1.0, w: 2.62, h: 5.6, objectName: "phone-heat" });
  notes(s, "Thank the panel; open questions.");

  const out = path.join(HERE, "NeuroLens_FYP2_Mid.pptx");
  await pres.writeFile({ fileName: out });
  await applyTheme(out, THEME);
  console.log("wrote", out);
})();
