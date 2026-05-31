from pydantic import BaseModel, ConfigDict


class ScheduleActivityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sequence: int
    key: str
    name: str
    phase: str
    duration_days: int
    start_day: int
    end_day: int
    predecessors: str
    parallel_hint: str | None = None


class ScheduleOut(BaseModel):
    project_id: int
    total_days: int
    total_months: float
    activity_count: int
    phases: list[str]
    activities: list[ScheduleActivityOut]


class ComplianceItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sequence: int
    code: str
    title: str
    description: str
    phase: str
    authority: str
    priority: str
    checked: bool


class ComplianceOut(BaseModel):
    project_id: int
    total_items: int
    checked_items: int
    items: list[ComplianceItemOut]


class ToggleChecked(BaseModel):
    checked: bool
