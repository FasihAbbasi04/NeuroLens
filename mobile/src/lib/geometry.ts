import type { Template } from "./types";

// Standard ID-1 card (CNIC, bank cards): 85.60 mm wide. Used for screen calibration.
export const CARD_WIDTH_MM = 85.6;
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
    case "sine_wave": {
      const pts: XY[] = [];
      for (let i = 0; i <= 200; i++) {
        const x = (i / 200) * t.length_mm;
        pts.push({ x: x - t.length_mm / 2, y: -t.amplitude_mm * Math.sin((2 * Math.PI * t.periods * x) / t.length_mm) });
      }
      return [pts];
    }
    case "circle": {
      const r = t.diameter_mm / 2;
      const pts: XY[] = [];
      for (let a = 0; a <= 2 * Math.PI + 0.01; a += 0.05) pts.push({ x: r * Math.cos(a), y: r * Math.sin(a) });
      return [pts];
    }
    default:
      return [];
  }
}

/** Dots to show (two_dots task), in mm centred on (0, 0). */
export function templateDots(t: Template): XY[] {
  return t.type === "two_dots" ? [{ x: -t.distance_mm / 2, y: 0 }, { x: t.distance_mm / 2, y: 0 }] : [];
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
