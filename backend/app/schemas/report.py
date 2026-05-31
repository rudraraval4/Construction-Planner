from datetime import datetime

from pydantic import BaseModel, ConfigDict


class BOQItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int | None = None
    sequence: int
    category: str
    code: str | None = None
    description: str
    unit: str
    quantity: float
    rate: float
    amount: float
    notes: str | None = None
    is_custom: bool = False


class MaterialOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    material: str
    unit: str
    quantity: float
    rate: float
    amount: float


class CostSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    material_cost: float
    labor_cost: float
    equipment_cost: float
    subtotal: float
    overhead_percent: float
    overhead_amount: float
    contingency_percent: float
    contingency_amount: float
    gst_percent: float
    gst_amount: float
    total_cost: float
    cost_per_sqft: float
    rate_source: str
    generated_at: datetime
    notes: str | None = None


class ReportOut(BaseModel):
    project_id: int
    cost_summary: CostSummaryOut
    boq: list[BOQItemOut]
    materials: list[MaterialOut]
    defaults_applied: list[str] = []
