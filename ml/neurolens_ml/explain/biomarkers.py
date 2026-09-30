"""Plain-language names for every model feature (PRD section 12).

Each feature maps to (biomarker, what it measures, unit). The report shows these
labels, never raw column names.
"""
from __future__ import annotations

import re

PD_FEATURES = {
    "mean_speed": ("Slowness of movement", "average drawing speed", "mm/s"),
    "speed_cv": ("Movement consistency", "how much drawing speed varies", ""),
    "mean_acc": ("Movement smoothness", "average acceleration", "mm/s²"),
    "mean_jerk": ("Tremor / jerkiness", "average jerk (sudden changes in acceleration)", "mm/s³"),
    "norm_jerk": ("Tremor / jerkiness", "overall jerkiness, adjusted for size and time", ""),
    "velocity_peaks_per_s": ("Movement rhythm", "speed peaks per second (higher when drawing briskly)", "/s"),
    "total_time": ("Slowness of movement", "time to finish the drawing", "s"),
    "lift_time_share": ("Hesitation", "share of time with the finger lifted", ""),
    "n_strokes": ("Hesitation", "number of separate strokes", ""),
    "pause_rate": ("Freezing", "pauses per second of drawing", "/s"),
    "path_length_mm": ("Drawing size", "total length of the drawn line", "mm"),
    "width_mm": ("Drawing size", "width of the drawing", "mm"),
    "height_mm": ("Drawing size", "height of the drawing", "mm"),
    "spiral_rmse_rel": ("Spiral accuracy", "how far the line wanders from an even spiral", ""),
    "spiral_growth_mm_per_turn": ("Small handwriting (micrographia)", "spacing between spiral turns", "mm"),
    "spiral_turns": ("Spiral accuracy", "number of turns drawn", ""),
    "tremor_band_power": ("Tremor", "share of wobble in the 4–7 Hz tremor band", ""),
    "quadrant_asymmetry": ("One-sided impairment", "unevenness between parts of the spiral", ""),
    "growth_ratio_late_early": ("Small handwriting (micrographia)", "whether turns get tighter as drawing goes on", ""),
    "line_residual_rms_mm": ("Tremor", "small wobbles around the intended wave", "mm"),
    # Proposal V3 section 3.3.1: the 14 PD features (7 kinematic, 4 temporal, 3 task-specific geometric).
    "mean_velocity": ("Slowness of movement (bradykinesia)", "average drawing speed", "mm/s"),
    "velocity_variance": ("Movement consistency", "how much drawing speed varies", "mm²/s²"),
    "mean_acceleration": ("Movement smoothness", "average acceleration", "mm/s²"),
    "mean_jerk": ("Tremor / jerkiness", "average jerk (sudden changes in acceleration)", "mm/s³"),
    "jerk_variance": ("Tremor / jerkiness", "how irregular the jerk is", ""),
    "max_jerk": ("Tremor / jerkiness", "strongest jerks (99th percentile)", "mm/s³"),
    "integrated_squared_jerk": ("Movement smoothness", "overall jerkiness, adjusted for size and time", ""),
    "in_air_time_pct": ("Hesitation", "share of time with the finger lifted", "%"),
    "pause_count": ("Freezing", "number of pauses while drawing", ""),
    "mean_pause_duration": ("Freezing", "average pause length", "s"),
    "spiral_deviation": ("Spiral accuracy", "how far the line wanders from an even spiral", ""),
    "spiral_tightness": ("Small handwriting (micrographia)", "whether turns get tighter as drawing goes on", ""),
    "symmetry_score": ("One-sided impairment", "unevenness between halves of the spiral", ""),
    "straightness_deviation": ("Tremor", "how far each line wanders from straight", "mm"),
    "line_length_inconsistency": ("Movement scaling", "how much the line lengths differ", ""),
    "line_angle_deviation": ("Motor control", "how far the lines tilt from horizontal", "°"),
    "wave_shape_deviation": ("Tremor", "how far the line wanders from a smooth wave", ""),
    "wave_amplitude_inconsistency": ("Movement scaling", "how much the swing width changes", ""),
    "wave_period_inconsistency": ("Movement rhythm", "how uneven the wave's rhythm is", ""),
}

TASK_NAMES = {"sp": "spiral", "wv": "wave", "ln": "lines"}

DARWIN_TASKS = {2: "line drawing", 4: "circle tracing", 24: "clock drawing"}
DARWIN_FEATURES = {
    "air_time": ("Planning pauses", "time with the pen lifted", "ms"),
    "paper_time": ("Processing speed", "time with the pen on the surface", "ms"),
    "total_time": ("Processing speed", "time to finish", "ms"),
    "num_of_pendown": ("Fragmented drawing", "number of separate strokes", ""),
    "mean_speed_on_paper": ("Slowness of movement", "average drawing speed", ""),
    "mean_acc_on_paper": ("Movement control", "average acceleration", ""),
    "mean_jerk_on_paper": ("Movement smoothness", "average jerk", ""),
    "gmrt_on_paper": ("Movement regularity", "mean relative tremor while drawing", ""),
    "max_x_extension": ("Spatial planning", "horizontal size of the drawing", ""),
    "max_y_extension": ("Spatial planning", "vertical size of the drawing", ""),
    "disp_index": ("Spatial planning", "how spread out the drawing is on the page", ""),
    "pressure_mean": ("Pen pressure", "average pressure (tablet only)", ""),
    "pressure_var": ("Pen pressure", "pressure variability (tablet only)", ""),
    "gmrt_in_air": ("In-air movement", "tremor while pen is lifted (tablet only)", ""),
    "mean_acc_in_air": ("In-air movement", "acceleration while lifted (tablet only)", ""),
    "mean_jerk_in_air": ("In-air movement", "jerk while lifted (tablet only)", ""),
    "mean_speed_in_air": ("In-air movement", "speed while lifted (tablet only)", ""),
    "mean_gmrt": ("Movement regularity", "mean relative tremor overall", ""),
}


def describe(feature: str) -> dict:
    """Return {'biomarker', 'measure', 'task', 'unit'} for a model feature name."""
    m = re.match(r"^(sp|wv|ln)_(.+)$", feature)
    if m:
        b, meas, unit = PD_FEATURES.get(m.group(2), (m.group(2), m.group(2), ""))
        return {"biomarker": b, "measure": meas, "task": TASK_NAMES[m.group(1)], "unit": unit}
    if feature in PD_FEATURES:
        b, meas, unit = PD_FEATURES[feature]
        return {"biomarker": b, "measure": meas, "task": "spiral", "unit": unit}
    m = re.match(r"^([a-z_]+?)(\d+)$", feature)
    if m and m.group(1) in DARWIN_FEATURES:
        b, meas, unit = DARWIN_FEATURES[m.group(1)]
        task = DARWIN_TASKS.get(int(m.group(2)), f"task {m.group(2)}")
        return {"biomarker": b, "measure": meas, "task": task, "unit": unit}
    return {"biomarker": feature, "measure": feature, "task": "", "unit": ""}
