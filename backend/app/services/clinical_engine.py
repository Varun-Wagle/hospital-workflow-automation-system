from datetime import datetime, timezone
import re
from typing import Any, Dict, List, Tuple


LAB_REFERENCE_CATALOG: Dict[str, Dict[str, Any]] = {
    "potassium": {
        "panel": "Basic Metabolic Panel",
        "unit": "mmol/L",
        "low": 3.5,
        "high": 5.1,
        "crit_low": 2.8,
        "crit_high": 6.0,
        "plain_desc": "Potassium helps regulate nerve signals, muscle contractions, and a steady heartbeat.",
    },
    "troponin i": {
        "panel": "Cardiac Biomarkers",
        "unit": "ng/mL",
        "low": 0.0,
        "high": 0.04,
        "crit_low": None,
        "crit_high": 0.10,
        "plain_desc": "Troponin I is a heart muscle protein checked to rule out heart muscle strain or injury.",
    },
    "glucose": {
        "panel": "Basic Metabolic Panel",
        "unit": "mg/dL",
        "low": 70.0,
        "high": 140.0,
        "crit_low": 50.0,
        "crit_high": 450.0,
        "plain_desc": "Blood glucose measures the sugar level circulating in your bloodstream for energy.",
    },
    "hemoglobin": {
        "panel": "Complete Blood Count",
        "unit": "g/dL",
        "low": 12.0,
        "high": 17.5,
        "crit_low": 7.0,
        "crit_high": 20.0,
        "plain_desc": "Hemoglobin is the protein in red blood cells that carries oxygen throughout your body.",
    },
    "wbc": {
        "panel": "Complete Blood Count",
        "unit": "K/uL",
        "low": 4.0,
        "high": 11.0,
        "crit_low": 2.0,
        "crit_high": 20.0,
        "plain_desc": "White blood cells (WBC) are your immune system's primary defense against infection.",
    },
    "sodium": {
        "panel": "Basic Metabolic Panel",
        "unit": "mmol/L",
        "low": 136.0,
        "high": 145.0,
        "crit_low": 120.0,
        "crit_high": 160.0,
        "plain_desc": "Sodium helps maintain fluid balance and normal nerve and muscle function.",
    },
    "lactate": {
        "panel": "Sepsis / Critical Care Panel",
        "unit": "mmol/L",
        "low": 0.5,
        "high": 2.0,
        "crit_low": None,
        "crit_high": 4.0,
        "plain_desc": "Lactate reflects how well oxygen is reaching your body's tissues.",
    },
    "hemoglobin a1c": {
        "panel": "Diabetes Monitoring",
        "unit": "%",
        "low": 4.0,
        "high": 5.6,
        "crit_low": None,
        "crit_high": 11.0,
        "plain_desc": "Hemoglobin A1c estimates your average blood sugar level over the past 2 to 3 months.",
    },
}


def extract_vitals(transcript: str) -> Dict[str, str]:
    """Extract spoken/written vital signs from consultation transcript."""
    vitals: Dict[str, str] = {}
    bp = re.search(r"(?:bp|blood pressure)\s*(?:is|of|:)?\s*(\d{2,3}\s*/\s*\d{2,3})", transcript, re.I)
    if bp:
        vitals["blood_pressure"] = bp.group(1).replace(" ", "") + " mmHg"
    hr = re.search(r"(?:hr|heart rate|pulse)\s*(?:is|of|:)?\s*(\d{2,3})", transcript, re.I)
    if hr:
        vitals["heart_rate"] = f"{hr.group(1)} bpm"
    temp = re.search(r"(?:temp|temperature)\s*(?:is|of|:)?\s*(\d{2,3}(?:\.\d)?)", transcript, re.I)
    if temp:
        vitals["temperature"] = f"{temp.group(1)} F"
    spo2 = re.search(r"(?:spo2|oxygen|o2 sat(?:uration)?)\s*(?:is|of|:)?\s*(\d{2,3})\s*%?", transcript, re.I)
    if spo2:
        vitals["spo2"] = f"{spo2.group(1)}%"
    rr = re.search(r"(?:rr|respiratory rate)\s*(?:is|of|:)?\s*(\d{1,2})", transcript, re.I)
    if rr:
        vitals["respiratory_rate"] = f"{rr.group(1)} /min"
    return vitals


def synthesize_soap_and_discharge(
    transcript: str,
    patient_name: str,
    encounter_type: str,
    department: str,
) -> Dict[str, Any]:
    """Convert raw consultation speech transcript into structured SOAP note & discharge summary."""
    vitals = extract_vitals(transcript)
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", transcript.strip()) if s.strip()]

    subj_lines: List[str] = []
    obj_lines: List[str] = []
    assess_lines: List[str] = []
    plan_lines: List[str] = []

    for sent in sentences:
        low = sent.lower()
        if any(
            kw in low
            for kw in [
                "prescribe",
                "start ",
                "continue ",
                "order ",
                "follow up",
                "follow-up",
                "return in",
                "recommend",
                "advise",
                "discharge",
                "take ",
                "plan",
                "refer",
            ]
        ):
            plan_lines.append(sent)
        elif any(
            kw in low
            for kw in [
                "assessment",
                "impression",
                "likely",
                "diagnos",
                "consistent with",
                "rule out",
                "suspected",
                "hypertension",
                "sprain",
                "angina",
                "asthma",
                "stable",
            ]
        ):
            assess_lines.append(sent)
        elif any(
            kw in low
            for kw in [
                "exam",
                "vitals",
                "bp ",
                "blood pressure",
                "heart rate",
                "lungs",
                "auscultation",
                "tenderness",
                "swelling",
                "spo2",
                "temp",
                "ecg",
                "ekg",
                "physical",
            ]
        ):
            obj_lines.append(sent)
        else:
            subj_lines.append(sent)

    vitals_str = (
        "Vitals: " + ", ".join(f"{k.replace('_', ' ').title()}: {v}" for k, v in vitals.items())
        if vitals
        else "Vitals: Recorded at intake."
    )

    soap_subjective = " ".join(subj_lines) if subj_lines else (
        f"{patient_name} presents to {department} for {encounter_type.replace('_', ' ')} evaluation."
    )
    soap_objective = (
        f"{vitals_str}. " + (" ".join(obj_lines) if obj_lines else "Alert, oriented x3, non-distressed.")
    )
    soap_assessment = " ".join(assess_lines) if assess_lines else (
        f"Clinical evaluation completed in {department}; monitor symptoms and review ordered diagnostics."
    )
    soap_plan = " ".join(plan_lines) if plan_lines else (
        "Continue current regimen, review lab/imaging results on portal, and follow up in 2 weeks or sooner if symptoms worsen."
    )

    discharge_summary = {
        "patient_name": patient_name,
        "department": department,
        "visit_summary": f"You were seen in {department} today. {soap_assessment}",
        "medication_and_care_plan": soap_plan,
        "warning_signs": (
            "Seek immediate emergency care or call 911 if you experience chest pain, "
            "shortness of breath, sudden weakness, high fever, or worsening symptoms."
        ),
        "follow_up": "Schedule a follow-up visit per your care plan or check CareFlow Patient Portal for updates.",
    }

    return {
        "vitals": vitals,
        "soap_subjective": soap_subjective,
        "soap_objective": soap_objective,
        "soap_assessment": soap_assessment,
        "soap_plan": soap_plan,
        "discharge_summary": discharge_summary,
    }


def evaluate_and_route_lab(
    test_name: str,
    value: float,
    unit: str | None = None,
    reference_low: float | None = None,
    reference_high: float | None = None,
) -> Tuple[str, float, float, str, str, str, bool]:
    """Evaluate lab value against normal & critical thresholds and determine routing + plain-language text."""
    key = test_name.strip().lower()
    spec = LAB_REFERENCE_CATALOG.get(key)

    resolved_panel = spec["panel"] if spec else "General Diagnostic Panel"
    resolved_unit = unit or (spec["unit"] if spec else "units")
    low = reference_low if reference_low is not None else (spec["low"] if spec else 0.0)
    high = reference_high if reference_high is not None else (spec["high"] if spec else 100.0)
    crit_low = spec["crit_low"] if spec else None
    crit_high = spec["crit_high"] if spec else None
    plain_desc = (
        spec["plain_desc"]
        if spec
        else f"{test_name} measures a key biomarker ordered by your care team."
    )

    is_critical = (crit_low is not None and value <= crit_low) or (
        crit_high is not None and value >= crit_high
    )
    is_abnormal = value < low or value > high

    if is_critical:
        severity = "critical"
        routing = "physician_alert_queue"
        portal_released = False
        summary = (
            f"CRITICAL VALUE ALERT: {test_name} is {value} {resolved_unit} "
            f"(normal {low}-{high} {resolved_unit}). Held from auto-portal release pending immediate physician review."
        )
    elif is_abnormal:
        severity = "abnormal"
        routing = "physician_alert_queue"
        portal_released = False
        direction = "above" if value > high else "below"
        summary = (
            f"Your {test_name} result ({value} {resolved_unit}) is slightly {direction} the typical range "
            f"({low}-{high} {resolved_unit}). {plain_desc} Your physician is reviewing this result before posting guidance."
        )
    else:
        severity = "normal"
        routing = "patient_portal"
        portal_released = True
        summary = (
            f"Good news: Your {test_name} result is {value} {resolved_unit}, which is within the healthy "
            f"reference range ({low}-{high} {resolved_unit}). {plain_desc}"
        )

    return severity, low, high, resolved_panel, routing, summary, portal_released
