"""QSX-AOS — RC 1.7 API de telemetria (read-only, PAPER_ONLY).

GET /strategy/health  — telemetria de estratégias do paper trading.
Nunca cria ordem e reporta explicitamente live_trading_enabled=false.

Para persistir telemetria entre reinícios: export QSX_EVENT_STORE_PATH=...
"""
import os

from fastapi import FastAPI

from core.event_store.event_store import EventStore
from observability.strategy_monitor import HealthMonitor

HEALTH_TYPE = "strategy.health"


def create_app(store_path=None):
    path = store_path or os.environ.get("QSX_EVENT_STORE_PATH")
    store = EventStore(path) if path else EventStore()
    monitor = HealthMonitor(store)

    app = FastAPI(
        title="QSX-AOS Core — Strategy Observability",
        version="0.1.0",
        description="PAPER_ONLY / RESEARCH_ONLY. Telemetria de governança, sem execução.",
    )

    @app.get("/strategy/health")
    def strategy_health():
        events = store.by_type(HEALTH_TYPE)
        counts = {"OK": 0, "DEGRADED": 0, "CRITICAL": 0, "INVALID": 0}
        for e in events:
            status = e["payload"].get("status")
            if status in counts:
                counts[status] += 1
        ok, broken = store.verify_chain()
        return {
            "mode": "PAPER",
            "live_trading_enabled": False,
            "counts": counts,
            "health_events": len(events),
            "total_events": len(store.events),
            "chain_integrity": "OK" if ok else f"BROKEN seq={broken}",
            "latest": [
                e["payload"] for e in events[-10:]
            ],
        }

    app.state.store = store
    app.state.monitor = monitor
    return app


app = create_app()
