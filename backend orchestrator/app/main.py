"""Minimal FastAPI backend for the AI Disruption Recovery & Asset Response Orchestrator."""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.models import (
    AgentStatus,
    DecisionRequest,
    DisruptionEventRequest,
    EscalateRequest,
    NotifyRequest,
    ScenarioState,
    SelectPlanRequest,
)
from app.store import IncidentStore

app = FastAPI(
    title="AI Disruption Recovery & Asset Response Orchestrator API",
    version="0.1.0",
    description="Minimal multi-agent backend for disruption detection, simulation, asset triage, and traveler comms.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

store = IncidentStore()


@app.get("/health")
def health() -> dict[str, object]:
    state = store.get_state()
    return {
        "status": "ok",
        "incidentId": state.incidentId,
        "agents": [a.model_dump() for a in state.agents],
    }


@app.get("/api/incident", response_model=ScenarioState)
def get_incident() -> ScenarioState:
    return store.get_state()


@app.get("/api/agents", response_model=list[AgentStatus])
def get_agents() -> list[AgentStatus]:
    return store.get_state().agents


@app.post("/api/incident/escalate", response_model=ScenarioState)
def escalate_incident(payload: EscalateRequest | None = None) -> ScenarioState:
    req = payload or EscalateRequest()
    return store.escalate(extra_minutes=req.extraMinutes, reason=req.reason)


@app.post("/api/incident/reset", response_model=ScenarioState)
def reset_incident() -> ScenarioState:
    return store.reset()


@app.post("/api/incident/disruptions", response_model=ScenarioState)
def ingest_disruption(payload: DisruptionEventRequest) -> ScenarioState:
    return store.ingest_disruption(payload)


@app.post("/api/incident/select-plan", response_model=ScenarioState)
def select_plan(payload: SelectPlanRequest) -> ScenarioState:
    try:
        return store.select_plan(payload.planId)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/incident/decision", response_model=ScenarioState)
def decide_plan(payload: DecisionRequest) -> ScenarioState:
    try:
        return store.record_decision(payload.planId, payload.note)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/incident/notify", response_model=ScenarioState)
def notify_travelers(payload: NotifyRequest | None = None) -> ScenarioState:
    req = payload or NotifyRequest()
    try:
        return store.notify_travelers(req.planId)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
