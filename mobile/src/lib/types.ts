export type TaskId = "spiral" | "wave" | "lines" | "circle" | "clock" | "memory";

export type Template =
  | { type: "archimedes_spiral"; turns: number; r_max_mm: number }
  | { type: "sine_wave"; length_mm: number; amplitude_mm: number; periods: number }
  | { type: "two_dots"; distance_mm: number }
  | { type: "circle"; diameter_mm: number }
  | { type: "blank"; canvas_mm: [number, number] }
  | { type: "shapes"; count: number; view_seconds: number };

export interface Task {
  id: TaskId;
  order: number;
  model: "PD" | "AD" | "exploratory";
  minutes: number;
  title: string;
  instruction: string;
  template: Template;
  source: string;
}

// [x_mm, y_mm, t_ms, pen_state]; pen_state 1 = touching, 0 = lifted
export type Point = [number, number, number, number];

export interface QualityReport {
  task_id: string;
  accepted: boolean;
  n_points: number;
  duration_s: number;
  sampling_hz: number | null;
  issues: string[];
}

export interface Biomarker {
  feature: string;
  biomarker: string;
  measure: string;
  task: string;
  summary: string;
  band: "high" | "low" | "typical" | "unknown";
  effect: "raises risk" | "lowers risk";
  healthy_percentile: number | null;
}

export interface DiseaseResult {
  disease: "PD" | "AD";
  model: string;
  probability: number;
  threshold: number;
  level: "Low" | "Moderate" | "Elevated" | "Inconclusive";
  notes?: string[];
  by_task?: { task: string; share_pct: number; effect: "raises risk" | "lowers risk"; summary: string }[];
  top_biomarkers: Biomarker[];
  tasks_used: TaskId[];
  note?: string;
}

export interface ClockResult {
  available: boolean;
  score?: number;          // 0-5, NHATS-style
  label?: string;
  expected_score?: number;
  impaired_probability?: number;
  summary?: string;
  note?: string;
}

export interface Report {
  session_id: string;
  completed_tasks: TaskId[];
  parkinsons: DiseaseResult | null;
  alzheimers: DiseaseResult | null;
  clock_drawing?: ClockResult | null;
  disclaimer: string;
}

export interface Profile {
  age_band?: "<40" | "40-49" | "50-59" | "60-69" | "70-79" | "80+";
  sex?: "F" | "M" | "other" | "prefer_not";
  dominant_hand?: "right" | "left";
  input?: "finger" | "stylus";
}
