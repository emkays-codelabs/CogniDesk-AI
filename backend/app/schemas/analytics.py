"""Analytics summary (docs/design/06_API_CONTRACT.md, Analytics)."""

from pydantic import BaseModel


class TicketAnalytics(BaseModel):
    total: int
    by_status: dict[str, int]
    by_channel: dict[str, int]


class CostAnalytics(BaseModel):
    total_tokens: int
    usd: float
    # A run whose model has no verified price is counted here and left out of `usd`.
    runs_with_verified_price: int
    runs_without_verified_price: int


class WorkflowAnalytics(BaseModel):
    runs: int
    by_status: dict[str, int]
    avg_duration_seconds: float
    cost: CostAnalytics


class ApprovalAnalytics(BaseModel):
    by_status: dict[str, int]
    refund_requests: int


class EscalationAnalytics(BaseModel):
    by_team: dict[str, int]


class AnalyticsSummary(BaseModel):
    tickets: TicketAnalytics
    workflow: WorkflowAnalytics
    approvals: ApprovalAnalytics
    escalations: EscalationAnalytics
