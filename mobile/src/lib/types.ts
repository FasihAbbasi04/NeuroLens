export type TaskId = "spiral" | "wave" | "lines" | "lines_repeat" | "clock" | "memory";

export type Template =
  | { type: "archimedes_spiral"; turns: number; r_max_mm: number }
  | { type: "vertical_wave"; height_mm: number; width_mm: number; periods: number }
  | { type: "two_dots"; distance_mm: number }
  | { type: "three_lines"; count: number; length_mm: number; gap_mm: number }
  | { type: "blank"; canvas_mm: [number, number] }
  | { type: "shapes"; count: number; view_seconds: number };

export interface Task {
  id: TaskId;
  order: number;
  model: "PD" | "AD";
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
  additional?: boolean;   // an extra measure, not one of the proposal's 14 PD features
}

export interface HeatmapData {
  task: string;
  points: number[][];                            // x_mm, y_mm, intensity 0-1, stroke index[, deep model 0-1]
  pauses: [number, number, number][];            // x_mm, y_mm, seconds
  weights: Record<string, number>;
  hot_share: number;
  deep_share?: number;                           // share of the line the deep model reacted to (hybrid PD only)
}

export interface DiseaseResult {
  disease: "PD" | "AD";
  model: string;
  probability: number;
  threshold: number;
  level: "Low" | "Moderate" | "Elevated" | "Inconclusive";
  /** Alzheimer's only: the timing model's own level when clock or memory errors raised the combined level. */
  model_level?: "Low" | "Moderate" | "Elevated" | "Inconclusive";
  level_reasons?: string[];
  level_note?: string;
  /** Parkinson's hybrid only: the two halves of the score. */
  components?: { ensemble: number; deep: number; deep_by_task: Record<string, number>; w_deep: number };
  notes?: string[];
  by_task?: { task: string; share_pct: number; effect: "raises risk" | "lowers risk"; summary: string }[];
  top_biomarkers: Biomarker[];
  tasks_used: TaskId[];
  note?: string;
  heatmaps?: HeatmapData[];
  lines_measurements?: { features: Record<string, number | null>; note: string };
}

export interface ScoreFeature {
  feature: string;
  name: string;
  measure: string;
  value: number | null;
  healthy_range: [number, number];
  flag: boolean;
}

export interface ClockResult {
  available: boolean;
  score?: number;          // 0-5, NHATS scale
  label?: string;
  features?: ScoreFeature[];
  timing?: Record<string, number | null>;
  flags?: string[];
  summary?: string;
  note?: string;
}

export interface MemoryResult {
  score: number;           // 0-100
  flags: string[];
  features: Record<string, number>;
  thresholds: Record<string, number>;
  summary: string;
  note: string;
}

export interface Report {
  session_id: string;
  completed_tasks: TaskId[];
  parkinsons: DiseaseResult | null;
  alzheimers: DiseaseResult | null;
  clock_score?: ClockResult | null;
  memory_score?: MemoryResult | null;
  disclaimer: string;
}

export interface Profile {
  age_band?: "<40" | "40-49" | "50-59" | "60-69" | "70-79" | "80+";
  sex?: "F" | "M" | "other" | "prefer_not";
  dominant_hand?: "right" | "left";
  input?: "finger" | "stylus";
}
