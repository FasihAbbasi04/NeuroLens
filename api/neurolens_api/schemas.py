"""Request and response bodies (PRD section 8 data capture spec)."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator


class Device(BaseModel):
    model: str | None = None
    os: str | None = None
    screen_px: list[int] | None = None
    dpi: list[float] | None = None
    touch_rate_hz: float | None = None
    input: Literal["finger", "stylus"] = "finger"


class SessionCreate(BaseModel):
    consent: bool
    age_band: Literal["<40", "40-49", "50-59", "60-69", "70-79", "80+"] | None = None
    sex: Literal["F", "M", "other", "prefer_not"] | None = None
    dominant_hand: Literal["right", "left"] | None = None
    education_years: int | None = Field(None, ge=0, le=30)


class TaskUpload(BaseModel):
    device: Device = Device()
    hand: Literal["dominant", "non_dominant"] = "dominant"
    t_task_start_ms: float | None = None
    # Each point: [x_mm, y_mm, t_ms, pen_state(1 down, 0 up), optional touch_major_px]
    points: list[list[float]] = Field(..., min_length=1)
    events: list[dict] = []

    @field_validator("points")
    @classmethod
    def check_points(cls, pts):
        for p in pts[:5]:
            if len(p) < 4:
                raise ValueError("each point needs at least [x_mm, y_mm, t_ms, pen_state]")
        return pts


class QualityReport(BaseModel):
    task_id: str
    accepted: bool
    n_points: int
    duration_s: float
    sampling_hz: float | None
    issues: list[str]
