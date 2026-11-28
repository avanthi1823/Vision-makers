"""Multi-agent orchestration pipeline for disruption detection, simulation, asset triage, and traveler comms."""

from dataclasses import dataclass
from app.models import (
    AgentStatus,
    AssetTriage,
    DisruptionEventRequest,
    Metrics,
    RecoveryPlan,
    ScenarioState,
)


@dataclass
class AgentResult:
    agent: AgentStatus
    log_entry: str | None = None


class DetectionAgent:
    """Detects and classifies operational disruptions and live condition changes."""

    def initial(self) -> AgentResult:
        return AgentResult(
            agent=AgentStatus(id="detect", name="Detection", state="Runway Closed"),
            log_entry="00:04 • Runway 27R closed & ILS Sensor #3 tripped",
        )

    def escalate(self, extra_minutes: int) -> AgentResult:
        return AgentResult(
            agent=AgentStatus(id="detect", name="Detection", state=f"Storm +{extra_minutes}m"),
        )

    def from_event(self, event: DisruptionEventRequest) -> AgentResult:
        return AgentResult(
            agent=AgentStatus(id="detect", name="Detection", state=event.title[:28]),
            log_entry=f"00:01 • {event.hub}: {event.title} ({event.cause})",
        )


class ImpactSimulatorAgent:
    """Simulates downstream flight/rail delays, crew duty risk, cost, and ranks recovery plans."""

    def initial(self) -> tuple[Metrics, list[RecoveryPlan], str, AgentResult]:
        metrics = Metrics(flights=14, travelers=1420, crewRisk=4, cost="$184k")
        plans = [
            RecoveryPlan(
                id="plan-a",
                code="Plan A",
                name="Divert to Hub-B + Rail Express",
                recovery="55m",
                cost="$118k",
                delay="38m",
                crewRisk="0 Crews",
                pro="Zero crew timeouts",
                con="Needs rail transfer",
                sms="Flight rerouted via Hub-B with free Express Rail pass in your app.",
            ),
            RecoveryPlan(
                id="plan-b",
                code="Plan B",
                name="Single Runway 27L Sequencing",
                recovery="95m",
                cost="$152k",
                delay="74m",
                crewRisk="4 Crews",
                pro="No hub transfer",
                con="High crew timeout risk",
                sms="Runway 27R closed. ~75m delay on 27L; meal voucher added to pass.",
            ),
            RecoveryPlan(
                id="plan-c",
                code="Plan C",
                name="Reschedule Regionals + Hotels",
                recovery="140m",
                cost="$210k",
                delay="Next AM",
                crewRisk="0 Crews",
                pro="Clean morning reset",
                con="Highest voucher cost",
                sms="Flight moved to 07:30 AM. Tap to claim instant hotel & cab voucher.",
            ),
        ]
        agent = AgentStatus(id="simulate", name="Simulator", state="14 Flights Impacted")
        return metrics, plans, "plan-a", AgentResult(agent=agent)

    def escalate(
        self, current_plans: list[RecoveryPlan], extra_minutes: int
    ) -> tuple[Metrics, list[RecoveryPlan], str, AgentResult]:
        scale = extra_minutes / 35.0
        flights = round(14 + 7 * scale)
        travelers = round(1420 + 770 * scale)
        crew_risk = round(4 + 3 * scale)
        cost_k = round(184 + 92 * scale)
        metrics = Metrics(
            flights=flights,
            travelers=travelers,
            crewRisk=crew_risk,
            cost=f"${cost_k}k",
        )

        updated_plans: list[RecoveryPlan] = []
        for plan in current_plans:
            if plan.id == "plan-a":
                updated_plans.append(
                    plan.model_copy(
                        update={
                            "delay": f"{round(38 + 27 * scale)}m",
                            "crewRisk": f"{max(1, round(2 * scale))} Crews",
                            "cost": f"${round(118 + 46 * scale)}k",
                        }
                    )
                )
            elif plan.id == "plan-b":
                updated_plans.append(
                    plan.model_copy(
                        update={
                            "delay": f"{round(74 + 51 * scale)}m",
                            "crewRisk": f"{crew_risk} Crews",
                            "cost": f"${round(152 + 96 * scale)}k",
                        }
                    )
                )
            else:
                updated_plans.append(plan)

        recommended = "plan-c"
        agent = AgentStatus(
            id="simulate", name="Simulator", state=f"{flights} Flights Impacted"
        )
        return (
            metrics,
            updated_plans,
            recommended,
            AgentResult(
                agent=agent,
                log_entry=f"00:12 • Storm +{extra_minutes}m → AI switched to Plan C",
            ),
        )

    def from_event(
        self, event: DisruptionEventRequest
    ) -> tuple[Metrics, list[RecoveryPlan], str, AgentResult]:
        crew_risk = max(1, event.impactedServices // 3)
        base_cost = max(45, event.impactedServices * 13)
        metrics = Metrics(
            flights=event.impactedServices,
            travelers=event.affectedTravelers,
            crewRisk=crew_risk,
            cost=f"${base_cost}k",
        )
        plans = [
            RecoveryPlan(
                id="plan-a",
                code="Plan A",
                name=f"Intermodal Reroute Bypass ({event.hub})",
                recovery="50m",
                cost=f"${round(base_cost * 0.65)}k",
                delay="35m",
                crewRisk="0 Crews",
                pro="Zero crew timeouts",
                con="Requires shuttle transfer",
                sms=f"{event.title}: rerouted via alternate corridor with free transfer pass in your app.",
            ),
            RecoveryPlan(
                id="plan-b",
                code="Plan B",
                name="Single-Corridor Slot Sequencing",
                recovery="90m",
                cost=f"${round(base_cost * 0.85)}k",
                delay="70m",
                crewRisk=f"{crew_risk} Crews",
                pro="No transfer needed",
                con="High crew timeout risk",
                sms=f"{event.title}: ~70m delay expected; meal voucher added to your pass.",
            ),
            RecoveryPlan(
                id="plan-c",
                code="Plan C",
                name="Hold & Morning Reset + Vouchers",
                recovery="135m",
                cost=f"${round(base_cost * 1.15)}k",
                delay="Next AM",
                crewRisk="0 Crews",
                pro="Clean schedule reset",
                con="Highest voucher cost",
                sms=f"{event.title}: service moved to 07:30 AM. Tap to claim hotel & cab voucher.",
            ),
        ]
        agent = AgentStatus(
            id="simulate",
            name="Simulator",
            state=f"{event.impactedServices} Services Impacted",
        )
        return metrics, plans, "plan-a", AgentResult(agent=agent)


class AssetTriageAgent:
    """Triages failed infrastructure assets and dispatches field repair crews."""

    def initial(self) -> tuple[AssetTriage, AgentResult]:
        triage = AssetTriage(
            asset="ILS Sensor #3",
            crew="Tech Unit 4",
            eta="22 min",
            status="En Route",
        )
        return (
            triage,
            AgentResult(
                agent=AgentStatus(id="triage", name="Asset Triage", state="Tech ETA 22m"),
                log_entry="00:05 • Tech Unit 4 dispatched (22m ETA)",
            ),
        )

    def escalate(self, current: AssetTriage, extra_minutes: int) -> tuple[AssetTriage, AgentResult]:
        eta_min = 22 + round(12 * (extra_minutes / 35.0))
        triage = current.model_copy(
            update={"eta": f"{eta_min} min", "status": "Lightning Hold"}
        )
        return (
            triage,
            AgentResult(
                agent=AgentStatus(
                    id="triage", name="Asset Triage", state=f"Hold ({eta_min}m ETA)"
                )
            ),
        )

    def from_event(self, event: DisruptionEventRequest) -> tuple[AssetTriage, AgentResult]:
        triage = AssetTriage(
            asset=event.asset,
            crew=event.crew,
            eta="18 min",
            status="Dispatched",
        )
        return (
            triage,
            AgentResult(
                agent=AgentStatus(id="triage", name="Asset Triage", state="Crew ETA 18m"),
                log_entry=f"00:02 • {event.crew} dispatched to {event.asset} (18m ETA)",
            ),
        )


class TravelerCommsAgent:
    """Drafts and dispatches consistent traveler notifications across channels."""

    def initial(self) -> AgentResult:
        return AgentResult(
            agent=AgentStatus(id="comms", name="Traveler Comms", state="Alert Ready")
        )

    def updated(self) -> AgentResult:
        return AgentResult(
            agent=AgentStatus(id="comms", name="Traveler Comms", state="Updated")
        )

    def dispatch(self, plan: RecoveryPlan, travelers: int) -> AgentResult:
        return AgentResult(
            agent=AgentStatus(
                id="comms",
                name="Traveler Comms",
                state=f"Sent ({travelers:,})",
            ),
            log_entry=f"Sent {plan.code} alert to {travelers:,} travelers",
        )


class DisruptionOrchestrator:
    """Coordinates the 4 specialized agents over a shared operational scenario state."""

    def __init__(self) -> None:
        self.detection = DetectionAgent()
        self.simulator = ImpactSimulatorAgent()
        self.triage = AssetTriageAgent()
        self.comms = TravelerCommsAgent()

    def build_initial_scenario(self) -> ScenarioState:
        det = self.detection.initial()
        metrics, plans, rec_id, sim = self.simulator.initial()
        asset_triage, tri = self.triage.initial()
        com = self.comms.initial()

        logs = [entry for entry in (det.log_entry, tri.log_entry) if entry]
        return ScenarioState(
            incidentId="INC-27R-001",
            title="Runway 27R Closure",
            subLabel="HUB-A • Severe Storm & ILS Fault",
            severity="CRITICAL",
            stormExtended=False,
            metrics=metrics,
            assetTriage=asset_triage,
            agents=[det.agent, sim.agent, tri.agent, com.agent],
            recommendedPlanId=rec_id,
            selectedPlanId=rec_id,
            plans=plans,
            decision=None,
            alertSent=False,
            log=logs,
        )

    def escalate_scenario(
        self, state: ScenarioState, extra_minutes: int, reason: str
    ) -> ScenarioState:
        det = self.detection.escalate(extra_minutes)
        metrics, plans, rec_id, sim = self.simulator.escalate(state.plans, extra_minutes)
        asset_triage, tri = self.triage.escalate(state.assetTriage, extra_minutes)
        com = self.comms.updated()

        logs = list(state.log)
        if sim.log_entry:
            logs.insert(0, sim.log_entry)

        return state.model_copy(
            update={
                "subLabel": f"HUB-A • {reason} +{extra_minutes} min",
                "stormExtended": True,
                "metrics": metrics,
                "assetTriage": asset_triage,
                "agents": [det.agent, sim.agent, tri.agent, com.agent],
                "recommendedPlanId": rec_id,
                "selectedPlanId": rec_id,
                "plans": plans,
                "decision": None,
                "alertSent": False,
                "log": logs,
            }
        )

    def ingest_event(self, event: DisruptionEventRequest) -> ScenarioState:
        det = self.detection.from_event(event)
        metrics, plans, rec_id, sim = self.simulator.from_event(event)
        asset_triage, tri = self.triage.from_event(event)
        com = self.comms.initial()

        logs = [entry for entry in (det.log_entry, tri.log_entry) if entry]
        return ScenarioState(
            incidentId=f"INC-{event.hub.upper()}-NEW",
            title=event.title,
            subLabel=f"{event.hub} • {event.cause}",
            severity=event.severity,
            stormExtended=False,
            metrics=metrics,
            assetTriage=asset_triage,
            agents=[det.agent, sim.agent, tri.agent, com.agent],
            recommendedPlanId=rec_id,
            selectedPlanId=rec_id,
            plans=plans,
            decision=None,
            alertSent=False,
            log=logs,
        )
