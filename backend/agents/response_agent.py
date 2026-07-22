"""
ResponseAgent: assembles the final structured alert object from all sub-agents.
"""
import time, os
from typing import List

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")

MITIGATION_TEMPLATES = {
    "hot_work": [
        "IMMEDIATELY suspend all hot work permits within 50m of {zone_id}.",
        "Verify gas concentration with a portable multi-gas monitor at the work site.",
        "Do not resume hot work until gas reading is below 10% LEL for 15 consecutive minutes.",
        "Notify Area Safety Officer and Control Room Supervisor.",
        "Account for all personnel in the zone — confirm headcount with team leads.",
        "Stand by fire tender and foam system — verify readiness.",
        "Review and update PTW before any re-entry.",
    ],
    "confined_space": [
        "IMMEDIATELY order withdrawal of all confined space entry personnel from {zone_id}.",
        "Do not attempt rescue without SCBA and a fully briefed rescue team.",
        "Suspend the confined space entry permit — mark as void.",
        "Establish a 30m exclusion zone around the confined space entry point.",
        "Notify the Shift Incharge and Plant Safety Officer.",
        "Initiate gas purge and ventilation of the confined space — do not re-enter until atmosphere is certified clear.",
        "Preserve all permit documentation for incident investigation.",
    ],
    "electrical": [
        "IMMEDIATELY halt all electrical isolation/energisation work in {zone_id}.",
        "Ensure all electrical sources in the exclusion zone are de-energised and LOTO applied.",
        "Verify gas concentration at the electrical panel location with portable monitor.",
        "Do not restore electrical supply until gas hazard is resolved and atmosphere certified.",
        "Notify Control Room to monitor for arc flash or ignition events from running equipment.",
        "Account for all electrical maintenance personnel.",
    ],
    "default": [
        "IMMEDIATELY alert all personnel in {zone_id} to stand by for possible evacuation.",
        "Notify Shift Supervisor and Control Room of elevated risk status.",
        "Suspend all non-essential activities in the zone.",
        "Deploy portable gas monitors to confirm readings.",
        "Review all active permits in zone — consider suspension.",
        "Prepare emergency response team for rapid deployment.",
        "Document timeline of sensor readings for incident investigation.",
    ],
}


def _get_mitigation_steps(permit_type: str, zone_id: str) -> List[str]:
    template_key = permit_type if permit_type in MITIGATION_TEMPLATES else "default"
    steps = MITIGATION_TEMPLATES[template_key]
    return [s.replace("{zone_id}", zone_id) for s in steps]


def _format_alert_text_template(zone_id: str, risk_score: float, incident: dict,
                                  factors: List[str]) -> str:
    inc_name = incident.get("name", "Unknown incident") if incident else "historical records"
    sim = incident.get("similarity_score", 0) if incident else 0
    f_list = ", ".join(factors[:3])
    return (
        f"CRITICAL COMPOUND RISK DETECTED — {zone_id}. "
        f"Unified risk score: {risk_score:.0f}/100. "
        f"Contributing factors: {f_list}. "
        f"Pattern matches {inc_name} ({sim:.0%} similarity). "
        f"Immediate action required — see mitigation checklist."
    )


class ResponseAgent:
    def assemble_alert(
        self,
        zone_id: str,
        correlation_result: dict,
        incident: dict | None,
        citations: List[str],
        pattern_onset_time: float,
    ) -> dict:
        risk_score     = correlation_result["risk_score"]
        factors        = correlation_result["contributing_factors"]
        permit_type    = "default"

        # Find permit type from factors
        for f in factors:
            for pt in ["hot_work", "confined_space", "electrical"]:
                if pt in f:
                    permit_type = pt
                    break

        mitigation = _get_mitigation_steps(permit_type, zone_id)
        lead_time_minutes = round((time.time() - pattern_onset_time) / 60, 1)

        # Try LLM-enhanced text, fall back gracefully
        alert_text = _format_alert_text_template(zone_id, risk_score, incident, factors)

        return {
            "zone_id":              zone_id,
            "risk_score":           risk_score,
            "status":               correlation_result["status"],
            "alert_text":           alert_text,
            "contributing_factors": factors,
            "xgb_score":            correlation_result.get("xgb_score", 0),
            "drift_score":          correlation_result.get("drift_score", 0),
            "matched_incident":     incident,
            "regulatory_citations": citations,
            "mitigation_checklist": mitigation,
            "lead_time_minutes":    lead_time_minutes,
            "pattern_onset_ts":     pattern_onset_time,
            "generated_at":         time.time(),
        }

    def run(self, zone_id: str, correlation_result: dict, incident: dict | None,
            citations: List[str], pattern_onset_time: float) -> dict:
        """Assemble the final alert object and log action."""
        from agents.log_bus import log
        log(f"Response agent: assembling alert for {zone_id}")
        result = self.assemble_alert(zone_id, correlation_result, incident, citations, pattern_onset_time)
        return result
