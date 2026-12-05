"""The shapes the backend's API takes and returns."""

from typing import Literal, Self

from pydantic import BaseModel, Field, model_validator

Status = Literal["waiting", "in_progress", "awaiting_signoff", "decided"]
Decision = Literal["approve", "decline", "refer"]
StepKind = Literal["started", "thinking", "tool_call", "tool_result", "reply"]


class Item(BaseModel):
    description: str
    category: str
    amount: float


class Document(BaseModel):
    name: str
    type: str
    content: str


class ClaimSummary(BaseModel):
    claim_id: str
    customer_name: str
    claim_type: str
    submitted_on: str
    incident_date: str
    amount_claimed: float
    status: Status
    decision: Decision | None
    payout: float | None


class Claim(ClaimSummary):
    policy_id: str
    customer_id: str
    incident_location: str
    summary: str
    story: str
    items: list[Item]
    documents: list[Document]
    reasons: str | None
    policy_section: str | None
    decided_at: str | None
    paid_amount: float | None
    paid_at: str | None


class PlanLimits(BaseModel):
    name: str
    trip_cancellation_max: float
    trip_delay_waiting_hours: int
    trip_delay_max: float
    baggage_delay_waiting_hours: int
    baggage_delay_max: float
    baggage_max: float
    per_item_limit: float
    passport_max: float
    emergency_medical_max: float
    deductible: float


class Trip(BaseModel):
    destination: str
    departs_on: str
    returns_on: str
    trip_cost: float


class Policy(BaseModel):
    policy_id: str
    customer_id: str
    plan: str
    plan_limits: PlanLimits
    add_ons: list[str]
    purchased_on: str
    sold_through: str
    trip: Trip
    travelers: list[str]
    status: str


class PreviousClaim(BaseModel):
    claim_id: str
    filed_on: str
    incident_date: str
    claim_type: str
    summary: str
    outcome: str
    amount_paid: float


class Customer(BaseModel):
    customer_id: str
    name: str
    customer_since: str
    previous_claims: list[PreviousClaim]


class Instructions(BaseModel):
    text: str


class Step(BaseModel):
    step_id: int
    thread_id: str
    kind: StepKind
    content: str
    created_at: str


class StartRequest(BaseModel):
    thread_id: str


class StepRequest(BaseModel):
    thread_id: str
    kind: StepKind
    content: str


class DecisionRequest(BaseModel):
    decision: Decision
    payout: float = Field(ge=0)
    reasons: str
    policy_section: str

    @model_validator(mode="after")
    def only_an_approval_pays(self) -> Self:
        """Refuse a payout on a decline or a referral."""
        if self.decision != "approve" and self.payout:
            raise ValueError("Only an approval has a payout")
        return self


class PaymentRequest(BaseModel):
    amount: float = Field(gt=0)
