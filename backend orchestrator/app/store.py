"""Thread-safe in-memory state store for the active disruption incident."""

from threading import Lock
from app.agents import DisruptionOrchestrator
from app.models import Decision, DisruptionEventRequest, ScenarioState


class IncidentStore:
    """Manages active scenario state and operator actions."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._orchestrator = DisruptionOrchestrator()
        self._state: ScenarioState = self._orchestrator.build_initial_scenario()

    def get_state(self) -> ScenarioState:
        with self._lock:
            return self._state

    def reset(self) -> ScenarioState:
        with self._lock:
            self._state = self._orchestrator.build_initial_scenario()
            return self._state

    def escalate(self, extra_minutes: int, reason: str) -> ScenarioState:
        with self._lock:
            if not self._state.stormExtended:
                self._state = self._orchestrator.escalate_scenario(
                    self._state, extra_minutes, reason
                )
            return self._state

    def ingest_disruption(self, event: DisruptionEventRequest) -> ScenarioState:
        with self._lock:
            self._state = self._orchestrator.ingest_event(event)
            return self._state

    def select_plan(self, plan_id: str) -> ScenarioState:
        with self._lock:
            plan = next((p for p in self._state.plans if p.id == plan_id), None)
            if plan is None:
                raise ValueError(f"Unknown planId: {plan_id}")
            self._state = self._state.model_copy(
                update={"selectedPlanId": plan.id, "alertSent": False}
            )
            return self._state

    def record_decision(self, plan_id: str, note: str = "") -> ScenarioState:
        with self._lock:
            plan = next((p for p in self._state.plans if p.id == plan_id), None)
            if plan is None:
                raise ValueError(f"Unknown planId: {plan_id}")
            is_override = plan.id != self._state.recommendedPlanId
            decision_type = "Overridden" if is_override else "Approved"
            clean_note = note.strip()
            suffix = f" ({clean_note})" if clean_note else ""
            log_entry = f"{decision_type}: {plan.code}{suffix}"
            self._state = self._state.model_copy(
                update={
                    "selectedPlanId": plan.id,
                    "decision": Decision(
                        type=decision_type,
                        code=plan.code,
                        name=plan.name,
                        note=clean_note or None,
                    ),
                    "log": [log_entry, *self._state.log],
                }
            )
            return self._state

    def notify_travelers(self, plan_id: str | None = None) -> ScenarioState:
        with self._lock:
            target_id = plan_id or self._state.selectedPlanId
            plan = next((p for p in self._state.plans if p.id == target_id), None)
            if plan is None:
                raise ValueError(f"Unknown planId: {target_id}")
            comms_result = self._orchestrator.comms.dispatch(
                plan, self._state.metrics.travelers
            )
            updated_agents = [
                comms_result.agent if a.id == "comms" else a
                for a in self._state.agents
            ]
            logs = list(self._state.log)
            if comms_result.log_entry:
                logs.insert(0, comms_result.log_entry)
            self._state = self._state.model_copy(
                update={
                    "selectedPlanId": plan.id,
                    "agents": updated_agents,
                    "alertSent": True,
                    "log": logs,
                }
            )
            return self._state
