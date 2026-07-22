import time
from typing import Dict, List, Tuple, Optional
from agents.telemetry_agent import TelemetryAgent
from agents.registry_agent import RegistryAgent
from agents.correlation_agent import CorrelationAgent
from agents.precedent_agent import PrecedentAgent
from agents.compliance_agent import ComplianceAgent
from agents.response_agent import ResponseAgent
from agents.log_bus import log

class Orchestrator:
    def __init__(
        self,
        telemetry: TelemetryAgent,
        registry: RegistryAgent,
        correlation: CorrelationAgent,
        precedent: PrecedentAgent,
        compliance: ComplianceAgent,
        response: ResponseAgent
    ):
        self.telemetry = telemetry
        self.registry = registry
        self.correlation = correlation
        self.precedent = precedent
        self.compliance = compliance
        self.response = response
        
        self.pattern_onset: Dict[str, float] = {}          # zone_id → timestamp when risk went critical
        self.zone_risk_cache: Dict[str, dict] = {}         # zone_id → risk result
        self.zone_alert_cache: Dict[str, dict] = {}        # zone_id → alert object

    def run_pipeline_for_zone(self, zone_id: str) -> Tuple[dict, Optional[dict]]:
        """
        Runs the full agent pipeline for a specific zone.
        Returns a tuple of (correlation_result, alert_object).
        """
        # 1. Telemetry Agent
        t_data = self.telemetry.run(zone_id)
        history = self.telemetry.get_telemetry(zone_id).ppm_history

        # 2. Registry Agent
        r_data = self.registry.run(zone_id)

        # 3. Correlation Agent
        result = self.correlation.run(zone_id, t_data, r_data, history)

        # Track pattern onset
        if result["status"] == "critical":
            if zone_id not in self.pattern_onset:
                self.pattern_onset[zone_id] = time.time()
                log(f"⚠ ONSET DETECTED {zone_id} — starting lead-time counter")
        else:
            self.pattern_onset.pop(zone_id, None)

        self.zone_risk_cache[zone_id] = {
            **result,
            "telemetry": t_data,
            "registry": r_data,
        }

        alert_obj = None
        # 4. Run memory search if critical
        if result["status"] == "critical":
            footprint = {
                **t_data,
                **r_data,
                "contributing_factors": result["contributing_factors"],
            }
            
            # 4. Precedent Agent
            incident = self.precedent.run(zone_id, result["risk_score"], footprint)
            
            # 5. Compliance Agent
            citations = self.compliance.run(result["contributing_factors"], incident)
            
            # 6. Response Agent
            onset_ts = self.pattern_onset.get(zone_id, time.time())
            alert_obj = self.response.run(
                zone_id, result, incident, citations, onset_ts
            )
            self.zone_alert_cache[zone_id] = alert_obj
        else:
            self.zone_alert_cache.pop(zone_id, None)

        return result, alert_obj

    def reset(self):
        """Reset all caches and onset trackers."""
        self.pattern_onset.clear()
        self.zone_risk_cache.clear()
        self.zone_alert_cache.clear()
