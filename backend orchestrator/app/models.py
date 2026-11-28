"""Pydantic schemas for the AI Disruption Recovery & Asset Response Orchestrator API."""

from typing import Literal
from pydantic import BaseModel, Field


class Metrics(BaseModel):
    flights: int
    travelers: int
    crewRisk: int
    cost: str


class AssetTriage(BaseModel):
    asset: str
    crew: str
    eta: str
    status: str


class AgentStatus(BaseModel):
    id: Literal["detect", "simulate", "triage", "comms"]
    name: str
    state: str


class RecoveryPlan(BaseModel):
    id: str
    code: str
    name: str
    recovery: str
    cost: str
    delay: str
    crewRisk: str
    pro: str
    con: str
    sms: str


class Decision(BaseModel):
    type: Literal["Approved", "Overridden"]
    code: str
    name: str
    note: str | None = None


class ScenarioState(BaseModel):
    incidentId: str
    title: str
    subLabel: str
    severity: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    stormExtended: bool
    metrics: Metrics
    assetTriage: AssetTriage
    agents: list[AgentStatus]
    recommendedPlanId: str
    selectedPlanId: str
    plans: list[RecoveryPlan]
    decision: Decision | None = None
    alertSent: bool
    log: list[str]


class EscalateRequest(BaseModel):
    extraMinutes: int = Field(default=35, ge=5, le=240)
    reason: str = Field(default="Storm Extended")


class SelectPlanRequest(BaseModel):
    planId: str


class DecisionRequest(BaseModel):
    planId: str
    note: str = ""


class NotifyRequest(BaseModel):
    planId: str | None = None


class DisruptionEventRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=120)
    hub: str = Field(default="HUB-A", min_length=2, max_length=32)
    cause: str = Field(..., min_length=3, max_length=120)
    asset: str = Field(default="Signal Relay #7", min_length=2, max_length=80)
    crew: str = Field(default="Rail Tech Unit 2", min_length=2, max_length=80)
    impactedServices: int = Field(default=12, ge=1, le=500)
    affectedTravelers: int = Field(default=1150, ge=1, le=100000)
    severity: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"] = "CRITICAL"
