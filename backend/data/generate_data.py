"""
Synthetic data generator for Industrial Memory Intelligence.
Produces ~5000 labeled training rows + historical incident library.
"""
import json, random, math, pathlib
import numpy as np
import pandas as pd

SEED = 42
random.seed(SEED)
np.random.seed(SEED)

PERMIT_TYPES = ["none", "hot_work", "confined_space", "electrical"]
ZONE_IDS = [f"ZONE_{i}" for i in range(1, 9)]
DATA_DIR = pathlib.Path(__file__).parent

# ── Label logic ──────────────────────────────────────────────────────────────

def compute_label(row, noise_p=0.06):
    gas      = row["gas_ppm"]
    roc      = row["gas_rate_of_change"]
    permit   = row["permit_type"]
    dist     = row["permit_distance_m"]
    maint    = row["maintenance_active"]
    shift    = row["shift_change_proximity_minutes"]
    p_active = row["permit_active"]

    risk = 0.0

    # Gas contribution
    if gas < 200:
        risk += 0.05
    elif gas < 500:
        risk += 0.25
    elif gas < 1000:
        risk += 0.55
    else:
        risk += 0.85

    # Rate of change (slow upward drift)
    if roc > 30:   risk += 0.20
    elif roc > 10: risk += 0.10

    # Permit proximity compound
    if p_active and permit in ("hot_work", "confined_space"):
        if dist < 20:  risk += 0.30
        elif dist < 50: risk += 0.15
        else:           risk += 0.05

    # Maintenance compound
    if maint and gas > 300:
        risk += 0.12

    # Shift changeover vulnerability
    if shift < 10:
        risk += 0.15
    elif shift < 30:
        risk += 0.07

    # Add noise
    risk += np.random.normal(0, 0.08)
    risk = float(np.clip(risk, 0, 1))

    # Random label flip for noise
    if random.random() < noise_p:
        return random.choice(["safe", "warning", "critical"])

    if risk < 0.30:   return "safe"
    elif risk < 0.60: return "warning"
    else:             return "critical"


def generate_row(zone_id):
    # Gas follows a gamma-ish distribution, mostly low
    gas_ppm = float(np.clip(np.random.exponential(300), 10, 2500))
    gas_roc = float(np.random.normal(5, 15))  # ppm/min
    p_active = random.random() < 0.45
    permit_type = random.choice(PERMIT_TYPES) if p_active else "none"
    permit_dist = float(np.random.uniform(5, 200)) if p_active else 200.0
    maint_active = random.random() < 0.30
    shift_prox   = float(np.random.uniform(0, 120))
    row = {
        "zone_id": zone_id,
        "gas_ppm": round(gas_ppm, 1),
        "gas_rate_of_change": round(gas_roc, 2),
        "permit_active": p_active,
        "permit_type": permit_type,
        "permit_distance_m": round(permit_dist, 1),
        "maintenance_active": maint_active,
        "shift_change_proximity_minutes": round(shift_prox, 1),
    }
    row["label"] = compute_label(row)
    return row


def generate_dataset(n=5000):
    rows = [generate_row(random.choice(ZONE_IDS)) for _ in range(n)]
    df = pd.DataFrame(rows)
    path = DATA_DIR / "training_data.csv"
    df.to_csv(path, index=False)
    print(f"[DataGen] Wrote {len(df)} rows → {path}")
    return df


# ── Historical incident library ───────────────────────────────────────────────

INCIDENTS = [
    {
        "id": "INC-001",
        "name": "Visakhapatnam Steel Plant Coke Oven Battery Explosion",
        "date": "2025-01-14",
        "zone_type": "coke_processing",
        "gas_ppm": 1450,
        "gas_rate_of_change": 48,
        "permit_active": True,
        "permit_type": "confined_space",
        "permit_distance_m": 12,
        "maintenance_active": True,
        "shift_change_proximity_minutes": 8,
        "label": "critical",
        "regulatory_violations": [
            "OISD-STD-105 Clause 7.3: Permit-to-Work system failure — confined space entry initiated without gas clearance certificate.",
            "OISD-STD-105 Clause 12.1: Hot work within exclusion zone during elevated flammable gas conditions.",
            "Factories Act 1948 Section 36: Employer failed to remove dangerous fumes before authorising worker entry into confined space.",
            "Factories Act 1948 Section 36A: No breathing apparatus provided for confined space workers despite gas sensor alerts."
        ],
        "narrative": "In the early hours of 14 January 2025, pressure sensors on Coke Oven Battery No. 7 at the Visakhapatnam Steel Plant began registering a sustained upward drift in coke oven gas (COG) concentration. Over a period of approximately three to four hours, readings climbed from a baseline of around 350 ppm to values exceeding 1,400 ppm — a rate of change that automatic alert logic set to static high-threshold triggers failed to flag, because at no single moment did the instantaneous reading cross the configured alarm setpoint in isolation. A confined space entry permit had been issued for routine refractory inspection work inside an adjacent battery vault approximately 12 metres from the sensor cluster. That permit had not been reviewed or suspended when gas readings began rising. Simultaneously, a shift handover was in progress: the outgoing shift supervisor had verbally communicated the rising readings to the incoming team, but no formal escalation was initiated and the written handover log did not include the sensor trend data. At approximately 06:40, ignition occurred — the precise ignition source was not established in preliminary reports, but potential sources included electrical equipment operating inside the vault and residual heat from prior oven pushing operations. The resulting deflagration caused structural damage to the battery top deck and adjacent infrastructure. The causal chain demonstrates a compound-risk pattern: gradual sensor drift, an active confined space permit in proximity, maintenance personnel on-site, and organisational vulnerability at shift changeover — none of which individually would have triggered legacy threshold alarms."
    },
    {
        "id": "INC-002",
        "name": "Mangalore Refinery Hydrogen Sulfide Release — Tank Farm",
        "date": "2019-11-03",
        "zone_type": "tank_farm",
        "gas_ppm": 820,
        "gas_rate_of_change": 22,
        "permit_active": True,
        "permit_type": "hot_work",
        "permit_distance_m": 18,
        "maintenance_active": False,
        "shift_change_proximity_minutes": 35,
        "label": "critical",
        "regulatory_violations": [
            "OISD-STD-105 Clause 7.1: Hot work permit issued without confirming area gas-free status.",
            "Factories Act 1948 Section 36: Failure to measure H2S concentration before authorising work in vicinity of storage vessels."
        ],
        "narrative": "At a crude oil tank farm in Mangalore, a hot work permit was authorised for weld repairs on a secondary containment drain line. H2S sensors in the adjacent manifold area had been showing a slow upward trend for approximately 90 minutes prior to work commencement, attributed initially to a nearby drain cleaning operation. The permit issuer relied on a spot measurement taken at ground level rather than at the elevation where H2S was accumulating. When welding commenced, the accumulated vapour ignited. The incident highlighted how H2S, being heavier than air, can stratify and remain undetected by sensors positioned at breathing-zone height. The compound risk — hot work authorised, sensors trending upward but not yet at alarm threshold, no re-verification of gas status before ignition — mirrors patterns seen in other refinery incidents globally."
    },
    {
        "id": "INC-003",
        "name": "Bongaigaon Refinery Naphtha Pump Seal Fire",
        "date": "2021-06-22",
        "zone_type": "pump_house",
        "gas_ppm": 650,
        "gas_rate_of_change": 35,
        "permit_active": True,
        "permit_type": "hot_work",
        "permit_distance_m": 9,
        "maintenance_active": True,
        "shift_change_proximity_minutes": 5,
        "label": "critical",
        "regulatory_violations": [
            "OISD-STD-105 Clause 8.4: No fire watch posted during hot work in flammable liquid pump house.",
            "Factories Act 1948 Section 36: Failure to assess accumulated vapour risk from leaking pump seal before initiating hot work."
        ],
        "narrative": "A mechanical seal on a naphtha transfer pump had been reported as weeping for two shifts prior to the incident. A maintenance team was authorised under a hot work permit to address the seal — but the permit was issued without a gas test immediately preceding work start. Naphtha vapour had accumulated in the low-lying pump house over the prior shift. The rate of change of the hydrocarbon sensor in the pump house had been increasing for approximately 40 minutes. At shift change — five minutes before the new shift supervisor arrived — ignition occurred from grinding sparks. Absence of a fire watch and failure to re-verify gas readings after the prior shift's condition change were cited as primary systemic failures."
    },
    {
        "id": "INC-004",
        "name": "Paradip Refinery Cooling Water System Ammonia Escape",
        "date": "2020-08-15",
        "zone_type": "utility_area",
        "gas_ppm": 450,
        "gas_rate_of_change": 12,
        "permit_active": False,
        "permit_type": "none",
        "permit_distance_m": 200,
        "maintenance_active": True,
        "shift_change_proximity_minutes": 55,
        "label": "warning",
        "regulatory_violations": [
            "OISD-STD-105 Clause 10.2: Toxic gas emergency response plan not activated within required timeframe.",
            "Factories Act 1948 Section 41B: Failure to disclose hazard information to workers before maintenance commencement."
        ],
        "narrative": "During scheduled maintenance of a cooling water system at Paradip Refinery, a flange on an ammonia injection line was found to be corroded beyond documented inspection records. Removal of the flange bolt set caused a release of pressurised ammonia. The maintenance team had not been briefed on the specific hazard of ammonia in the cooling circuit, and no gas monitors were deployed at the work location. Slow drift of ammonia readings on a nearby fixed detector had been noted but attributed to routine process fluctuation. The incident resulted in respiratory injuries to three maintenance workers. Post-incident review found that the maintenance work order did not include a reference to the ammonia hazard in the cooling circuit, representing a failure in hazard communication."
    },
    {
        "id": "INC-005",
        "name": "Gujarat Chemical Plant Chlorine Cylinder Storage Leak",
        "date": "2018-03-10",
        "zone_type": "chemical_storage",
        "gas_ppm": 380,
        "gas_rate_of_change": 8,
        "permit_active": True,
        "permit_type": "electrical",
        "permit_distance_m": 25,
        "maintenance_active": False,
        "shift_change_proximity_minutes": 15,
        "label": "warning",
        "regulatory_violations": [
            "OISD-STD-105 Clause 11.1: Electrical work in classified hazardous area without proper area classification review.",
            "Factories Act 1948 Section 36: Work authorised in proximity to toxic gas storage without current atmospheric monitoring."
        ],
        "narrative": "An electrical maintenance team was tasked with replacing a motor starter unit in a panel adjacent to a chlorine cylinder storage bay. A cylinder valve had developed a minor weeping leak that had been identified in the morning inspection log but flagged as non-urgent. Chlorine sensor readings in the storage area had drifted upward slightly over the preceding four hours. The electrical permit was issued without cross-referencing the inspection log entry for the leaking cylinder. During panel work, a spark from the starter replacement caused a minor flash in the presence of chlorine-contaminated air. No fire resulted, but two technicians experienced chlorine inhalation. The incident demonstrated the failure of permit systems to aggregate hazard information across disciplines — a leak identified by one team invisible to another team operating nearby."
    },
    {
        "id": "INC-006",
        "name": "Assam Oil Field Wellhead Gas Blowout — Baghjan Pattern",
        "date": "2020-05-27",
        "zone_type": "wellhead",
        "gas_ppm": 2100,
        "gas_rate_of_change": 95,
        "permit_active": True,
        "permit_type": "hot_work",
        "permit_distance_m": 30,
        "maintenance_active": True,
        "shift_change_proximity_minutes": 22,
        "label": "critical",
        "regulatory_violations": [
            "OISD-STD-105 Clause 7.3: Permit-to-Work system failure — well control event not triggering automatic permit suspension.",
            "Factories Act 1948 Section 36: No competent person present during high-risk well intervention operation."
        ],
        "narrative": "During a workover operation on a natural gas well, a well control event began with an unexpected increase in pit gain — an early indicator of formation fluid influx. The gas sensor at the wellhead showed a rapid rate-of-change that significantly exceeded the normal operational envelope. A hot work permit for chemical injection equipment nearby had not been suspended when the well control alert was issued. Maintenance personnel were on-site conducting routine checks on a mud pump. The combination of a well control event in progress, an active hot work permit in the 30-metre radius, and maintenance activity created a critical compound risk window. The subsequent uncontrolled gas release led to ignition. The causal chain is now cited in OISD training materials as an example of permit system failure under dynamic operational conditions."
    },
    {
        "id": "INC-007",
        "name": "Haldia Petrochemicals Ethylene Compressor Seal Failure",
        "date": "2017-09-08",
        "zone_type": "compressor_house",
        "gas_ppm": 900,
        "gas_rate_of_change": 41,
        "permit_active": False,
        "permit_type": "none",
        "permit_distance_m": 200,
        "maintenance_active": True,
        "shift_change_proximity_minutes": 3,
        "label": "critical",
        "regulatory_violations": [
            "OISD-STD-105 Clause 9.2: Gas detector not calibrated within prescribed interval — false baseline contributed to delayed alarm.",
            "Factories Act 1948 Section 36A: No emergency escape breathing devices provided to workers in compressor house."
        ],
        "narrative": "A mechanical seal on a high-pressure ethylene compressor failed during a maintenance window. The failure mode was a rapid leak rather than a gradual weeping, causing a fast rate-of-change in the compressor house hydrocarbon detector. However, the detector's baseline calibration had drifted — it had not been calibrated within the OISD-mandated interval — meaning the absolute ppm reading was lower than actual conditions. Two maintenance technicians were inside the compressor house conducting unrelated tasks at the moment of seal failure. The shift change was three minutes away; the outgoing supervisor had not yet formally briefed the incoming team. The combination of rapid gas accumulation, miscalibrated detection, and personnel on-site during a transient maintenance window resulted in both technicians requiring emergency medical treatment. The incident highlighted that rate-of-change detection — independent of absolute threshold — would have provided earlier warning."
    },
    {
        "id": "INC-008",
        "name": "Chennai Port LPG Sphere Valve Actuator Failure",
        "date": "2022-02-14",
        "zone_type": "lpg_storage",
        "gas_ppm": 720,
        "gas_rate_of_change": 18,
        "permit_active": True,
        "permit_type": "electrical",
        "permit_distance_m": 14,
        "maintenance_active": True,
        "shift_change_proximity_minutes": 45,
        "label": "critical",
        "regulatory_violations": [
            "OISD-STD-105 Clause 7.1: Electrical permit issued in LPG storage classified zone without gas-free certification.",
            "Factories Act 1948 Section 36: Failure to isolate LPG source before authorising electrical work in proximity."
        ],
        "narrative": "At an LPG storage facility at Chennai Port, an electrical maintenance team was dispatched to repair a faulty actuator on a sphere root valve. The actuator panel was located within the classified zone boundary of the LPG sphere. A gas sensor 14 metres from the work location had been recording a slow upward drift in LPG vapour concentration, attributed to minor fugitive emissions from a nearby loading arm flex hose. The electrical work permit was issued without a simultaneous gas reading at the actuator location. During the actuator replacement, a loose terminal connection caused a spark. The accumulated LPG vapour ignited, causing a flash fire. The maintenance team sustained burns. Post-incident analysis revealed that the permit-issuing authority did not have access to real-time sensor data for the zone during permit authorisation."
    },
    {
        "id": "INC-009",
        "name": "Numaligarh Refinery FCC Unit Catalyst Handling H2S Exposure",
        "date": "2023-05-11",
        "zone_type": "process_unit",
        "gas_ppm": 280,
        "gas_rate_of_change": 7,
        "permit_active": True,
        "permit_type": "confined_space",
        "permit_distance_m": 8,
        "maintenance_active": False,
        "shift_change_proximity_minutes": 20,
        "label": "warning",
        "regulatory_violations": [
            "OISD-STD-105 Clause 7.3: Confined space entry without continuous H2S monitoring inside the space.",
            "Factories Act 1948 Section 36: No attendant stationed outside confined space during entry."
        ],
        "narrative": "During a turnaround maintenance period at Numaligarh Refinery, a confined space entry permit was issued for inspection of an FCC catalyst hopper. H2S is a known byproduct of FCC catalyst decomposition. A fixed sensor 8 metres from the entry point showed a mild upward drift that had been ongoing for 90 minutes. The confined space atmosphere test was conducted before entry using a portable multigas monitor, and conditions were within acceptable limits at time of entry. However, no continuous monitoring was conducted inside the space, and no attendant was stationed at the entry point — both required by OISD and the Factories Act. When the inspector moved deeper into the hopper, localised H2S concentrations exceeded safe limits. The inspector lost consciousness and required rescue. The critical systemic failure was the absence of continuous internal monitoring and an outside attendant — making the initial gas clearance irrelevant once conditions inside changed."
    },
    {
        "id": "INC-010",
        "name": "Kochi Refinery Hydrocracker Unit Hydrogen Leak",
        "date": "2016-07-19",
        "zone_type": "process_unit",
        "gas_ppm": 1100,
        "gas_rate_of_change": 62,
        "permit_active": False,
        "permit_type": "none",
        "permit_distance_m": 200,
        "maintenance_active": False,
        "shift_change_proximity_minutes": 70,
        "label": "critical",
        "regulatory_violations": [
            "OISD-STD-105 Clause 9.1: Gas detectors in process unit not in functional test-verified state at time of incident.",
            "Factories Act 1948 Section 41B: Emergency shutdown procedure not initiated within prescribed time after first gas alarm."
        ],
        "narrative": "A flange joint in the high-pressure hydrogen circuit of the hydrocracker unit developed a leak during normal operations. Hydrogen, being colourless and odourless, is detectable only by dedicated catalytic bead or electrochemical sensors. Two of the four sensors in the unit had been taken offline for maintenance and had not yet been returned to service. The remaining sensors detected a rapid rate of change in hydrogen concentration, triggering a level-one alarm. The emergency shutdown procedure required operator confirmation within two minutes of a level-one alarm; due to staffing levels during that shift and ambiguity in alarm acknowledgement procedures, the shutdown was delayed by eight minutes. The hydrogen plume reached an ignition source — a running pump motor — and deflagrated. The incident is referenced in OISD training as a case study in sensor coverage gaps and alarm response time requirements."
    },
    {
        "id": "INC-011",
        "name": "Panipat Refinery Gas Fractionation Unit Propane Release",
        "date": "2019-04-03",
        "zone_type": "fractionation",
        "gas_ppm": 560,
        "gas_rate_of_change": 25,
        "permit_active": True,
        "permit_type": "hot_work",
        "permit_distance_m": 22,
        "maintenance_active": True,
        "shift_change_proximity_minutes": 12,
        "label": "critical",
        "regulatory_violations": [
            "OISD-STD-105 Clause 8.1: Hot work permit not suspended upon detection of hydrocarbon gas above 10% LEL.",
            "Factories Act 1948 Section 36: Workers not evacuated from area upon gas detection alarm activation."
        ],
        "narrative": "A propane release occurred from a corroded instrument impulse line in the gas fractionation unit. Fixed detectors registered readings above 10% LEL — the OISD threshold requiring automatic hot work permit suspension. However, the hot work permit was not suspended, and a crew conducting weld repairs on a non-process line approximately 22 metres away was not informed of the gas detection event. Maintenance personnel were simultaneously working on a heat exchanger in the unit. Shift change was 12 minutes away. The gas cloud migrated to the welding location and ignited. The root cause investigation found that the gas detection alarm had been acknowledged at the control room but the field action — permit suspension and area evacuation — had not been executed before ignition. The permit system was not electronically integrated with the gas detection system."
    },
    {
        "id": "INC-012",
        "name": "Dahej LNG Terminal Boiloff Gas Accumulation",
        "date": "2021-11-29",
        "zone_type": "lng_terminal",
        "gas_ppm": 340,
        "gas_rate_of_change": 9,
        "permit_active": False,
        "permit_type": "none",
        "permit_distance_m": 200,
        "maintenance_active": True,
        "shift_change_proximity_minutes": 60,
        "label": "warning",
        "regulatory_violations": [
            "OISD-STD-105 Clause 10.1: Boiloff gas management procedure not followed during marine transfer operation.",
            "Factories Act 1948 Section 41B: Hazard information regarding boiloff accumulation not communicated to maintenance personnel on jetty."
        ],
        "narrative": "During an LNG cargo transfer operation at Dahej terminal, boiloff gas from the cargo arms began accumulating in a low-lying area of the jetty structure due to an unexpected change in wind direction. Fixed sensors in the area registered a slow but sustained upward drift in methane concentration. Simultaneously, maintenance personnel were conducting routine inspection work on jetty safety equipment — work that had been scheduled independently of the ship transfer operation. The maintenance team had not been briefed on the boiloff accumulation condition. While concentration levels did not reach ignition threshold and no incident resulted, a near-miss report captured the compound risk: slow gas accumulation, maintenance personnel on-site, and a lack of inter-team communication about changing atmospheric conditions. The near-miss was incorporated into OISD training materials."
    },
    {
        "id": "INC-013",
        "name": "Vizag Fertilizer Plant Ammonia Synthesis Loop Leak",
        "date": "2015-08-20",
        "zone_type": "synthesis_loop",
        "gas_ppm": 780,
        "gas_rate_of_change": 30,
        "permit_active": True,
        "permit_type": "confined_space",
        "permit_distance_m": 17,
        "maintenance_active": True,
        "shift_change_proximity_minutes": 7,
        "label": "critical",
        "regulatory_violations": [
            "OISD-STD-105 Clause 7.3: Confined space entry permitted while adjacent process equipment was in pressurised state.",
            "Factories Act 1948 Section 36: No atmospheric testing conducted after process equipment state change near confined space."
        ],
        "narrative": "At a fertilizer manufacturing complex, a confined space entry was authorised for inspection of a synthesis loop vessel manway. Adjacent heat exchanger equipment remained in a pressurised state — a deviation from the standard isolation requirement — because a full unit shutdown had not been feasible. Ammonia concentration sensors in the area had been drifting upward for approximately 50 minutes, consistent with slow fugitive emissions from the pressurised exchanger. Maintenance personnel were on-site conducting unrelated gasket replacement work 17 metres from the confined space entry point. Seven minutes before the planned shift handover, the entry team commenced descent. A sudden release from the exchanger caused a rapid escalation of ammonia concentration inside and around the confined space. Two workers required hospitalisation. The incident highlighted the risk of confined space entry adjacent to non-isolated pressurised equipment, and the inadequacy of static point-in-time gas testing in dynamic process environments."
    },
    {
        "id": "INC-014",
        "name": "Jamnagar Refinery FGS Compressor Building Gas Cloud",
        "date": "2024-03-05",
        "zone_type": "compressor_house",
        "gas_ppm": 830,
        "gas_rate_of_change": 38,
        "permit_active": True,
        "permit_type": "electrical",
        "permit_distance_m": 11,
        "maintenance_active": False,
        "shift_change_proximity_minutes": 25,
        "label": "critical",
        "regulatory_violations": [
            "OISD-STD-105 Clause 7.1: Electrical permit issued without gas clearance in compressor building.",
            "Factories Act 1948 Section 36: Employer failed to provide continuous gas monitoring for workers during electrical isolation work."
        ],
        "narrative": "An electrical isolation team entered the fuel gas system compressor building to carry out a live panel isolation under permit. A small but persistent hydrocarbon leak from a compressor discharge valve packing had been accumulating in the building over the preceding shift — the building ventilation system had been operating at reduced capacity due to fan belt replacement earlier that day. Sensor readings inside the building had been incrementally rising. The rate of change over the 90 minutes prior to permit issuance showed a consistent upward trend that was not reviewed as part of the permit authorisation process. The electrical work involved removal of a fuse carrier — an action that can produce a spark. The resulting flash fire caused minor burns to one team member. Post-incident, the facility implemented a requirement for rate-of-change review as part of the permit authorisation checklist."
    },
    {
        "id": "INC-015",
        "name": "Hazira Gas Processing Terminal Amine Unit Release",
        "date": "2022-09-17",
        "zone_type": "gas_processing",
        "gas_ppm": 490,
        "gas_rate_of_change": 14,
        "permit_active": True,
        "permit_type": "hot_work",
        "permit_distance_m": 28,
        "maintenance_active": True,
        "shift_change_proximity_minutes": 40,
        "label": "critical",
        "regulatory_violations": [
            "OISD-STD-105 Clause 8.2: Hot work permit radius not extended when gas reading exceeded 5% LEL in adjacent area.",
            "Factories Act 1948 Section 36: Workers not withdrawn from hazardous zone upon gas alarm, pending atmosphere re-verification."
        ],
        "narrative": "At a gas processing terminal, a rich amine solution line developed a weeping flange leak that began releasing hydrogen sulfide and hydrocarbon vapours into the amine unit area. A hot work permit was active for welding repairs on a structural member approximately 28 metres from the leak — outside the default exclusion radius for routine hot work permits. As the gas cloud expanded downwind, sensor readings at the boundary of the exclusion zone crossed 5% LEL, which per OISD-STD-105 should have triggered automatic extension of the exclusion zone and suspension of hot work. This action was not taken. Maintenance personnel were working inside the amine unit on pump overhaul tasks. The gas cloud eventually reached the welding location, and ignition occurred approximately 22 minutes after the 5% LEL threshold was first crossed. The primary causal failure was the absence of a dynamic, sensor-integrated permit exclusion zone management system."
    },
]


def generate_incidents():
    path = DATA_DIR / "incident_library.json"
    with open(path, "w") as f:
        json.dump(INCIDENTS, f, indent=2)
    print(f"[DataGen] Wrote {len(INCIDENTS)} incidents → {path}")
    return INCIDENTS


if __name__ == "__main__":
    generate_dataset()
    generate_incidents()
    print("[DataGen] Done.")
