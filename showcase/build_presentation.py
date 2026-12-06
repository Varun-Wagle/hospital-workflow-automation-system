from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt


SHOWCASE_DIR = Path(__file__).resolve().parent
SCREENSHOT_DIR = SHOWCASE_DIR / "screenshots"
OUT_PPTX = SHOWCASE_DIR / "CareFlow_OS_Presentation.pptx"

# Brand Colors
NAVY = RGBColor(15, 23, 42)        # #0F172A
TEAL = RGBColor(13, 148, 136)      # #0D9488
CYAN = RGBColor(8, 145, 178)       # #0891B2
SLATE = RGBColor(71, 85, 105)      # #475569
LIGHT_BG = RGBColor(248, 250, 252) # #F8FAFC
WHITE = RGBColor(255, 255, 255)
BORDER = RGBColor(203, 213, 225)
AMBER = RGBColor(217, 119, 6)
ROSE = RGBColor(225, 29, 72)


def add_header(slide, title: str, subtitle: str, badge: str) -> None:
    # Top accent bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.12))
    bar.fill.solid()
    bar.fill.fore_color.rgb = TEAL
    bar.line.fill.background()

    # Badge pill
    pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.6), Inches(0.32), Inches(2.5), Inches(0.34))
    pill.fill.solid()
    pill.fill.fore_color.rgb = RGBColor(204, 251, 241)
    pill.line.fill.background()
    tf_p = pill.text_frame
    tf_p.word_wrap = False
    p = tf_p.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = badge.upper()
    r.font.size = Pt(10)
    r.font.bold = True
    r.font.color.rgb = RGBColor(17, 94, 89)

    # Title
    tb = slide.shapes.add_textbox(Inches(0.6), Inches(0.72), Inches(12.1), Inches(0.55))
    tf = tb.text_frame
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = title
    r.font.size = Pt(26)
    r.font.bold = True
    r.font.color.rgb = NAVY

    # Subtitle
    sb = slide.shapes.add_textbox(Inches(0.6), Inches(1.22), Inches(12.1), Inches(0.38))
    tf2 = sb.text_frame
    p2 = tf2.paragraphs[0]
    r2 = p2.add_run()
    r2.text = subtitle
    r2.font.size = Pt(13)
    r2.font.color.rgb = SLATE


def add_footer(slide, page_num: int) -> None:
    tb = slide.shapes.add_textbox(Inches(0.6), Inches(7.08), Inches(12.1), Inches(0.3))
    tf = tb.text_frame
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.RIGHT
    r = p.add_run()
    r.text = f"CareFlow OS · Hospital Workflow Automation System   |   Slide {page_num}"
    r.font.size = Pt(9.5)
    r.font.color.rgb = RGBColor(148, 163, 184)


def add_bullets_box(slide, left: float, top: float, width: float, height: float, heading: str, bullets: list[str]) -> None:
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    card.fill.solid()
    card.fill.fore_color.rgb = WHITE
    card.line.color.rgb = BORDER
    card.line.width = Pt(1)

    tb = slide.shapes.add_textbox(Inches(left + 0.22), Inches(top + 0.18), Inches(width - 0.44), Inches(height - 0.36))
    tf = tb.text_frame
    tf.word_wrap = True

    p0 = tf.paragraphs[0]
    r0 = p0.add_run()
    r0.text = heading
    r0.font.size = Pt(14)
    r0.font.bold = True
    r0.font.color.rgb = NAVY

    for b in bullets:
        p = tf.add_paragraph()
        p.space_before = Pt(8)
        r = p.add_run()
        r.text = f"•  {b}"
        r.font.size = Pt(12)
        r.font.color.rgb = SLATE


def add_screenshot_slide(
    prs: Presentation,
    page_num: int,
    badge: str,
    title: str,
    subtitle: str,
    heading: str,
    bullets: list[str],
    screenshot_name: str,
) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = LIGHT_BG

    add_header(slide, title, subtitle, badge)
    add_bullets_box(slide, 0.6, 1.75, 4.15, 5.1, heading, bullets)

    img_path = SCREENSHOT_DIR / screenshot_name
    frame = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(4.95), Inches(1.75), Inches(7.78), Inches(5.1))
    frame.fill.solid()
    frame.fill.fore_color.rgb = WHITE
    frame.line.color.rgb = BORDER
    frame.line.width = Pt(1.2)

    if img_path.exists():
        slide.shapes.add_picture(str(img_path), Inches(5.05), Inches(1.85), width=Inches(7.58))

    add_footer(slide, page_num)


def build_deck() -> None:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    # Slide 1: Cover Slide
    s1 = prs.slides.add_slide(prs.slide_layouts[6])
    bg1 = s1.background.fill
    bg1.solid()
    bg1.fore_color.rgb = NAVY

    accent = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.28), Inches(7.5))
    accent.fill.solid()
    accent.fill.fore_color.rgb = TEAL
    accent.line.fill.background()

    tb = s1.shapes.add_textbox(Inches(1.0), Inches(1.45), Inches(11.2), Inches(3.2))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = "CAREFLOW OS"
    r.font.size = Pt(16)
    r.font.bold = True
    r.font.color.rgb = RGBColor(94, 234, 212)

    p2 = tf.add_paragraph()
    p2.space_before = Pt(10)
    r2 = p2.add_run()
    r2.text = "Hospital Workflow Automation System"
    r2.font.size = Pt(44)
    r2.font.bold = True
    r2.font.color.rgb = WHITE

    p3 = tf.add_paragraph()
    p3.space_before = Pt(14)
    r3 = p3.add_run()
    r3.text = (
        "End-to-End Automation Across Patient Intake, Scheduling & Rostering, Revenue Cycle, "
        "Clinical Scribing & Lab Triage, and Supply Chain / Facility Operations — "
        "Unified with Role-Based Data Authority."
    )
    r3.font.size = Pt(17)
    r3.font.color.rgb = RGBColor(203, 213, 225)

    # Tech stack pills at bottom of cover
    stack_items = [
        ("Backend", "Python 3.14 · FastAPI"),
        ("Frontend", "Next.js 15 · React 19"),
        ("Orchestration", "n8n Workflows (5x)"),
        ("Database & OCR", "PostgreSQL 16 · RapidOCR"),
    ]
    for idx, (k, v) in enumerate(stack_items):
        left = 1.0 + idx * 2.95
        box = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(5.35), Inches(2.75), Inches(1.0))
        box.fill.solid()
        box.fill.fore_color.rgb = RGBColor(30, 41, 59)
        box.line.color.rgb = RGBColor(51, 65, 85)
        btf = box.text_frame
        bp1 = btf.paragraphs[0]
        br1 = bp1.add_run()
        br1.text = k.upper()
        br1.font.size = Pt(10)
        br1.font.bold = True
        br1.font.color.rgb = RGBColor(94, 234, 212)
        bp2 = btf.add_paragraph()
        bp2.space_before = Pt(4)
        br2 = bp2.add_run()
        br2.text = v
        br2.font.size = Pt(13)
        br2.font.bold = True
        br2.font.color.rgb = WHITE

    # Slide 2: Executive Overview & Architecture
    s2 = prs.slides.add_slide(prs.slide_layouts[6])
    s2.background.fill.solid()
    s2.background.fill.fore_color.rgb = LIGHT_BG
    add_header(
        s2,
        "Platform Architecture & 5-Module Suite",
        "Modular full-stack hospital automation backed by PostgreSQL, FastAPI, Next.js, and n8n webhooks",
        "Architecture",
    )

    cards = [
        ("01", "Patient Intake & Registration", "Mobile pre-check-in, canvas consents, RapidOCR ID/insurance scan, FHIR R4 sync."),
        ("02", "Appointment & Staff Scheduling", "Two-way SMS/WhatsApp reminders, auto waitlist backfill, rule-based shift rostering."),
        ("03", "Revenue Cycle & Billing", "48h X12 270/271 eligibility sweep, AI ICD-10/CPT coding scrub, 278 prior auth polling."),
        ("04", "Clinical Docs & Triage", "Ambient speech-to-text SOAP + discharge notes, critical lab alerts vs. portal routing."),
        ("05", "Supply Chain & Facility Ops", "RFID par-level PO triggers, discharge-to-EVS bed board, cold-chain/gas compliance."),
        ("06", "Live Dashboard & RBAC", "5s auto-refresh command center + 7 configurable authority tiers (Lvl 10–100)."),
    ]
    for idx, (num, title, desc) in enumerate(cards):
        col = idx % 3
        row = idx // 3
        left = 0.6 + col * 4.12
        top = 1.85 + row * 2.55
        c = s2.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(3.88), Inches(2.25))
        c.fill.solid()
        c.fill.fore_color.rgb = WHITE
        c.line.color.rgb = BORDER
        ct = s2.shapes.add_textbox(Inches(left + 0.22), Inches(top + 0.2), Inches(3.44), Inches(1.85))
        ctf = ct.text_frame
        ctf.word_wrap = True
        cp0 = ctf.paragraphs[0]
        cr0 = cp0.add_run()
        cr0.text = f"MODULE {num}" if int(num) <= 5 else "COMMAND CENTER"
        cr0.font.size = Pt(10)
        cr0.font.bold = True
        cr0.font.color.rgb = TEAL
        cp1 = ctf.add_paragraph()
        cp1.space_before = Pt(4)
        cr1 = cp1.add_run()
        cr1.text = title
        cr1.font.size = Pt(15)
        cr1.font.bold = True
        cr1.font.color.rgb = NAVY
        cp2 = ctf.add_paragraph()
        cp2.space_before = Pt(8)
        cr2 = cp2.add_run()
        cr2.text = desc
        cr2.font.size = Pt(11.5)
        cr2.font.color.rgb = SLATE
    add_footer(s2, 2)

    # Slide 3: System Hub Screenshot
    add_screenshot_slide(
        prs,
        3,
        "System Hub",
        "CareFlow OS — Unified Entry Point",
        "Single-click navigation across all 5 modules, Live Dashboard, RBAC Matrix, and n8n Studio",
        "Hub Highlights",
        [
            "Instant role/persona switcher in the persistent top navigation bar.",
            "Direct launch cards for all 5 operational modules and Mobile Pre-Check-In.",
            "Prominent launch CTA for the real-time Unified Live Operations Dashboard.",
            "Seamless link to n8n Workflow Studio running in Docker on port 5678.",
        ],
        "01_system_hub.png",
    )

    # Slide 4: Module 1 — Intake & OCR
    add_screenshot_slide(
        prs,
        4,
        "Module 1",
        "Patient Intake, Mobile Pre-Check-In & RapidOCR",
        "Eliminates paper clipboards and manual front-desk keystroke errors",
        "Key Capabilities",
        [
            "4-step mobile pre-check-in with HTML5 canvas signature capture (HIPAA, Treatment, Financial).",
            "Real RapidOCR extraction on Driver's Licenses & Insurance Cards with per-field confidence scores.",
            "Generates valid HL7 FHIR R4 transaction bundles (Patient, Coverage, AllergyIntolerance, Consent).",
            "Front-desk roles see demographics & insurance while clinical allergies remain masked by RBAC.",
        ],
        "04_module1_intake_ocr.png",
    )

    # Slide 5: Module 1 — Mobile Pre-Check-In
    add_screenshot_slide(
        prs,
        5,
        "Module 1 · Patient Portal",
        "Mobile-First Digital Pre-Check-In",
        "Patients complete demographics, medical history, and digital signatures before arrival",
        "Patient Experience",
        [
            "Token-based lookup (e.g. CHK-2048B) pre-fills scheduled department and clinician.",
            "Captures allergies, medications, chronic conditions, pain level, and emergency contacts.",
            "Timestamped PNG signature pad persists audit-ready consent records to PostgreSQL.",
            "Fires n8n webhook (intake.pre_checkin_submitted) for automated confirmations & EHR sync.",
        ],
        "05_module1_mobile_checkin.png",
    )

    # Slide 6: Module 2 — Two-Way Reminders & Rostering
    add_screenshot_slide(
        prs,
        6,
        "Module 2",
        "Automated Two-Way Reminders & Dynamic Shift Rostering",
        "Reduces no-shows with waitlist backfill and prevents clinician overtime burnout",
        "Automation Flows",
        [
            "Two-way SMS/WhatsApp reminders parse CONFIRM, CANCEL, and RESCHEDULE intents.",
            "Cancellations automatically backfill the freed slot from the highest-urgency waitlist patient.",
            "Rule-based roster engine schedules MDs & RNs by predicted patient volume and certifications.",
            "Enforces weekly hour caps (max_weekly_hours) and validates shift-swap eligibility.",
        ],
        "07_module2_shift_rostering.png",
    )

    # Slide 7: Module 3 — Revenue Cycle & Claims Scrubbing
    add_screenshot_slide(
        prs,
        7,
        "Module 3",
        "Revenue Cycle, AI Coding & Claims Scrubbing",
        "Catches modifier, prior-auth, and coverage errors before insurer submission",
        "Billing Automation",
        [
            "Automated 48-hour pre-visit X12 270/271 eligibility sweep for copays & deductibles.",
            "AI coding assistant suggests ICD-10-CM and CPT codes directly from clinical encounter notes.",
            "Claims scrubber flags missing Modifier -25, -95, laterality (-LT/-RT), and Prior Auth gaps.",
            "Electronic 278 Prior Authorization tracker polls payer portals (submitted -> approved).",
        ],
        "08_module3_billing_scrubber.png",
    )

    # Slide 8: Module 4 — Ambient Clinical Scribing & SOAP
    add_screenshot_slide(
        prs,
        8,
        "Module 4",
        "Ambient Clinical Scribing & Physician Sign-Off",
        "Drafts structured SOAP notes and plain-language discharge summaries from consultations",
        "Clinical Workflow",
        [
            "Live browser Web Speech API microphone dictation or consultation transcript ingestion.",
            "Automatically extracts vitals (BP, HR, Temp, SpO2, RR) into structured Objective notes.",
            "Generates patient-friendly discharge instructions alongside SOAP sections.",
            "Strict RBAC: Nurses can draft/review, but only Attending Physicians / CMIO can sign & lock.",
        ],
        "09_module4_clinical_soap.png",
    )

    # Slide 9: Module 4 — Lab & Diagnostic Routing
    add_screenshot_slide(
        prs,
        9,
        "Module 4 · Lab Triage",
        "Automated Critical vs. Normal Lab Routing",
        "Immediate physician paging for panic values; plain-language portal release for normal results",
        "Safety & Patient Clarity",
        [
            "Normal results (e.g., Glucose 96 mg/dL) auto-release to Patient Portal with plain-language summary.",
            "Critical values (e.g., Troponin I 0.42 ng/mL, Potassium 6.7 mmol/L) trigger immediate alerts.",
            "Critical & abnormal labs stay held from patient view until clinician acknowledgment.",
            "High-priority n8n webhook dispatches alerts and logs clinical action notes.",
        ],
        "10_module4_lab_routing.png",
    )

    # Slide 10: Module 5 — Supply Chain, Beds & Compliance
    add_screenshot_slide(
        prs,
        10,
        "Module 5",
        "Supply Chain, Discharge-to-EVS & Compliance Monitoring",
        "Connects clinical bed discharges, RFID supply par levels, and regulatory telemetry",
        "Facility Operations",
        [
            "RFID/barcode scans adjust stock and auto-generate vendor Purchase Orders at par level.",
            "Nurse bed discharge immediately creates an EVS sanitization task and updates bed availability.",
            "EVS completion returns the bed to Available status in real time across the hospital.",
            "Continuous cold-chain (2–8 °C), medical O2 (50–55 PSI), and effluent pH excursion alerts.",
        ],
        "11_module5_operations_beds.png",
    )

    # Slide 11: Live Operations Dashboard & RBAC Masking
    s11 = prs.slides.add_slide(prs.slide_layouts[6])
    s11.background.fill.solid()
    s11.background.fill.fore_color.rgb = LIGHT_BG
    add_header(
        s11,
        "Unified Live Operations Dashboard & Role Authority",
        "5-second auto-refreshing command center dynamically filtered by each role's authority tier",
        "Live Dashboard & RBAC",
    )
    add_bullets_box(
        s11,
        0.6,
        1.75,
        4.15,
        5.1,
        "Authority-Aware Visibility",
        [
            "7 hospital tiers from Patient (Lvl 10) up to CMIO / Super Admin (Lvl 100).",
            "Top image: CMIO view unlocks all 5 modules, priority alerts, bed bar, and n8n stream.",
            "Bottom image: Front Desk view masks Clinical SOAP/Labs, Claims, and Audit logs.",
            "Admins can toggle any permission live in PostgreSQL at /authority.",
        ],
    )
    img_admin = SCREENSHOT_DIR / "02_live_dashboard_super_admin.png"
    img_fd = SCREENSHOT_DIR / "03_live_dashboard_front_desk_masked.png"
    if img_admin.exists():
        s11.shapes.add_picture(str(img_admin), Inches(5.05), Inches(1.75), width=Inches(7.55))
    if img_fd.exists():
        # Overlap/side-stack bottom preview neatly
        lbl = s11.shapes.add_textbox(Inches(5.05), Inches(4.42), Inches(7.55), Inches(0.28))
        lp = lbl.text_frame.paragraphs[0]
        lr = lp.add_run()
        lr.text = "Front Desk Registrar View (Restricted Modules Automatically Locked):"
        lr.font.size = Pt(10.5)
        lr.font.bold = True
        lr.font.color.rgb = AMBER
        # Crop-like smaller placement below
        s11.shapes.add_picture(str(img_fd), Inches(5.05), Inches(4.70), width=Inches(4.35))

    # Add Authority Matrix mini-card next to Front Desk preview
    img_rbac = SCREENSHOT_DIR / "12_authority_rbac_matrix.png"
    if img_rbac.exists():
        s11.shapes.add_picture(str(img_rbac), Inches(9.55), Inches(4.70), width=Inches(3.18))
    add_footer(s11, 11)

    # Slide 12: EHR Integration & Deployment Readiness
    s12 = prs.slides.add_slide(prs.slide_layouts[6])
    s12.background.fill.solid()
    s12.background.fill.fore_color.rgb = LIGHT_BG
    add_header(
        s12,
        "Connecting to Existing EHRs & Production Deployment",
        "Standards-based HL7 FHIR R4, HL7 v2 / Mirth bridging, Windows .bat launchers, and GHCR containers",
        "Integration & DevOps",
    )
    add_bullets_box(
        s12,
        0.6,
        1.8,
        5.9,
        4.95,
        "Connecting Existing Hospital EHRs",
        [
            "HL7 FHIR R4 Bundles: CareFlow generates Patient, Coverage, AllergyIntolerance, and Consent bundles ready for Epic, Cerner/Oracle Health, or OpenMRS.",
            "No-Code n8n Bridge: Add an HTTP Request node with SMART-on-FHIR OAuth2 Bearer auth and callback /api/v1/intake/n8n/callback with ehr_external_id.",
            "HL7 v2 Interface Engines (Mirth / Rhapsody): Map ORU^R01 labs -> /clinical/labs/ingest and ADT^A03 discharges -> /operations/beds/{id}/discharge.",
            "11/11 automated pytest integration tests pass across all 5 modules + Dashboard.",
        ],
    )
    add_bullets_box(
        s12,
        6.75,
        1.8,
        5.98,
        4.95,
        "Turnkey Launch & GitHub Releases / Packages",
        [
            "Windows One-Click Launchers: start-all.bat, start-docker-infra.bat, start-backend.bat, start-frontend.bat, run-backend-tests.bat.",
            "GitHub Container Registry (GHCR): CI/CD builds & publishes backend and frontend Docker images on release tags (docker-compose.ghcr.yml).",
            "GitHub Releases: Automated release bundle ZIP containing compose files, SQL init, .bat launchers, and all 5 n8n workflow JSONs.",
            "Repository: github.com/Varun-Wagle/hospital-workflow-automation-system",
        ],
    )
    add_footer(s12, 12)

    prs.save(str(OUT_PPTX))
    print(f"[pptx] Saved {OUT_PPTX}")


if __name__ == "__main__":
    build_deck()
