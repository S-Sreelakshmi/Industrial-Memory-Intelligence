"""
ComplianceAgent: maps live state + matched incident to specific regulatory citations.
"""
from typing import List

# Regulatory citation templates keyed by condition
CITATION_MAP = {
    "hot_work_permit_proximity": [
        "OISD-STD-105 Clause 7.1: Hot work permit must verify gas-free status within exclusion zone before commencement.",
        "OISD-STD-105 Clause 8.1: Hot work permit must be suspended when gas concentration exceeds 10% LEL in the work area.",
        "Factories Act 1948 Section 36: No person shall be required to work in conditions where dangerous concentrations of flammable gas exist without appropriate controls.",
    ],
    "confined_space_permit_proximity": [
        "OISD-STD-105 Clause 7.3: Confined space entry permit requires gas clearance certificate issued within 30 minutes of entry.",
        "OISD-STD-105 Clause 7.3: Permit must be suspended on any change in process conditions affecting the confined space atmosphere.",
        "Factories Act 1948 Section 36: Employer shall ensure all dangerous fumes are removed before workers enter any confined space.",
        "Factories Act 1948 Section 36A: Breathing apparatus and safety harness mandatory for confined space entry where atmospheric hazard exists.",
    ],
    "electrical_permit_proximity": [
        "OISD-STD-105 Clause 7.1: Electrical work permits in classified hazardous areas require concurrent gas-free certification.",
        "OISD-STD-105 Clause 11.1: Electrical isolation procedures must account for flammable gas presence in area classification.",
        "Factories Act 1948 Section 36: Electrical work in atmospheres with flammable gas requires specific authorisation and atmospheric monitoring.",
    ],
    "maintenance_during_gas_event": [
        "OISD-STD-105 Clause 10.2: All maintenance activities in an area with active gas detection event must be suspended pending gas clearance.",
        "Factories Act 1948 Section 41B: Employer must communicate real-time hazard information to all workers in the affected zone.",
    ],
    "active_shift_changeover": [
        "OISD-STD-105 Clause 5.1: Shift handover procedures must include transfer of all active permits and ongoing hazard conditions.",
        "OISD-STD-105 Clause 5.2: No high-risk operations shall commence during the final 15 minutes of a shift without supervisory review.",
    ],
    "critical_gas_level": [
        "OISD-STD-105 Clause 9.1: Continuous gas monitoring required in all process areas; alarm response procedure must be activated on Level-2 alarm.",
        "Factories Act 1948 Section 36: Immediate evacuation required when gas concentration exceeds 25% LEL in occupied work areas.",
    ],
    "rapid_gas_rise": [
        "OISD-STD-105 Clause 9.2: Rate-of-change alarms must be configured on all gas detectors in process areas — absolute threshold alarms are insufficient alone.",
        "OISD-STD-105 Clause 12.1: Sustained upward trend in flammable gas readings must trigger immediate area isolation review.",
    ],
    "sustained_gas_drift": [
        "OISD-STD-105 Clause 9.2: Slow upward drift in gas readings constitutes a process deviation requiring supervisory escalation even if absolute alarm threshold is not yet reached.",
    ],
}

ALWAYS_APPLICABLE = [
    "OISD-STD-105 Clause 6.1: Site Emergency Response Plan must be activated when compound risk conditions are identified.",
    "Factories Act 1948 Section 41C: Onsite emergency plan must be practiced and personnel must be aware of roles before incident conditions arise.",
]


class ComplianceAgent:
    def generate_citations(self, contributing_factors: List[str],
                            incident: dict | None = None) -> List[str]:
        citations = []
        seen = set()

        for factor in contributing_factors:
            # Map factor to citation key
            key = None
            for k in CITATION_MAP:
                if k.split("_")[0] in factor or k in factor:
                    key = k
                    break
            # Direct match
            if factor in CITATION_MAP:
                key = factor

            if key and key in CITATION_MAP:
                for c in CITATION_MAP[key]:
                    if c not in seen:
                        citations.append(c)
                        seen.add(c)

        # Include incident-specific violations if available
        if incident:
            for v in incident.get("regulatory_violations", [])[:2]:
                if v not in seen:
                    citations.append(v)
                    seen.add(v)

        # Always applicable
        for c in ALWAYS_APPLICABLE:
            if c not in seen:
                citations.append(c)
                seen.add(c)

        return citations[:8]   # cap for readability

    def run(self, contributing_factors: List[str], incident: dict | None = None) -> List[str]:
        """Generate citations and log action."""
        from agents.log_bus import log
        log("Compliance agent: generating citations for risk factors")
        result = self.generate_citations(contributing_factors, incident)
        return result
