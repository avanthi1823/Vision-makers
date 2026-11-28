# AI Disruption Recovery & Asset Response Orchestrator — Minimal Backend API

Minimal FastAPI backend for **Track 3: AI Disruption Recovery & Asset Response Orchestrator**, built to power the `avanthiga-disruption-orchestrator` React dashboard.

## Multi-Agent Pipeline (`app/agents.py`)

1. **DetectionAgent** (`detect`) — Classifies active disruptions (`Runway 27R Closure`, storm extensions, or new rail/airport fault events).
2. **ImpactSimulatorAgent** (`simulate`) — Computes downstream flights/services, affected travelers, crew timeout risk, financial impact, and recommends the optimal recovery plan (`Plan A` initially, switching to `Plan C` when the storm extends `+35m`).
3. **AssetTriageAgent** (`triage`) — Tracks the failed infrastructure asset (`ILS Sensor #3`), dispatches repair crews (`Tech Unit 4`), and updates ETA/safety holds (`Lightning Hold`).
4. **TravelerCommsAgent** (`comms`) — Generates plan-specific traveler SMS/app alerts and dispatches notifications.

## Quick Start

```powershell
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

Interactive API docs: `http://127.0.0.1:8000/docs`

## Endpoints

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/health` | Health check and active agent states |
| `GET` | `/api/incident` | Current orchestrated scenario state |
| `GET` | `/api/agents` | Current status of the 4 AI agents |
| `POST` | `/api/incident/escalate` | Escalate disruption (`+35m` default) and re-run agents |
| `POST` | `/api/incident/disruptions` | Ingest a custom disruption event through all 4 agents |
| `POST` | `/api/incident/select-plan` | Select a recovery plan (`plan-a`, `plan-b`, `plan-c`) |
| `POST` | `/api/incident/decision` | Approve AI pick or record an operator override |
| `POST` | `/api/incident/notify` | Dispatch traveler alert via `TravelerCommsAgent` |
| `POST` | `/api/incident/reset` | Reset to the initial Runway 27R Closure scenario |

## Run Tests

```powershell
.\.venv\Scripts\pytest.exe -v
```
