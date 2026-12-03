
from pydantic import BaseModel, Field, ConfigDict


class AgentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(
        min_length=1,
        max_length=1000,
        description="Financial question asked by the user"
    )


class AgentResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str
    user_query: str
    selected_tool: str | None = None
    tool_result: dict | list | None = None
    response: str | None = None
    error: str | None = None
