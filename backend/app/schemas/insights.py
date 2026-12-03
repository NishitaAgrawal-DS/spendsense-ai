
from pydantic import (
    BaseModel,
    Field,
    field_validator,
    AliasChoices,
    ConfigDict,
)


class InsightObservation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    observation: str = Field(
        validation_alias=AliasChoices(
            "observation",
            "description",
        )
    )

    @classmethod
    def from_string(cls, value):
        if isinstance(value, str):
            return cls(observation=value)
        return value


class FinancialInsightCommentary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: str

    spending_patterns: list[InsightObservation] = Field(
        default_factory=list
    )
    budget_observations: list[InsightObservation] = Field(
        default_factory=list
    )
    savings_explanations: list[InsightObservation] = Field(
        default_factory=list
    )
    anomaly_explanations: list[InsightObservation] = Field(
        default_factory=list
    )
    forecast_explanations: list[InsightObservation] = Field(
        default_factory=list
    )
    data_limitations: list[InsightObservation] = Field(
        default_factory=list
    )

    @field_validator(
        "spending_patterns",
        "budget_observations",
        "savings_explanations",
        "anomaly_explanations",
        "forecast_explanations",
        "data_limitations",
        mode="before",
    )
    @classmethod
    def normalize_observations(cls, values):
        if not isinstance(values, list):
            return values

        return [
            InsightObservation.from_string(value)
            for value in values
        ]
