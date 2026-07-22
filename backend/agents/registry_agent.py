"""
RegistryAgent: tracks active permits, maintenance windows, shift changes per zone.
State is loaded from scenarios config and mutated by demo scenario triggers.
"""
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional

PERMIT_TYPES = ["none", "hot_work", "confined_space", "electrical"]

@dataclass
class ZoneRegistry:
    zone_id: str
    permit_active: bool = False
    permit_type: str = "none"
    permit_distance_m: float = 200.0
    maintenance_active: bool = False
    shift_change_proximity_minutes: float = 90.0
    last_shift_change: float = field(default_factory=time.time)

    def snapshot(self) -> dict:
        return {
            "zone_id": self.zone_id,
            "permit_active": self.permit_active,
            "permit_type": self.permit_type,
            "permit_distance_m": self.permit_distance_m,
            "maintenance_active": self.maintenance_active,
            "shift_change_proximity_minutes": round(self.shift_change_proximity_minutes, 1),
        }


# Default baseline state — safe background
BASELINE: Dict[str, dict] = {
    "ZONE_1": {"permit_active": False, "permit_type": "none",  "permit_distance_m": 200, "maintenance_active": False, "shift_change_proximity_minutes": 85},
    "ZONE_2": {"permit_active": True,  "permit_type": "electrical", "permit_distance_m": 60, "maintenance_active": False, "shift_change_proximity_minutes": 55},
    "ZONE_3": {"permit_active": False, "permit_type": "none",  "permit_distance_m": 200, "maintenance_active": True,  "shift_change_proximity_minutes": 70},
    "ZONE_4": {"permit_active": True,  "permit_type": "confined_space", "permit_distance_m": 45, "maintenance_active": False, "shift_change_proximity_minutes": 40},
    "ZONE_5": {"permit_active": False, "permit_type": "none",  "permit_distance_m": 200, "maintenance_active": False, "shift_change_proximity_minutes": 95},
    "ZONE_6": {"permit_active": True,  "permit_type": "hot_work", "permit_distance_m": 35, "maintenance_active": True,  "shift_change_proximity_minutes": 30},
    "ZONE_7": {"permit_active": False, "permit_type": "none",  "permit_distance_m": 200, "maintenance_active": False, "shift_change_proximity_minutes": 110},
    "ZONE_8": {"permit_active": True,  "permit_type": "hot_work", "permit_distance_m": 80, "maintenance_active": False, "shift_change_proximity_minutes": 60},
}

# Vizag demo scenario: inject into ZONE_4 (coke oven battery pattern)
VIZAG_SCENARIO: Dict[str, dict] = {
    "ZONE_4": {
        "permit_active": True,
        "permit_type": "confined_space",
        "permit_distance_m": 12,
        "maintenance_active": True,
        "shift_change_proximity_minutes": 8,
    }
}


class RegistryAgent:
    def __init__(self):
        self._zones: Dict[str, ZoneRegistry] = {}
        self._reset_to_baseline()

    def _reset_to_baseline(self):
        for zone_id, cfg in BASELINE.items():
            self._zones[zone_id] = ZoneRegistry(zone_id=zone_id, **cfg)

    def get_registry(self, zone_id: str) -> Optional[ZoneRegistry]:
        return self._zones.get(zone_id)

    def get_all_snapshots(self) -> Dict[str, dict]:
        return {z: r.snapshot() for z, r in self._zones.items()}

    def run(self, zone_id: str) -> dict:
        """Fetch registry snapshot for the zone."""
        return self.get_registry(zone_id).snapshot()

    def apply_scenario_overrides(self, scenario: str):
        """Mutate registry state for a demo scenario."""
        if scenario in ("vizag_pattern", "vizag"):
            for zone_id, cfg in VIZAG_SCENARIO.items():
                zr = self._zones.get(zone_id)
                if zr:
                    for k, v in cfg.items():
                        setattr(zr, k, v)

    def tick(self, dt_seconds: float = 2.0):
        """Age the shift-change proximity counter each tick."""
        for zr in self._zones.values():
            new_prox = zr.shift_change_proximity_minutes - (dt_seconds / 60.0)
            if new_prox < 0:
                # Shift just changed — reset to ~90 min
                new_prox = 90 + (time.time() % 10)
            zr.shift_change_proximity_minutes = new_prox
