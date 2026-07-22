"""
TelemetryAgent: streams/simulates live sensor readings per zone.
"""
import asyncio, random, time, math
from dataclasses import dataclass, field, asdict
from typing import Dict, List

ZONES = ["ZONE_1","ZONE_2","ZONE_3","ZONE_4","ZONE_5","ZONE_6","ZONE_7","ZONE_8"]

@dataclass
class ZoneTelemetry:
    zone_id: str
    gas_ppm: float = 120.0
    gas_rate_of_change: float = 2.0
    timestamp: float = field(default_factory=time.time)
    # rolling window for LSTM
    ppm_history: List[float] = field(default_factory=list)

    def update(self, new_ppm: float):
        prev = self.gas_ppm
        self.gas_ppm = round(new_ppm, 1)
        self.gas_rate_of_change = round(new_ppm - prev, 2)
        self.timestamp = time.time()
        self.ppm_history.append(new_ppm)
        if len(self.ppm_history) > 60:
            self.ppm_history = self.ppm_history[-60:]

    def snapshot(self) -> dict:
        d = asdict(self)
        d.pop("ppm_history")   # don't serialise full history
        return d


class TelemetryAgent:
    """Maintains per-zone telemetry state and simulates SCADA packets."""

    def __init__(self):
        self._zones: Dict[str, ZoneTelemetry] = {
            z: ZoneTelemetry(zone_id=z, gas_ppm=random.uniform(80, 180))
            for z in ZONES
        }
        self._scenario_overrides: Dict[str, dict] = {}  # zone_id → ramp config
        self._tick = 0

    def all_zones(self) -> List[str]:
        return ZONES

    def get_telemetry(self, zone_id: str) -> ZoneTelemetry:
        return self._zones[zone_id]

    def get_all_snapshots(self) -> Dict[str, dict]:
        return {z: t.snapshot() for z, t in self._zones.items()}

    def run(self, zone_id: str) -> dict:
        """Fetch telemetry snapshot and log SCADA ingestion."""
        from agents.log_bus import log
        t_data = self.get_telemetry(zone_id).snapshot()
        log(f"Ingesting SCADA packet {zone_id} | gas={t_data['gas_ppm']:.0f}ppm")
        return t_data

    def inject_scenario(self, zone_id: str, target_ppm: float,
                        ramp_steps: int = 40, step_interval: float = 1.5):
        """Override a zone's gas readings to ramp toward target_ppm."""
        current = self._zones[zone_id].gas_ppm
        self._scenario_overrides[zone_id] = {
            "start_ppm": current,
            "target_ppm": target_ppm,
            "ramp_steps": ramp_steps,
            "step": 0,
            "step_interval": step_interval,
            "last_update": time.time(),
        }

    def clear_scenario(self, zone_id: str):
        self._scenario_overrides.pop(zone_id, None)

    def tick(self):
        """Advance all zones one time step (call every ~2s)."""
        self._tick += 1
        for zone_id, zone in self._zones.items():
            if zone_id in self._scenario_overrides:
                cfg = self._scenario_overrides[zone_id]
                if time.time() - cfg["last_update"] >= cfg["step_interval"]:
                    progress = min(cfg["step"] / cfg["ramp_steps"], 1.0)
                    # ease-in curve for dramatic ramp
                    eased = progress ** 1.5
                    new_ppm = cfg["start_ppm"] + (cfg["target_ppm"] - cfg["start_ppm"]) * eased
                    new_ppm += random.gauss(0, 8)
                    zone.update(max(0, new_ppm))
                    cfg["step"] += 1
                    cfg["last_update"] = time.time()
                    if cfg["step"] >= cfg["ramp_steps"]:
                        # Hold at target with noise
                        zone.update(cfg["target_ppm"] + random.gauss(0, 15))
            else:
                # Natural random walk
                delta = random.gauss(0, 6) + math.sin(self._tick * 0.1) * 2
                new_ppm = max(30, zone.gas_ppm + delta)
                zone.update(min(new_ppm, 300))  # background stays low
