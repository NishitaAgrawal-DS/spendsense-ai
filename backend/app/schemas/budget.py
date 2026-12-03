from pydantic import BaseModel, Field


class BudgetCreate(BaseModel):
    category: str = Field(min_length=1, max_length=100)
    monthly_limit: float = Field(gt=0, allow_inf_nan=False)
    year: int = Field(ge=2000, le=2100)
    month: int = Field(ge=1, le=12)