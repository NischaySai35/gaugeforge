from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

TaskType = Literal["exact_read", "red_zone", "compare_panel", "setpoint_delta",
                   "unit_convert", "display_mismatch"]
TASK_TYPES = tuple(TaskType.__args__)
Unit = Literal["bar", "psi", "kPa", "MPa", "°C"]
Answer = bool | float | str


class GaugeSpec(BaseModel):
    seed: int
    vmin: float
    vmax: float
    major_step: float = Field(gt=0)
    minor_divisions: int = Field(ge=2, le=10)
    unit: Unit
    label: str
    sweep_deg: Literal[180, 240, 270]
    clockwise: bool
    red_zone_from: float | None = None
    setpoint: float | None = None
    maxhold_pointer: float | None = None
    needle_value: float
    face_style: Literal["ivory", "white", "silver"]
    has_digital_display: bool = False
    digital_value: float | None = None

    @property
    def span(self) -> float:
        return self.vmax - self.vmin

    @property
    def minor(self) -> float:
        return self.major_step / self.minor_divisions

    @model_validator(mode="after")
    def check_scale(self):
        ticks = self.span / self.major_step
        if self.span <= 0 or not 2 <= ticks <= 12 or abs(ticks - round(ticks)) > 1e-7:
            raise ValueError("Scale must contain 2–12 evenly spaced major intervals")
        for value in (self.needle_value, self.red_zone_from, self.setpoint, self.maxhold_pointer):
            if value is not None and not self.vmin <= value <= self.vmax:
                raise ValueError("Pointer or marker lies outside the scale")
        if self.has_digital_display != (self.digital_value is not None):
            raise ValueError("Display presence and display value must agree")
        return self


class PanelSpec(BaseModel):
    gauges: list[GaugeSpec] = Field(min_length=1, max_length=6)
    columns: int = Field(ge=1, le=3)

    @property
    def gauge_ids(self) -> list[str]:
        return [f"G{i + 1}" for i in range(len(self.gauges))]


class TaskPackage(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    task_id: str
    seed: int
    task_type: TaskType
    difficulty: int = Field(ge=1, le=5)
    knobs: dict[str, float]
    image_path: str
    image_sha256: str
    question: str
    answer: Answer
    tolerance: float = Field(ge=0)
    unit: str | None
    full_scale: float | None
    answer_explanation: str
    validation: dict
    generator_version: str
    panel: PanelSpec
