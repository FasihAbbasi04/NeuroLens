import type { Task } from "./types";

// Offline copy of GET /v1/tasks (api/neurolens_api/tasks.py). The server's list wins when reachable.
export const FALLBACK_TASKS: Task[] = [
  {
    id: "spiral", order: 1, model: "PD", minutes: 2, title: "Spiral",
    instruction: "Trace the spiral from the centre outwards. Keep your finger on the screen until you reach the end.",
    template: { type: "archimedes_spiral", turns: 3, r_max_mm: 25 }, source: "ParkinsonHW spiral (phone)",
  },
  {
    id: "wave", order: 2, model: "PD", minutes: 1, title: "Wave",
    instruction: "Trace the wavy line from the top to the bottom without lifting your finger.",
    template: { type: "vertical_wave", height_mm: 114, width_mm: 54, periods: 2 }, source: "ParkinsonHW wave (phone)",
  },
  {
    id: "lines", order: 3, model: "PD", minutes: 1, title: "Three lines",
    instruction: "Draw a straight line between each pair of dots, from left to right. Lift your finger between lines.",
    template: { type: "three_lines", count: 3, length_mm: 48, gap_mm: 20 },
    source: "Proposal task 2 (PD line features; no public dataset, measured and shown)",
  },
  {
    id: "lines_repeat", order: 4, model: "AD", minutes: 1, title: "Back-and-forth line",
    instruction: "Join the two dots with a straight line, going back and forth four times without lifting your finger.",
    template: { type: "two_dots", distance_mm: 48 }, source: "DARWIN task 2",
  },
  {
    id: "clock", order: 5, model: "AD", minutes: 3, title: "Clock",
    instruction: "Draw a clock face with all the numbers, and set the hands to ten past eleven (11:10).",
    template: { type: "blank", canvas_mm: [60, 60] }, source: "DARWIN task 24 (timing) + clock features validated on CDT.v3",
  },
  {
    id: "memory", order: 6, model: "AD", minutes: 3, title: "Shape memory",
    instruction: "Look at the shapes for 60 seconds. When they disappear, draw them from memory.",
    template: { type: "shapes", count: 5, view_seconds: 60 }, source: "Memory score (no public dataset; design thresholds)",
  },
];
