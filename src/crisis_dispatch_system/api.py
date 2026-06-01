from __future__ import annotations

from fastapi import FastAPI

from crisis_dispatch_system.models import DisasterScenario
from crisis_dispatch_system.service import run_dispatch_scenario
from crisis_dispatch_system.storage import initialize_storage, load_recent_dispatch_runs


class DispatchRequest(DisasterScenario):
    pass


app = FastAPI(title="Crisis Dispatch Orchestrator", version="0.1.0")


@app.on_event("startup")
def startup() -> None:
    initialize_storage()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/dispatch/run")
def run_dispatch(request: DispatchRequest) -> dict:
    return run_dispatch_scenario(request)


@app.get("/dispatch/history")
def dispatch_history(limit: int = 10) -> dict:
    return {"runs": load_recent_dispatch_runs(limit=limit)}


def run() -> None:
    import uvicorn

    uvicorn.run("crisis_dispatch_system.api:app", host="0.0.0.0", port=8000, reload=False)
