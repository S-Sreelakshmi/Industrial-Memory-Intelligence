"""
Industrial Memory Intelligence — FastAPI backend.
Run: uvicorn main:app --reload --port 8000
"""
import asyncio, time, pathlib, sys, json
from typing import AsyncGenerator
import numpy as np

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

# ── Ensure backend root is on path ────────────────────────────────────────────
ROOT = pathlib.Path(__file__).parent
sys.path.insert(0, str(ROOT))

from agents.telemetry_agent   import TelemetryAgent
from agents.registry_agent    import RegistryAgent
from agents.correlation_agent import CorrelationAgent
from agents.precedent_agent   import PrecedentAgent
from agents.compliance_agent  import ComplianceAgent
from agents.response_agent    import ResponseAgent
from agents.orchestrator      import Orchestrator
from agents.log_bus           import log, trace_log

app = FastAPI(title="Industrial Memory Intelligence", version="1.0.0")

# CORS middleware configured for frontend's localhost origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Global agent instances ────────────────────────────────────────────────────
telemetry   = TelemetryAgent()
registry    = RegistryAgent()
correlation = CorrelationAgent()
precedent   = PrecedentAgent()
compliance  = ComplianceAgent()
response    = ResponseAgent()

orchestrator = Orchestrator(
    telemetry=telemetry,
    registry=registry,
    correlation=correlation,
    precedent=precedent,
    compliance=compliance,
    response=response,
)

# ── Scenario Playback State ───────────────────────────────────────────────────
active_scenario_data: dict | None = None
active_scenario_start_time: float = 0.0

def clean_numpy(obj):
    """Recursively convert numpy types into standard Python types for JSON serialisation."""
    if isinstance(obj, dict):
        return {k: clean_numpy(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [clean_numpy(x) for x in obj]
    elif isinstance(obj, (np.integer, np.int64, np.int32, np.int16, np.int8)):
        return int(obj)
    elif isinstance(obj, (np.floating, np.float64, np.float32, np.float16)):
        return float(obj)
    elif isinstance(obj, np.ndarray):
        return clean_numpy(obj.tolist())
    else:
        return obj

def get_scenario_state(scenario_data: dict, start_time: float) -> dict:
    """Interpolate the active scenario variables based on elapsed time."""
    elapsed = time.time() - start_time
    steps = sorted(scenario_data["steps"], key=lambda s: s["time_seconds"])
    total_duration = scenario_data.get("duration_seconds", steps[-1]["time_seconds"])
    
    # Pin to the final step if scenario is complete
    if elapsed >= total_duration:
        return steps[-1]
        
    # Locate surrounding keyframe steps
    step_a = steps[0]
    step_b = steps[-1]
    for i in range(len(steps) - 1):
        if steps[i]["time_seconds"] <= elapsed <= steps[i+1]["time_seconds"]:
            step_a = steps[i]
            step_b = steps[i+1]
            break
            
    t_a = step_a["time_seconds"]
    t_b = step_b["time_seconds"]
    
    ratio = 0.0 if t_b == t_a else (elapsed - t_a) / (t_b - t_a)
        
    state = {}
    all_keys = set(step_a.keys()) | set(step_b.keys())
    for k in all_keys:
        if k == "time_seconds":
            continue
        val_a = step_a.get(k)
        val_b = step_b.get(k)
        
        # Check bool first since in Python bool is a subclass of int
        if isinstance(val_a, bool) or isinstance(val_b, bool):
            state[k] = val_a if val_a is not None else val_b
        elif isinstance(val_a, (int, float)) and isinstance(val_b, (int, float)):
            state[k] = val_a + (val_b - val_a) * ratio
        else:
            state[k] = val_a if val_a is not None else val_b
            
    return state

# ── Background tick loop ──────────────────────────────────────────────────────
async def background_loop():
    while True:
        await asyncio.sleep(2)
        
        # Process natural drift and updates for baseline telemetry/registry
        telemetry.tick()
        registry.tick(dt_seconds=2)

        # Apply scenario overrides if one is currently active
        global active_scenario_data, active_scenario_start_time
        target_zone_id = None
        if active_scenario_data:
            target_zone_id = active_scenario_data.get("zone_id", "ZONE_4")
            state = get_scenario_state(active_scenario_data, active_scenario_start_time)
            
            # Update telemetry gas_ppm
            tel = telemetry.get_telemetry(target_zone_id)
            if tel and "gas_ppm" in state:
                tel.update(state["gas_ppm"])
                
            # Update registry factors
            reg = registry.get_registry(target_zone_id)
            if reg:
                for k in ["permit_active", "permit_type", "permit_distance_m", "maintenance_active", "shift_change_proximity_minutes"]:
                    if k in state:
                        setattr(reg, k, state[k])

        # Run orchestrator pipeline for all zones to refresh current risk scores
        for zone_id in telemetry.all_zones():
            orchestrator.run_pipeline_for_zone(zone_id)


@app.on_event("startup")
async def startup():
    log("Industrial Memory Intelligence starting up…")
    log("Loading ML models…")
    try:
        correlation._ensure_loaded()
        log("XGBoost + LSTM models loaded.")
    except RuntimeError as e:
        log(f"Model load warning: {e} — run setup.py first")

    from models.vector_store import get_collection
    try:
        embs, meta = get_collection()
        log(f"Vector store ready — {len(meta)} incidents indexed.")
    except Exception as e:
        log(f"Vector store init warning: {e}")

    asyncio.create_task(background_loop())
    log("Background sensor loop started. System ONLINE.")


# ── API Endpoints ─────────────────────────────────────────────────────────────

@app.get("/zones")
def get_zones():
    """Current state of all zones."""
    out = []
    for zone_id in telemetry.all_zones():
        cached = orchestrator.zone_risk_cache.get(zone_id)
        if cached:
            out.append({
                "zone_id":              cached["zone_id"],
                "risk_score":           cached["risk_score"],
                "status":               cached["status"],
                "gas_ppm":              cached["telemetry"]["gas_ppm"],
                "gas_rate_of_change":   cached["telemetry"]["gas_rate_of_change"],
                "permit_type":          cached["registry"]["permit_type"],
                "permit_active":        cached["registry"]["permit_active"],
                "permit_distance_m":    cached["registry"]["permit_distance_m"],
                "contributing_factors": cached["contributing_factors"],
                "lead_time_minutes":    round((time.time() - orchestrator.pattern_onset[zone_id]) / 60, 1) if zone_id in orchestrator.pattern_onset else 0,
                "last_updated":         cached["telemetry"].get("timestamp", time.time()),
            })
        else:
            out.append({
                "zone_id": zone_id, 
                "risk_score": 0.0,
                "status": "safe", 
                "gas_ppm": 120.0, 
                "gas_rate_of_change": 0.0,
                "permit_type": "none", 
                "permit_active": False,
                "permit_distance_m": 200.0,
                "contributing_factors": [], 
                "lead_time_minutes": 0.0,
                "last_updated": time.time(),
            })
    return clean_numpy(out)


@app.get("/zones/{zone_id}/alert")
def get_zone_alert(zone_id: str):
    """Runs the full agent pipeline for that zone and returns the ResponseAgent's alert object."""
    if zone_id not in telemetry.all_zones():
        raise HTTPException(status_code=404, detail="Zone not found")
        
    # Synchronously run the full pipeline to get the alert object
    result, alert_obj = orchestrator.run_pipeline_for_zone(zone_id)
    
    if result["status"] != "critical" or alert_obj is None:
        raise HTTPException(status_code=404, detail="Zone is not in critical state")
        
    return clean_numpy(alert_obj)


class ScenarioRequest(BaseModel):
    scenario_name: str | None = None
    scenario: str | None = None  # fallback compatibility with frontend
    zone_id: str | None = None
    target_ppm: float | None = None
    ramp_steps: int | None = None


@app.post("/simulate/scenario")
def run_scenario(req: ScenarioRequest):
    """Trigger a scripted demo scenario playback from backend/data/scenarios/."""
    name = req.scenario_name or req.scenario
    if not name:
        raise HTTPException(status_code=422, detail="Missing scenario_name or scenario")

    scenario_path = ROOT / "data" / "scenarios" / f"{name}.json"
    if not scenario_path.exists():
        raise HTTPException(status_code=404, detail=f"Scenario file '{name}.json' not found.")

    global active_scenario_data, active_scenario_start_time
    try:
        with open(scenario_path, "r") as f:
            active_scenario_data = json.load(f)
        active_scenario_start_time = time.time()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load scenario: {e}")

    log(f"=== DEMO SCENARIO TRIGGERED: {name} ===")
    log(f"Loaded scenario from {scenario_path.name}. Playback started.")

    return clean_numpy({
        "status": "ok",
        "scenario_name": name,
        "message": f"Scenario '{name}' active — risk escalation playback started.",
    })


@app.post("/simulate/reset")
def reset_scenario():
    """Reset all zones to baseline."""
    global active_scenario_data
    active_scenario_data = None

    for zone_id in telemetry.all_zones():
        telemetry.clear_scenario(zone_id)
    registry._reset_to_baseline()
    orchestrator.reset()
    log("=== SCENARIO RESET — all zones returned to baseline ===")
    return clean_numpy({"status": "ok", "message": "All zones reset to baseline state."})


async def _trace_generator() -> AsyncGenerator[str, None]:
    """SSE generator that streams trace log lines."""
    sent = 0
    while True:
        new_lines = trace_log[sent:]
        for line in new_lines:
            yield f"data: {json.dumps({'line': line})}\n\n"
        sent = len(trace_log)
        await asyncio.sleep(0.5)


@app.get("/trace")
async def trace_stream():
    """SSE stream of backend processing log."""
    return StreamingResponse(
        _trace_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )


@app.get("/health")
def health():
    return clean_numpy({"status": "ok", "uptime": time.time()})


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
