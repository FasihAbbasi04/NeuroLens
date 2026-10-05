import type { Template } from "./types";

// Standard ID-1 card (CNIC, bank cards): 85.60 x 53.98 mm. Calibration matches the SHORT edge, held upright:
// the long edge (85.6 mm) is wider than most phone screens in portrait (about 65-75 mm), so it cannot fit.
export const CARD_WIDTH_MM = 85.6;
export const CARD_SHORT_MM = 53.98;
// Android's nominal density: 1 dp = 1/160 inch. Replaced by the calibrated value when available.
export const DEFAULT_MM_PER_DP = 25.4 / 160;

export type XY = { x: number; y: number };

/** Template outline in millimetres, centred on (0, 0). Each inner array is one polyline. */
export function templatePaths(t: Template): XY[][] {
  switch (t.type) {
    case "archimedes_spiral": {
      const pts: XY[] = [];
      const maxTheta = 2 * Math.PI * t.turns;
      for (let th = 0; th <= maxTheta; th += 0.05) {
        const r = (t.r_max_mm * th) / maxTheta;
        pts.push({ x: r * Math.cos(th), y: r * Math.sin(th) });
      }
      return [pts];
    }
    case "vertical_wave": {
      // ParkinsonHW layout: starts at the top centre and swings left and right while going down.
      const pts: XY[] = [];
      for (let i = 0; i <= 300; i++) {
        const s = i / 300;
        pts.push({ x: (t.width_mm / 2) * Math.sin(2 * Math.PI * t.periods * s), y: s * t.height_mm - t.height_mm / 2 });
      }
      return [pts];
    }
    default:
      return [];
  }
}

/** Template bounding box in mm (0 when the task has no template to trace). */
export function templateExtentMm(t: Template): { w: number; h: number } {
  switch (t.type) {
    case "archimedes_spiral": return { w: 2 * t.r_max_mm, h: 2 * t.r_max_mm };
    case "vertical_wave": return { w: t.width_mm, h: t.height_mm };
    case "two_dots": return { w: t.distance_mm, h: 0 };
    case "three_lines": return { w: t.length_mm, h: (t.count - 1) * t.gap_mm };
    default: return { w: 0, h: 0 };
  }
}

/** Shrink factor (<= 1) so the template fits the canvas with a 4 mm margin. Sent with the upload. */
export function templateScale(t: Template, canvasWmm: number, canvasHmm: number): number {
  const e = templateExtentMm(t);
  const sx = e.w > 0 ? (canvasWmm - 8) / e.w : 1;
  const sy = e.h > 0 ? (canvasHmm - 8) / e.h : 1;
  return Math.min(1, sx, sy);
}

/** Dots to show (two_dots task), in mm centred on (0, 0). */
export function templateDots(t: Template): XY[] {
  if (t.type === "two_dots") return [{ x: -t.distance_mm / 2, y: 0 }, { x: t.distance_mm / 2, y: 0 }];
  if (t.type === "three_lines") {
    const dots: XY[] = [];
    for (let i = 0; i < t.count; i++) {
      const y = (i - (t.count - 1) / 2) * t.gap_mm;
      dots.push({ x: -t.length_mm / 2, y }, { x: t.length_mm / 2, y });
    }
    return dots;
  }
  return [];
}

/** Five simple shapes for the memory task, laid out in mm around (0, 0). */
export function memoryShapes(): { kind: "circle" | "square" | "triangle" | "cross" | "diamond"; x: number; y: number; size: number }[] {
  return [
    { kind: "circle", x: -18, y: -18, size: 12 },
    { kind: "square", x: 18, y: -18, size: 12 },
    { kind: "triangle", x: 0, y: 2, size: 13 },
    { kind: "cross", x: -18, y: 22, size: 12 },
    { kind: "diamond", x: 18, y: 22, size: 13 },
  ];
}
