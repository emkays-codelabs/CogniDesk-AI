"""Tools-and-policies view (docs/design/06_API_CONTRACT.md, Policies)."""

from pydantic import BaseModel


class PolicyRow(BaseModel):
    name: str
    description: str
    risk: str
    requires_approval: bool
    prohibited: bool
    registered: bool


class PolicyLimits(BaseModel):
    refunds_require_approval: bool
    max_refund_without_approval: float
    approval_timeout_minutes: int
    tool_timeout_seconds: float


class PolicyView(BaseModel):
    tools: list[PolicyRow]
    limits: PolicyLimits
