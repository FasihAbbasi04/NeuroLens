// NeuroLens FYP-2 final evaluation deck. Run: node build_deck.js  ->  NeuroLens_FYP2_Final.pptx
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
const BP = JSON.parse(fs.readFileSync(path.join(HERE, "..", "..", "ml", "reports", "baselines.json"), "utf8"));
const pct = (v) => `${(100 * v).toFixed(1)}%`;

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
const HEX = { ink: "15222B", ink2: "4A5863", muted: "7A8791", line: "D8E0E3", teal: "0E6B66", soft: "E1F1EF", blue: "1F4E9C", blueBg: "E6EDF8",
  red: "B23A3A", redBg: "FBE6E4", green: "2E7D4F", greenBg: "E3F3E9", amber: "9A6212", amberBg: "FBF0DC", bg: "F4F7F7", white: "FFFFFF" };

async function icon(name, color = "#FFFFFF", size = 256) {
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(lu[name], { color, size, strokeWidth: 2 }));
  const buf = await sharp(Buffer.from(svg)).png().toBuffer();
  return "image/png;base64," + buf.toString("base64");
}

(async () => {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5
  pres.title = "NeuroLens: FYP-2 Final Evaluation";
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
  const hdr = (t) => ({ text: t, options: { bold: true, color: HEX.white, fill: { color: HEX.teal } } });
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
  credits(s, 0.8, 4.55, "FYP-2 Final Evaluation  ·  S26-022-R (R&D)");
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

  // ---- 3. Faculty feedback (verbatim) ------------------------------------------------------------------------------
  pres.addSection({ title: "Feedback" });
  s = pres.addSlide({ masterName: "NL_CONTENT", sectionTitle: "Feedback" });
  s.addText("Panel feedback from the FYP-II mid evaluation", { placeholder: "title" });
  card(s, 0.6, 1.45, 12.15, 3.95, HEX.bg, "fb-pres-card");
  s.addText("PANEL COMMENTS  ·  SCORE 32.7 / 40", { x: 0.85, y: 1.6, w: 6, h: 0.3, fontSize: 11, bold: true, color: HEX.teal, charSpacing: 2, margin: 0, isTextBox: true, objectName: "fb-pres-h" });
  s.addText('Outstanding work that should proceed to the incubation center, though gaps remain and current results are inaccurate and unreliable. The project relies on classical models rather than deep learning, so students should explore deep learning architectures and share the implementation of the base paper. Model detection performance and accuracy need improvement. Furthermore, testing must be conducted with real-time data from both healthy individuals and patients, incorporating cross-validation and evaluation by a domain doctor.', { x: 0.85, y: 1.95, w: 11.65, h: 3.35, fontSize: 18, color: HEX.ink, italic: true, margin: 0, valign: "top", isTextBox: true, objectName: "fb-pres-t" });
  card(s, 0.6, 5.55, 12.15, 1.3, HEX.bg, "fb-rep-card");
  s.addText("SUPERVISOR'S DIRECTION", { x: 0.85, y: 5.68, w: 6, h: 0.3, fontSize: 11, bold: true, color: HEX.teal, charSpacing: 2, margin: 0, isTextBox: true, objectName: "fb-rep-h" });
  s.addText('Start writing the research paper, and collect data from real patients.', { x: 0.85, y: 6.0, w: 11.65, h: 0.8, fontSize: 15, color: HEX.ink, italic: true, margin: 0, valign: "top", isTextBox: true, objectName: "fb-rep-t" });
  notes(s, "Panel comments quoted exactly as received. Say: we took every point on board; the next slide shows what we did for each.");

  // ---- 3b. How we addressed the feedback ------------------------------------------------------------------------------
  s = pres.addSlide({ masterName: "NL_CONTENT", sectionTitle: "Feedback" });
  s.addText("How we addressed the feedback", { placeholder: "title" });
  const fixes = [
    ["Explore deep learning", "Hybrid model: deep 1D-CNN + BiGRU network combined with our explainable ensemble, live in the app"],
    ["Share the base paper implementation", "Zhu et al. 2025 re-implemented in code: 97.0% on the same data; its network is our deep branch"],
    ["Improve performance and accuracy", "Parkinson's 90.0% \u2192 96.1% (AUC 0.996), never worse on any of 30 folds; Alzheimer's now combines clock + memory"],
    ["Results inaccurate and unreliable", "Permutation tests, 95% CIs, identical-fold comparisons; clock score tested on 918 independent people (AUC 0.715)"],
    ["Real-time data: healthy and patients", "Pilot on real phones with healthy volunteers (live link + encrypted database); patient protocol and consent (English/Urdu) ready"],
    ["Cross-validation", "Subject-level nested 10-fold \u00d7 3 for every model; ensemble, deep and hybrid on identical folds"],
    ["Evaluation by a domain doctor", "Neurologist evaluation form in the protocol; hospitals and Alzheimer's Pakistan contacted"],
    ["Supervisor: write the paper", "Research paper draft (IEEE format) with all results, the hybrid model and the base-paper comparison"],
  ];
  for (let i = 0; i < fixes.length; i++) {
    const y = 1.45 + i * 0.66;
    card(s, 0.6, y, 12.15, 0.58, i % 2 ? HEX.white : HEX.bg, `fix-card${i}`);
    s.addImage({ data: await icon("LuCircleCheck", "#2E7D4F"), x: 0.78, y: y + 0.14, w: 0.3, h: 0.3, objectName: `fix-check${i}` });
    s.addText(fixes[i][0], { x: 1.2, y: y + 0.04, w: 3.4, h: 0.5, fontSize: 12, bold: true, color: HEX.ink, margin: 0, valign: "middle", isTextBox: true, objectName: `fix-h${i}` });
    s.addText(fixes[i][1], { x: 4.7, y: y + 0.04, w: 7.9, h: 0.5, fontSize: 11, color: HEX.ink2, margin: 0, valign: "middle", isTextBox: true, objectName: `fix-t${i}` });
  }
  notes(s, "1 minute. Walk down the list: results, complete implementation, live demo, base paper re-implemented and updated to 2025, iterations, scope, references.");

  // ---- 3c. Work since the mid evaluation ------------------------------------------------------------------------
  s = pres.addSlide({ masterName: "NL_CONTENT", sectionTitle: "Feedback" });
  s.addText("Work done since the mid evaluation", { placeholder: "title" });
  const since = [
    ["LuLayers", "Hybrid deep model", "1D-CNN + BiGRU + explainable ensemble. Parkinson's 90.0% \u2192 96.1%, AUC 0.996"],
    ["LuBadgeCheck", "Base paper in code", "Zhu et al. 2025 re-implemented: 97.0% on the same 58 people; its network is our deep branch"],
    ["LuBrain", "Alzheimer's level", "Timing model + clock score + memory score combined, so a wrong clock can no longer read as 'no signs'"],
    ["LuClock", "External clock test", "918 people with MoCA scores (Thailand): MCI detected without retraining; hybrid AUC 0.715"],
    ["LuDatabase", "Real-phone testing", "Pilot with healthy volunteers on their own phones via live link + QR; two issues found and fixed"],
    ["LuListChecks", "Research paper", "IEEE-format draft with methods, results and the base-paper comparison"],
  ];
  for (let i = 0; i < since.length; i++) {
    const x = 0.6 + (i % 3) * 4.1, y = 1.5 + Math.floor(i / 3) * 2.65;
    card(s, x, y, 3.85, 2.45, i === 0 ? HEX.soft : HEX.bg, `since-card${i}`);
    await iconDot(s, since[i][0], x + 0.25, y + 0.25, 0.6);
    s.addText(since[i][1], { x: x + 1.0, y: y + 0.3, w: 2.7, h: 0.5, fontSize: 16, bold: true, color: HEX.ink, margin: 0, valign: "middle", isTextBox: true, objectName: `since-h${i}` });
    s.addText(since[i][2], { x: x + 0.25, y: y + 1.0, w: 3.4, h: 1.3, fontSize: 13, color: HEX.ink2, margin: 0, valign: "top", isTextBox: true, objectName: `since-t${i}` });
  }
  notes(s, "2-4 minutes. The six pieces of work since the mid evaluation. Lead with the hybrid deep model, the panel's main request. Add the number of people tested on the live link.");

  // ---- 4. Pipeline ------------------------------------------------------------------------------------------------
  pres.addSection({ title: "Progress" });
  s = pres.addSlide({ masterName: "NL_CONTENT", sectionTitle: "Progress" });
  s.addText("From six drawings to an explained result", { placeholder: "title" });
  const stages = [
    ["LuPenLine", "6 drawing tasks", "Spiral, wave, 3 lines,\nback-and-forth line,\nclock 11:10, memory"],
    ["LuSpline", "Touch strokes", "x, y in mm, time in ms,\nfinger up/down;\nno pressure needed"],
    ["LuSigma", "30 features + extras", "Speed, jerk [11], pauses,\nspiral/wave geometry,\nclock and memory content"],
    ["LuLayers", "Ensembles", "RF [6] + SVM [7] +\nXGBoost [8] per disease;\nclock and memory scores"],
    ["LuScanEye", "Explained report", "Risk level, SHAP [9]\nper activity, heatmap\non the drawing"],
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
  const stack = [["LuSmartphone", "React Native (Expo) app"], ["LuServer", "Python FastAPI"], ["LuDatabase", "MongoDB"], ["LuShieldCheck", "JWT + AES-256 at rest"], ["LuQrCode", "Public link + QR code"]];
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
  s.addText([{ text: "34 automated tests passing", options: { bold: true, color: HEX.teal } }, { text: "  ·  features, models, SHAP additivity, clock, memory, heatmaps, API security, full app walkthrough", options: { color: HEX.ink2 } }],
    { x: 0.6, y: 6.6, w: 11.5, h: 0.4, fontSize: 12, margin: 0, isTextBox: true, objectName: "tests" });
  notes(s, "~50 s. Eight modules, all working and integrated. Mention one fix the panel will care about: the original plan mapped DARWIN, an Alzheimer's dataset, to Parkinson's; we corrected it. Close on the automated tests.");

  // ---- 5b. FYP-1 targets vs achieved ------------------------------------------------------------------------------
  s = pres.addSlide({ masterName: "NL_CONTENT", sectionTitle: "Progress" });
  s.addText("FYP-1 targets vs what we achieved", { placeholder: "title" });
  const ok = (t) => ({ text: t, options: { bold: true, color: HEX.green } });
  const pend = (t) => ({ text: t, options: { bold: true, color: HEX.amber } });
  const tgt = [
    [hdr("Target set in FYP-1 (proposal V3)"), hdr("Achieved at FYP-2 mid"), hdr("Status")],
    ["Parkinson's accuracy 75–85% (minimum 70%)", "90.0% · AUC 0.956 (95% CI 81–97%)", ok("Above target")],
    ["Alzheimer's accuracy 75–85% (minimum 70%)", "80.0% · AUC 0.875 (95% CI 74–86%)", ok("Met")],
    ["Sensitivity ≥ 65%", "86% (Parkinson's) · 81% (Alzheimer's)", ok("Met")],
    ["RF, SVM, XGBoost with 10-fold cross-validation", "Soft-voting ensemble, nested CV (stricter)", ok("Met")],
    ["30 pressure-free features (14 PD + 16 AD)", "All 30 implemented and tested", ok("Met")],
    ["SHAP explanations for every result", "SHAP per feature and per activity + heatmaps", ok("Met")],
    ["4 tasks: spiral, lines, clock, memory", "All 4, plus wave and back-and-forth line", ok("Met")],
    ["Cross-device variance < 10% (5 Android, 3 iOS)", "Groundwork: phone ↔ tablet test, calibration plan", pend("Final phase")],
  ];
  s.addTable(tgt, { x: 0.6, y: 1.5, w: 12.15, colW: [4.6, 5.55, 2.0], fontSize: 13, color: HEX.ink, border: { type: "solid", pt: 0.75, color: HEX.line }, rowH: 0.52, margin: [3, 8, 3, 8], objectName: "targets" });
  s.addText("Targets from our FYP-1 report and proposal V3. At FYP-1 no model was trained; every number above is from nested cross-validation on public datasets.",
    { x: 0.6, y: 6.3, w: 12.15, h: 0.5, fontSize: 12, color: HEX.ink2, margin: 0, isTextBox: true, objectName: "targets-note" });
  notes(s, "~30 s. Before vs now: at FYP-1 we had targets and no trained models. Every accuracy target is met or beaten; the one open item, cross-device validation, is the main goal of the final phase.");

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

  // ---- 7. Working on now and goals for the final evaluation --------------------------------------------------------
  pres.addSection({ title: "Remaining work" });
  s = pres.addSlide({ masterName: "NL_CONTENT", sectionTitle: "Remaining work" });
  s.addText("Status and next steps", { placeholder: "title" });
  step(s, "NEXT STEPS", 0.6, 1.5, 4);
  const now = [
    ["LuUsers", "Real-phone testing", "Live link and encrypted database: volunteers test on their own phones; dataset export ready"],
    ["LuShieldCheck", "Ethics and hospitals", "Protocol and consent (English/Urdu) ready; Alzheimer's Pakistan, NARF and hospital neurology contacted"],
    ["LuMail", "More data", "NHATS registration pending; DARWIN-RAW and Johns Hopkins requests for raw Alzheimer's signals"],
    ["LuRuler", "Device robustness", "Per-device calibration with healthy users; study on at least 5 phones"],
  ];
  for (let i = 0; i < now.length; i++) {
    const y = 1.9 + i * 1.12;
    await iconDot(s, now[i][0], 0.6, y, 0.52, HEX.soft, "#0E6B66");
    s.addText(now[i][1], { x: 1.3, y: y - 0.04, w: 4.4, h: 0.36, fontSize: 15, bold: true, color: HEX.ink, margin: 0, isTextBox: true, objectName: `now-h${i}` });
    s.addText(now[i][2], { x: 1.3, y: y + 0.33, w: 4.4, h: 0.6, fontSize: 12, color: HEX.ink2, margin: 0, valign: "top", isTextBox: true, objectName: `now-t${i}` });
  }
  step(s, "FINAL DELIVERABLES", 6.25, 1.5, 6);
  const goalsF = [
    ["Hybrid deep model in the app", "Parkinson's 96.1%, explanations kept", "Done"],
    ["Base papers implemented and compared", "Zhu 2025 and Cilia 2022 on the same data", "Done"],
    ["Research paper", "IEEE draft ready; patient results to be added", "Draft ready"],
    ["Patient study with a neurologist", "30 PD, 30 AD/MCI, 30 healthy after ethics approval", "In progress"],
    ["Final report and documentation", "Report, codebase and setup guides, 38 automated tests", "Done"],
  ];
  for (let i = 0; i < goalsF.length; i++) {
    const y = 1.88 + i * 0.9;
    card(s, 6.25, y, 6.5, 0.8, i === 3 ? HEX.amberBg : HEX.bg, `goalf-card${i}`);
    s.addText(goalsF[i][0], { x: 6.45, y: y + 0.07, w: 4.6, h: 0.32, fontSize: 13.5, bold: true, color: HEX.ink, margin: 0, isTextBox: true, objectName: `goalf-h${i}` });
    s.addText(goalsF[i][1], { x: 6.45, y: y + 0.4, w: 4.6, h: 0.36, fontSize: 11, color: HEX.ink2, margin: 0, isTextBox: true, objectName: `goalf-t${i}` });
    s.addText(goalsF[i][2], { x: 11.0, y: y + 0.2, w: 1.6, h: 0.4, fontSize: 11, bold: true, align: "right", color: i === 3 ? HEX.amber : HEX.green, margin: 0, isTextBox: true, objectName: `goalf-s${i}` });
  }
  s.addText("Out of scope for this FYP: clinical validation on patients, which needs a hospital partnership and ethics approval beyond a student project.",
    { x: 0.6, y: 6.45, w: 12.15, h: 0.4, fontSize: 11.5, italic: true, color: HEX.ink2, margin: 0, isTextBox: true, objectName: "scope-note" });
  notes(s, "1 minute. Left: what the team is doing this month. Right: what we commit to show at the final evaluation. The NHATS goal depends on data access, so it is marked conditional. We are explicit that patient trials are outside a student project.");

  // ---- 8. Divider -------------------------------------------------------------------------------------------------
  pres.addSection({ title: "Results" });
  s = pres.addSlide({ masterName: "NL_DIVIDER", sectionTitle: "Results" });
  s.addText("Demo and preliminary results", { placeholder: "title" });
  s.addText("Live demo first, then the methodology, results, verification and comparison with published work.", { x: 0.8, y: 4.2, w: 7.5, h: 0.8, fontSize: 16, color: HEX.ink2, margin: 0, valign: "top", isTextBox: true, objectName: "divider-sub" });
  s.addImage({ path: path.join(BRAND, "neurolens_mark.png"), x: 9.0, y: 1.4, w: 3.9, h: 3.9, objectName: "mark" });
  notes(s, "Switch to the live demo here (app in the browser at phone size, or Expo Go on a phone), then come back for the results.");

  // ---- 8b. Methodology, step by step -----------------------------------------------------------------------------
  s = pres.addSlide({ masterName: "NL_CONTENT", sectionTitle: "Results" });
  s.addText("Methodology: from touch strokes to a decision", { placeholder: "title" });
  const meth = [
    ["LuSmartphone", "1  Capture & preprocess", ["Card calibration → millimetres on any phone", "OS touch timestamps (ms), finger up/down", "Quality gate: ≥ 30 points, ≥ 1 s, ≥ 30 Hz", "Resample to 100 Hz, Savitzky–Golay smoothing"]],
    ["LuSigma", "2  Extract features", ["PD: 14 proposal features per task (7 kinematic, 4 temporal, 3 geometric) + 5 movement extras [11]", "AD: timing, pen lifts, speed, size (DARWIN-compatible)", "Clock: 8 content checks (CNN digit reader [5]) + 4 timing", "Memory: 4 recall features"]],
    ["LuLayers", "3  Model & decide", ["RF [6] + SVM [7] + XGBoost [8] ensemble; Parkinson's hybrid with 1D-CNN + BiGRU [1]", "Impute + scale inside each CV fold; hyper-parameters by inner CV [10]", "Threshold set for ≥ 80% sensitivity", "3 or more inputs outside the training range → Inconclusive"]],
    ["LuScanEye", "4  Explain", ["SHAP [9] per feature, summed per drawing", "Plain-language biomarker names, healthy percentiles", "Heatmap on the user's own line: tremor, slowness, pauses", "Weighted by the SHAP push towards risk"]],
  ];
  for (let i = 0; i < meth.length; i++) {
    const x = 0.6 + i * 3.08;
    card(s, x, 1.45, 2.88, 3.9, i === 2 ? HEX.soft : HEX.bg, `meth-card${i}`);
    await iconDot(s, meth[i][0], x + 0.2, 1.62, 0.55);
    s.addText(meth[i][1], { x: x + 0.85, y: 1.62, w: 1.95, h: 0.55, fontSize: 14, bold: true, color: HEX.ink, margin: 0, valign: "middle", isTextBox: true, objectName: `meth-h${i}` });
    s.addText(meth[i][2].map((t, k) => ({ text: t, options: { bullet: { indent: 12 }, breakLine: k < meth[i][2].length - 1 } })),
      { x: x + 0.18, y: 2.32, w: 2.58, h: 2.95, fontSize: 12.5, color: HEX.ink2, paraSpaceAfter: 6, margin: 0, valign: "top", isTextBox: true, objectName: `meth-t${i}` });
    if (i < 3) s.addShape(pres.shapes.RIGHT_ARROW, { x: x + 2.9, y: 3.2, w: 0.17, h: 0.3, fill: { color: HEX.teal }, line: { color: HEX.teal }, objectName: `meth-arrow${i}` });
  }
  card(s, 0.6, 5.5, 12.15, 1.25, HEX.blueBg, "meth-ad-card");
  s.addText([
    { text: "Alzheimer's is a hybrid decision (proposal design):  ", options: { bold: true, color: HEX.blue } },
    { text: "timing model level, raised to Moderate when the clock score is ≤ 3/5 (impaired on the NHATS scale, the cut-off validated at AUC 0.805) and to Elevated when it is ≤ 2/5 or when an impaired clock and a low memory score agree. A wrong clock drawn at normal speed can therefore no longer read as \u201cno signs\u201d.", options: { color: HEX.ink } },
  ], { x: 0.85, y: 5.58, w: 11.7, h: 1.1, fontSize: 12, margin: 0, valign: "middle", isTextBox: true, objectName: "meth-ad" });
  notes(s, "~45 s. Four steps, the same code for public datasets and for the phone: capture and clean the touch signal, compute the proposal features, score with the ensemble at a screening threshold, explain with SHAP and heatmaps. Bottom: Alzheimer's combines three tests, so content errors in the clock count even when timing looks normal.");

  // ---- 9. Methodology ---------------------------------------------------------------------------------------------
  s = pres.addSlide({ masterName: "NL_CONTENT", sectionTitle: "Results" });
  s.addText("Datasets and evaluation protocol", { placeholder: "title" });
  const rows = [
    [hdr("Dataset"), hdr("Used for"), hdr("People")],
    ["ParkinsonHW [1], finger on phone", "Parkinson's model", "58 (28 PD)"],
    ["PaHaW [2], pen tablet, pressure removed", "External test", "75 (37 PD)"],
    ["DARWIN [3], lines + clock tasks", "Alzheimer's model", "174 (89 AD)"],
    ["CDT.v3 clock scans [4], NHATS 0–5 score", "Clock score", "2,980 drawings"],
    ["MNIST [5] + real clock digits from CDT.v3", "Clock digit reader", "35,859 digits"],
  ];
  s.addTable(rows, { x: 0.6, y: 1.55, w: 7.3, colW: [3.9, 1.9, 1.5], fontSize: 13, color: HEX.ink, border: { type: "solid", pt: 0.75, color: HEX.line }, rowH: 0.7, margin: [3, 6, 3, 6], objectName: "datasets" });
  step(s, "VALIDATION PROTOCOL", 8.35, 1.55, 4);
  const proto = [
    ["LuShuffle", "Nested cross-validation [10]", "Inner 5-fold grid search, outer 10-fold × 3 repeats"],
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

  // ---- 13b. Hybrid PD model -----------------------------------------------------------------------------------------
  s = pres.addSlide({ masterName: "NL_CONTENT", sectionTitle: "Results" });
  s.addText("Hybrid deep model: Parkinson's 90.0% \u2192 96.1%", { placeholder: "title" });
  s.addChart(pres.charts.BAR, [{ name: "Accuracy", labels: ["Ensemble (explainable)", "Deep 1D-CNN + BiGRU", "Hybrid (deployed)"], values: [0.900, 0.972, 0.961] }], {
    x: 0.5, y: 1.45, w: 6.4, h: 4.5, barDir: "col", chartColors: ["9FC9C5", "7FA9C9", HEX.teal], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0%",
    valAxisMinVal: 0.8, valAxisMaxVal: 1.0, valAxisLabelFormatCode: "0%", valGridLine: { color: "E4EAEC", size: 0.75 }, catGridLine: { style: "none" }, showLegend: false,
    showTitle: true, title: "Accuracy on identical folds (58 people, 10-fold \u00d7 3)", titleFontSize: 13, titleColor: HEX.ink, ...chartText, objectName: "hy-chart" });
  const hy = [["0.996", "AUC", "95% CI 0.978\u20131.000"], ["95.6 / 96.7%", "sensitivity / specificity", "out-of-fold"], ["30 / 30", "folds better or equal", "never worse than the ensemble"]];
  for (let i = 0; i < hy.length; i++) {
    const y = 1.5 + i * 1.55;
    card(s, 7.15, y, 3.0, 1.35, i === 0 ? HEX.soft : HEX.bg, `hy-stat${i}`);
    s.addText(hy[i][0], { x: 7.35, y: y + 0.12, w: 2.7, h: 0.6, fontSize: 24, bold: true, color: HEX.teal, margin: 0, isTextBox: true, objectName: `hy-n${i}` });
    s.addText([{ text: hy[i][1], options: { bold: true, color: HEX.ink, breakLine: true } }, { text: hy[i][2], options: { color: HEX.ink2 } }],
      { x: 7.35, y: y + 0.72, w: 2.7, h: 0.55, fontSize: 10.5, margin: 0, isTextBox: true, objectName: `hy-l${i}` });
  }
  s.addImage({ path: IMG("phone_20_results_top.png"), x: 10.45, y: 1.3, w: 2.45, h: 5.1, objectName: "phone-hybrid" });
  s.addText("Explanations kept: half of each score comes from named features (SHAP), and blue shading shows where the deep model reacted.",
    { x: 0.6, y: 6.2, w: 9.6, h: 0.55, fontSize: 12, color: HEX.ink2, margin: 0, isTextBox: true, objectName: "hy-note" });
  notes(s, "~1 minute. The panel asked for deep learning. Same 58 people, same folds: ensemble 90.0%, deep network 97.2%, hybrid 96.1%. We deploy the hybrid because it keeps the explanation. Caveat: 58 people from one dataset; the patient study will confirm.");

  // ---- 13c. Pilot test on real phones ------------------------------------------------------------------------------
  s = pres.addSlide({ masterName: "NL_CONTENT", sectionTitle: "Results" });
  s.addText("Pilot test on real phones (healthy volunteers)", { placeholder: "title" });
  const pilot = [
    [hdr("#"), hdr("Age"), hdr("Spiral time"), hdr("Parkinson's"), hdr("Alzheimer's"), hdr("Note")],
    ["1", "60\u201369", "2.4 s", "Inconclusive", "Low", "Drawn far too fast \u2192 app now asks for a slower redo"],
    ["2", "< 40", "6.0 s", { text: "Low \u2713", options: { color: HEX.green, bold: true } }, "Moderate", "Clock drawn carelessly (numbers misplaced)"],
    ["3", "< 40", "7.8 s", { text: "Low \u2713", options: { color: HEX.green, bold: true } }, "Moderate", "Borderline: score 31, Moderate starts at 30"],
  ];
  s.addTable(pilot, { x: 0.6, y: 1.5, w: 7.6, colW: [0.4, 0.8, 1.05, 1.25, 1.2, 2.9], fontSize: 11.5, color: HEX.ink,
    border: { type: "solid", pt: 0.75, color: HEX.line }, rowH: 0.55, margin: [3, 5, 3, 5], objectName: "pilot-table" });
  card(s, 0.6, 4.05, 7.6, 1.0, HEX.soft, "pilot-sum");
  s.addText([{ text: "Parkinson's: 2 of 2 valid tests correctly Low.  ", options: { bold: true, color: HEX.teal } },
    { text: "Alzheimer's is cautious on young phone users: its model was trained on elderly people writing with a pen on a tablet.", options: { color: HEX.ink2 } }],
    { x: 0.8, y: 4.1, w: 7.2, h: 0.9, fontSize: 12.5, margin: 0, valign: "middle", isTextBox: true, objectName: "pilot-sum-t" });
  step(s, "FIXED AFTER REAL TESTING", 8.55, 1.5, 4.2);
  const learned = [
    ["LuTimer", "Too-fast drawings", "Spiral or wave under 2.5 s now triggers a calm redo (fastest healthy reference: 2.8 s)"],
    ["LuRuler", "Template differences", "Template-size measures no longer cause a false Inconclusive"],
    ["LuSmartphone", "Next: device calibration", "Healthy reference per phone, the step already planned on our roadmap"],
  ];
  for (let i = 0; i < learned.length; i++) {
    const y = 1.9 + i * 1.3;
    await iconDot(s, learned[i][0], 8.55, y, 0.52, HEX.soft, "#0E6B66");
    s.addText(learned[i][1], { x: 9.25, y: y - 0.04, w: 3.5, h: 0.36, fontSize: 14, bold: true, color: HEX.ink, margin: 0, isTextBox: true, objectName: `learn-h${i}` });
    s.addText(learned[i][2], { x: 9.25, y: y + 0.32, w: 3.5, h: 0.8, fontSize: 11.5, color: HEX.ink2, margin: 0, valign: "top", isTextBox: true, objectName: `learn-t${i}` });
  }
  s.addText("Pilot usability test: anonymous, verbal consent, healthy volunteers. Testing with patients requires ethics approval; the protocol and consent forms are ready.",
    { x: 0.6, y: 6.25, w: 12.15, h: 0.5, fontSize: 11, italic: true, color: HEX.ink2, margin: 0, isTextBox: true, objectName: "pilot-note" });
  notes(s, "~1 minute. The panel asked for real-time data. Healthy volunteers tested the live app on their own phones. Parkinson's was correct on both valid tests. Real testing exposed two issues (too-fast drawings, template-size mismatch) that we fixed the same day. Be honest that the Alzheimer's model is cautious on young phone users and that device calibration is the next step.");

  // ---- 14a. Base papers re-implemented -----------------------------------------------------------------------------
  s = pres.addSlide({ masterName: "NL_CONTENT", sectionTitle: "Results" });
  s.addText("Base papers re-implemented on the same data", { placeholder: "title" });
  const bpChart = (x, title, labels, values, colors, name) => s.addChart(pres.charts.BAR, [{ name: "Accuracy", labels, values }], {
    x, y: 2.35, w: 5.95, h: 3.35, barDir: "bar", chartColors: colors, showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0%",
    valAxisMinVal: 0.5, valAxisMaxVal: 1.08, valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" }, showLegend: false,
    showTitle: true, title, titleFontSize: 12, titleColor: HEX.ink, ...chartText, catAxisLabelFontSize: 11, objectName: name,
  });
  const z = BP.zhu2025, c = BP.cilia2022;
  card(s, 0.6, 1.45, 5.95, 0.82, HEX.soft, "bp-pd-card");
  s.addText([{ text: "Parkinson's · Zhu et al. 2025 [1]", options: { bold: true, color: HEX.teal, breakLine: true } },
    { text: "1D-CNN + BiGRU on motion signals; ParkinsonHW, 58 people (our data)", options: { color: HEX.ink2, fontSize: 11 } }],
    { x: 0.8, y: 1.5, w: 5.6, h: 0.72, fontSize: 14, margin: 0, valign: "middle", isTextBox: true, objectName: "bp-pd-h" });
  bpChart(0.5, "Accuracy, spiral + wave", ["NeuroLens hybrid", "Zhu, re-run by us", "Zhu, paper reports"],
    [0.961, z.ours.accuracy, z.reported.accuracy], [HEX.teal, "7FA9C9", "B9C7CC"], "bp-pd-chart");
  card(s, 6.8, 1.45, 5.95, 0.82, HEX.soft, "bp-ad-card");
  s.addText([{ text: "Alzheimer's · Cilia et al. 2022 [3]", options: { bold: true, color: HEX.teal, breakLine: true } },
    { text: "Best classifier per task + majority vote; DARWIN, 174 people", options: { color: HEX.ink2, fontSize: 11 } }],
    { x: 7.0, y: 1.5, w: 5.6, h: 0.72, fontSize: 14, margin: 0, valign: "middle", isTextBox: true, objectName: "bp-ad-h" });
  bpChart(6.7, "Accuracy", ["NeuroLens: 2 phone tasks", "Cilia, re-run: 2 phone tasks", "Cilia, re-run: 25 pen tasks", "Cilia, paper reports [19]"],
    [0.800, c.ours_phone.accuracy, c.ours_full.accuracy, c.reported.accuracy], [HEX.teal, "7FA9C9", "7FA9C9", "B9C7CC"], "bp-ad-chart");
  s.addText(BP.takeaway || "", { x: 0.6, y: 5.85, w: 12.15, h: 0.95, fontSize: 12, color: HEX.ink2, margin: 0, valign: "top", isTextBox: true, objectName: "bp-note" });
  notes(s, "~45 s. The panel asked for base-paper results. We re-implemented both base papers from their descriptions and ran them with the same 10-fold x 3 protocol as NeuroLens. " + (BP.notes || ""));

  // ---- 14b. Comparison with base papers and published work ---------------------------------------------------------
  s = pres.addSlide({ masterName: "NL_CONTENT", sectionTitle: "Results" });
  s.addText("Base papers and published work vs NeuroLens", { placeholder: "title" });
  const yes = { text: "Yes", options: { color: HEX.green, bold: true } }, no = { text: "No", options: { color: HEX.muted } };
  const ours = (t) => ({ text: t, options: { bold: true, color: HEX.teal } });
  const base = (t) => ({ text: t, options: { bold: true } });
  const fill = (row, color) => row.map((cell) => (typeof cell === "string" ? { text: cell, options: { fill: { color } } } : { text: cell.text, options: { ...cell.options, fill: { color } } }));
  const res = (m) => `${pct(m.accuracy)} · AUC ${m.auc.toFixed(3)}`;
  const lit = [
    [hdr("Study"), hdr("Data"), hdr("Method"), hdr("Result"), hdr("Explains"), hdr("Phone")],
    fill([base("Zhu et al. 2025 [1] — base paper"), "ParkinsonHW, 58 people", "1D-CNN + BiGRU", "91.2% · AUC 0.949", no, yes], HEX.bg),
    fill([base("Zhu et al. 2025 — re-run by us"), "ParkinsonHW, 58 people", "1D-CNN + BiGRU", res(z.ours), no, yes], HEX.bg),
    fill([ours("NeuroLens hybrid (Parkinson's)"), "ParkinsonHW, 58 people", "Ensemble + 1D-CNN/BiGRU", ours("96.1% · AUC 0.996"), yes, yes], HEX.soft),
    fill([base("Cilia et al. 2022 [3] — base paper"), "DARWIN, 25 pen tasks", "Per-task classifiers + vote", "94.3% acc [19]", no, no], HEX.bg),
    fill([base("Cilia et al. 2022 — re-run by us"), "DARWIN, 2 phone-like tasks", "Per-task classifiers + vote", res(c.ours_phone), no, yes], HEX.bg),
    fill([ours("NeuroLens (Alzheimer's)"), "DARWIN, 2 phone-like tasks", "RF+SVM+XGB", ours("80.0% · AUC 0.875"), yes, yes], HEX.soft),
    ["Sahin & Akman Aydin 2025 [12]", "Pen handwriting signals", "Multimodal CNN", "97.9% acc", no, no],
    ["Razaq et al. 2025 [13]", "Spiral and wave images", "EfficientNetV2-S", "98.7% acc (spiral)", no, no],
    ["Impedovo et al. 2018 [14]", "PaHaW, pen tablet", "Dynamic handwriting features", "74.8% acc", "Partly", no],
    ["Gong et al. 2026 [15]", "DARWIN raw, 25 pen tasks", "Segment-level deep model", "92.6% bal. acc", "Partly", no],
    ["Thebaud et al. 2024 [16]", "Handwriting, AD vs controls", "Interpretable features", "up to 87% acc", yes, no],
    ["Chen et al. 2020 [17]", "Clock drawings, 1,315 people", "Deep CNN", "96.7% acc (screening)", no, no],
    [ours("NeuroLens (clock score)"), "CDT.v3 [4], 1,486 held-out", "8 transparent features", ours("AUC 0.805"), yes, yes],
  ];
  s.addTable(lit, { x: 0.6, y: 1.4, w: 12.15, colW: [3.25, 2.6, 2.45, 1.95, 0.95, 0.95], fontSize: 10, color: HEX.ink, border: { type: "solid", pt: 0.75, color: HEX.line }, rowH: 0.31, margin: [1, 6, 1, 6], objectName: "lit" });
  s.addText(BP.comparison_note || "", { x: 0.6, y: 6.2, w: 12.15, h: 0.65, fontSize: 11, color: HEX.ink2, margin: 0, valign: "top", isTextBox: true, objectName: "lit-note" });
  notes(s, "~40 s. Shaded rows are the fair comparison: same data and same evaluation. Other studies use pen tablets, scanned images or other tasks, so their numbers are not directly comparable. No other study screens both diseases on a phone with explanations.");

  // ---- References -------------------------------------------------------------------------------------------------
  s = pres.addSlide({ masterName: "NL_CONTENT", sectionTitle: "Results" });
  s.addText("References", { placeholder: "title" });
  const refs = [
    "Z. Zhu, E. Wu, P. Leng, J. Sun, M. Ma, Z. Pan, “Finger drawing on smartphone screens enables early Parkinson’s disease detection through hybrid 1D-CNN and BiGRU deep learning architecture,” PLOS One, 20(7), e0327733, 2025.",
    "P. Drotár, J. Mekyska, I. Rektorová, L. Masarová, Z. Smékal, M. Faundez-Zanuy, “Evaluation of handwriting kinematics and pressure for differential diagnosis of Parkinson’s disease,” Artificial Intelligence in Medicine, 67, 39–46, 2016.",
    "N. D. Cilia, G. De Gregorio, C. De Stefano, F. Fontanella, A. Marcelli, A. Parziale, “Diagnosing Alzheimer’s disease from on-line handwriting: A novel dataset and performance benchmarking,” Eng. Appl. of Artificial Intelligence, 111, 104822, 2022.",
    "CDT – v3 (icloud_robo), clock drawing dataset, Roboflow Universe, CC BY 4.0, universe.roboflow.com/cdt-acaci/cdt-ejwb1 (exported Apr. 2024).",
    "Y. LeCun, L. Bottou, Y. Bengio, P. Haffner, “Gradient-based learning applied to document recognition,” Proc. IEEE, 86(11), 2278–2324, 1998.",
    "L. Breiman, “Random forests,” Machine Learning, 45(1), 5–32, 2001.",
    "C. Cortes, V. Vapnik, “Support-vector networks,” Machine Learning, 20(3), 273–297, 1995.",
    "T. Chen, C. Guestrin, “XGBoost: A scalable tree boosting system,” Proc. 22nd ACM SIGKDD, 785–794, 2016.",
    "S. M. Lundberg, S.-I. Lee, “A unified approach to interpreting model predictions,” NeurIPS 30, 2017 (arXiv:1705.07874).",
    "S. Varma, R. Simon, “Bias in error estimation when using cross-validation for model selection,” BMC Bioinformatics, 7, 91, 2006.",
    "N. Hogan, D. Sternad, “Sensitivity of smoothness measures to movement duration, amplitude, and arrests,” J. Motor Behavior, 41(6), 529–534, 2009.",
    "E. Sahin, E. Akman Aydin, “A multimodal convolutional neural network model for Parkinson’s disease diagnosis based on fused handwriting dynamics signals,” J. Medical Systems, 49, 132, 2025.",
    "A. Razaq, S. Ramzan, S. Jabbar, M. M. Iqbal, M. A. Habib, U. Raza, “A deep learning framework for early Parkinson’s disease detection: Leveraging spiral and wave handwriting tasks with EfficientNetV2-S,” Diagnostics, 15(21), 2795, 2025.",
    "D. Impedovo, G. Pirlo, G. Vessio, “Dynamic handwriting analysis for supporting earlier Parkinson’s disease diagnosis,” Information, 9(10), 247, 2018.",
    "C. Gong, H. Qin, M. A. El-Yacoubi, “Segment-level risk discovery in online handwriting for Alzheimer’s disease detection,” arXiv:2609.29384, 2026.",
    "T. Thebaud, A. Favaro, C. Chen, G. Chavez, L. Moro-Velazquez, A. Butala, N. Dehak, “Interpretable features for the assessment of neurodegenerative diseases through handwriting analysis,” arXiv:2409.08303, 2024.",
    "S. Chen, D. Stromer, H. A. Alabdalrahim, S. Schwab, M. Weih, A. Maier, “Automatic dementia screening and scoring by applying deep learning on clock-drawing tests,” Scientific Reports, 10, 20854, 2020.",
    "National Health and Aging Trends Study (NHATS), Johns Hopkins Bloomberg School of Public Health, www.nhats.org.",
    "S. Ul Rehman, U. Mitra, “Cognitive handwriting insights for Alzheimer’s diagnosis: A hybrid framework,” Information, 16(3), 249, 2025."
];
  const col = (from, to) => refs.slice(from, to).map((r, k) => ({ text: `[${from + k + 1}]  ${r}`, options: { breakLine: from + k + 1 < to } }));
  s.addText(col(0, 10), { x: 0.6, y: 1.4, w: 6.0, h: 5.4, fontSize: 9, color: HEX.ink2, paraSpaceAfter: 5, margin: 0, valign: "top", isTextBox: true, objectName: "refs-a" });
  s.addText(col(10, 19), { x: 6.85, y: 1.4, w: 5.9, h: 5.4, fontSize: 9, color: HEX.ink2, paraSpaceAfter: 5, margin: 0, valign: "top", isTextBox: true, objectName: "refs-b" });
  notes(s, "Not presented; shown if the panel asks about sources. Every reference was checked against Crossref or the publisher's record.");

  // ---- 15. Thanks -------------------------------------------------------------------------------------------------
  s = pres.addSlide({ masterName: "NL_TITLE", sectionTitle: "Results" });
  s.addImage({ path: path.join(BRAND, "neurolens_logo.png"), x: 0.8, y: 0.9, w: 4.2, h: 1.4, objectName: "logo" });
  s.addImage({ path: path.join(BRAND, "nuces_logo.png"), x: 6.75, y: 0.95, w: 1.3, h: 1.3, objectName: "nuces" });
  s.addText("Thank you", { x: 0.8, y: 2.6, w: 7, h: 0.9, fontSize: 44, bold: true, color: HEX.ink, margin: 0, isTextBox: true, objectName: "thanks" });
  credits(s, 0.8, 4.3, "FYP-2 Final Evaluation  ·  S26-022-R (R&D)");
  s.addShape(pres.shapes.OVAL, { x: 8.55, y: 0.6, w: 6.6, h: 6.6, fill: { color: HEX.soft }, line: { color: HEX.soft }, objectName: "halo" });
  s.addImage({ path: IMG("phone_21_results_2.png"), x: 9.6, y: 1.0, w: 2.62, h: 5.6, objectName: "phone-heat" });
  notes(s, "Thank the panel; open questions.");

  const out = path.join(HERE, "NeuroLens_FYP2_Final.pptx");
  await pres.writeFile({ fileName: out });
  await applyTheme(out, THEME);
  console.log("wrote", out);
})();
