# CareFlow OS — Hospital Workflow Automation System

A modular, full-stack hospital workflow automation platform built with **FastAPI**, **Next.js**, **PostgreSQL**, **RapidOCR**, and **n8n**.

## System Modules

1. **Module 1: Patient Intake & Registration** *(Implemented & Active)*
   - **Digital Pre-Check-In**: Mobile-first multi-step form for demographics, allergies, medications, medical history, and interactive HTML5 canvas consent signatures (`HIPAA`, `Treatment`, `Financial Responsibility`), synced directly into PostgreSQL EHR tables and formatted as an HL7 FHIR R4 Bundle.
   - **OCR ID & Insurance Card Scanning**: Real `rapidocr-onnxruntime` extraction pipeline for Photo IDs and Insurance Cards with per-field confidence scoring, inline verification, and direct EHR synchronization.
   - **Role-Based Data Authority (RBAC)**: 7 configurable hospital authority tiers (`patient` L10 -> `super_admin` L100) controlling field-level masking and workflow actions.
   - **n8n Workflow Automation**: [`workflows/n8n/module1_patient_intake_workflow.json`](workflows/n8n/module1_patient_intake_workflow.json)

2. **Module 2: Appointment & Staff Scheduling** *(Implemented & Active)*
   - **Automated Patient Reminders & Rescheduling**: Two-way SMS/WhatsApp reminders (`CONFIRM`, `CANCEL`, `RESCHEDULE`) with automatic waitlist backfilling when slots cancel.
   - **Dynamic Shift Rostering**: Rule-based doctor & nurse shift generator matching predicted patient volume, certifications, and weekly overtime caps, plus automated shift-swap eligibility validation and approval routing.
   - **n8n Workflow Automation**: [`workflows/n8n/module2_appointment_scheduling_workflow.json`](workflows/n8n/module2_appointment_scheduling_workflow.json)

3. **Module 3: Revenue Cycle & Insurance Billing** *(Implemented & Active)*
   - **Real-Time Insurance Eligibility Verification**: X12 270/271-style verification + automated 48-hour pre-appointment sweep checking active coverage, copays, and deductibles.
   - **AI-Assisted Medical Coding & Claims Scrubbing**: Auto-suggests ICD-10-CM and CPT codes from clinical notes, flags missing modifiers (`-25`, `-95`, `-LT/-RT`), prior auth gaps, or inactive coverage, and supports 1-click auto-fix before claim submission.
   - **Prior Authorization Tracking**: Electronic 278 submission and payer portal status polling for imaging and procedures.
   - **n8n Workflow Automation**: [`workflows/n8n/module3_revenue_cycle_workflow.json`](workflows/n8n/module3_revenue_cycle_workflow.json)

4. **Module 4: Clinical Documentation & Triage Support** *(Implemented & Active)*
   - **Ambient Clinical Scribing**: Speech-to-text consultation dictation (browser Web Speech API + transcript synthesis) drafting structured SOAP notes and patient discharge summaries for physician review and sign-off.
   - **Lab & Diagnostic Routing**: Flags critical lab values for immediate physician acknowledgment and auto-routes normal results directly to the patient portal with plain-language explanations.
   - **n8n Workflow Automation**: [`workflows/n8n/module4_clinical_triage_workflow.json`](workflows/n8n/module4_clinical_triage_workflow.json)

5. **Module 5: Supply Chain, Pharmacy & Facility Operations** *(Implemented & Active)*
   - **Automated Inventory Replenishment**: Barcode/RFID stock scanning that triggers Purchase Orders automatically when stock hits par levels.
   - **Discharge-to-Housekeeping Triggers**: Discharging a bed automatically creates an Environmental Services (EVS) sanitization task and updates live bed availability.
   - **Utility & Compliance Monitoring**: Automated cold-chain vaccine temperature, medical gas pressure, and wastewater effluent telemetry logging with regulatory excursion alerts.
   - **n8n Workflow Automation**: [`workflows/n8n/module5_facility_operations_workflow.json`](workflows/n8n/module5_facility_operations_workflow.json)

6. **Unified Live Operations Dashboard** *(Implemented & Active at `/dashboard`)*
   - Auto-refreshing (5s) hospital command center consolidating real-time metrics, priority cross-module alerts, bed capacity bars, and n8n automation telemetry—dynamically scoped by each role's RBAC authority policy.

---

## Quick Start (Windows `.bat` Launchers)

Double-click or run any of the batch scripts in the repository root:

| Script | Purpose |
| :--- | :--- |
| [`start-docker-infra.bat`](start-docker-infra.bat) | Starts **PostgreSQL** (`127.0.0.1:5436`) and **n8n** (`http://localhost:5678`) via Docker Compose |
| [`start-backend.bat`](start-backend.bat) | Creates `backend\.venv` if needed, installs dependencies, and starts **FastAPI** (`http://127.0.0.1:8010`) |
| [`start-frontend.bat`](start-frontend.bat) | Installs npm packages if needed, clears stale build cache, and starts **Next.js** (`http://localhost:3000`) |
| [`run-backend-tests.bat`](run-backend-tests.bat) | Runs the full backend integration test suite (`pytest -v`) |
| [`start-all.bat`](start-all.bat) | Starts Docker Compose and opens both Backend and Frontend windows in one click |

### Manual CLI Commands

1. **PostgreSQL & n8n**: `docker compose up -d`
2. **Backend**: `cd backend && .\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8010` (Swagger Docs: `http://127.0.0.1:8010/docs`)
3. **Frontend**: `cd frontend && npm run dev`
4. **Tests**: `cd backend && .\.venv\Scripts\pytest.exe -v`

### Key Application URLs
- **Live Operations Dashboard**: `http://localhost:3000/dashboard`
- **System Hub**: `http://localhost:3000`
- **Module 1 Intake & OCR Console**: `http://localhost:3000/intake` (Mobile Pre-Check-In: `http://localhost:3000/checkin?token=CHK-2048B`)
- **Module 2 Scheduling & Rostering**: `http://localhost:3000/scheduling`
- **Module 3 Revenue Cycle & Billing**: `http://localhost:3000/billing`
- **Module 4 Clinical & Lab Triage**: `http://localhost:3000/clinical`
- **Module 5 Facility Operations**: `http://localhost:3000/operations`
- **Authority & RBAC Matrix**: `http://localhost:3000/authority`
- **n8n Studio**: `http://localhost:5678`

---

## GitHub Releases & Packages Deployment

Tagging a release (e.g. `v1.0.0`) triggers [`.github/workflows/ci-release.yml`](.github/workflows/ci-release.yml) to:
1. Run all backend `pytest` integration tests against PostgreSQL and build the Next.js production bundle.
2. Publish container images to **GitHub Container Registry (GHCR)**:
   - `ghcr.io/varun-wagle/hospital-workflow-backend:latest`
   - `ghcr.io/varun-wagle/hospital-workflow-frontend:latest`
3. Attach `careflow-os-<tag>-bundle.zip` (containing `.bat` scripts, Compose files, SQL init, and n8n workflows) to the **GitHub Release**.

To run directly from published GitHub Packages:
```powershell
docker compose -f docker-compose.ghcr.yml up -d
```

---

## Connecting to Existing / Already Available EHRs

CareFlow OS is designed as an automation and orchestration layer that integrates cleanly with existing hospital EHRs (**Epic**, **Oracle Health / Cerner**, **Athenahealth**, **eClinicalWorks**, **OpenMRS**, or any **HL7 FHIR R4 / HL7 v2** server).

### Option A: HL7 FHIR R4 REST Integration (Recommended)
CareFlow OS already maps patient intake, allergies, coverage, and signed consents into a standard **HL7 FHIR R4 Transaction Bundle** inside [`backend/app/services/ehr_sync.py`](backend/app/services/ehr_sync.py) (`build_fhir_r4_bundle` and `sync_patient_to_ehr`) and persists it on `patients.ehr_fhir_bundle`.

1. **Direct Backend Sync (`ehr_sync.py`)**:
   - Configure your EHR's FHIR R4 base URL and SMART-on-FHIR / OAuth2 client credentials (e.g., `EHR_FHIR_BASE_URL=https://fhir.yourhospital.org/r4`, `EHR_CLIENT_ID`, `EHR_CLIENT_SECRET`).
   - In `sync_patient_to_ehr`, obtain an OAuth2 `access_token` (`system/*.write` scope) and `POST` the generated `ehr_fhir_bundle` to `{EHR_FHIR_BASE_URL}/` (or individual `/Patient`, `/Coverage`, `/AllergyIntolerance`, `/Consent` endpoints).
   - Save the returned remote FHIR resource ID into `patient.ehr_external_id`.
2. **No-Code Sync via n8n (Zero Backend Code Changes)**:
   - In [`workflows/n8n/module1_patient_intake_workflow.json`](workflows/n8n/module1_patient_intake_workflow.json), add an **HTTP Request** node after `Evaluate Clinical & EHR Payload`:
     - Fetch the patient's FHIR bundle from `GET http://host.docker.internal:8010/api/v1/patients/{patient_id}` (using an authenticated service JWT).
     - `POST` the bundle to your EHR's FHIR R4 endpoint with OAuth2 Bearer authentication.
     - Pass the EHR's assigned patient ID back to `POST http://host.docker.internal:8010/api/v1/intake/n8n/callback` in `ehr_external_id` to mark the record synced in CareFlow OS.

### Option B: HL7 v2 (ADT / ORU / SIU) & Legacy Interface Engines (Mirth / Rhapsody)
If your facility uses an HL7 v2 interface engine (**NextGen Connect / Mirth**, **Rhapsody**, **Cloverleaf**):
- **Patient Registration (`ADT^A04` / `ADT^A08`)**: Have n8n send JSON intake events to Mirth Connect's HTTP Listener, which transforms them into `ADT^A04` messages to your legacy EHR.
- **Appointments (`SIU^S12` / `SIU^S15`)**: Subscribe Mirth to CareFlow Module 2 webhooks (`/webhook/appointment-scheduling`) or push EHR appointment updates into `POST /api/v1/scheduling/appointments`.
- **Lab Results (`ORU^R01`)**: Configure Mirth/LIS to forward parsed lab observations directly to `POST /api/v1/clinical/labs/ingest` so CareFlow automatically routes critical results to the Physician Alert Queue and normal results to the Patient Portal.
- **Bed Discharge (`ADT^A03`)**: Point your EHR's discharge webhook/Mirth channel at `POST /api/v1/operations/beds/{bed_id}/discharge` to trigger Environmental Services housekeeping automatically the instant a nurse discharges a patient in the primary EHR.

### Option C: Clinical Notes & Billing Sync
- **Signed SOAP Notes (`DocumentReference`)**: When a physician signs off a note in Module 4 (`POST /api/v1/clinical/notes/{note_id}/sign`), n8n receives `clinical.note_signed` and can push the SOAP note + discharge summary as a FHIR `DocumentReference` or `DiagnosticReport` to your EHR chart.
- **Claims & Prior Auth (`X12 837 / 270 / 278`)**: Module 3 emits `billing.claim_submitted`, `billing.eligibility_verified`, and `billing.prior_auth_submitted` to n8n for forwarding to clearinghouses (**Availity**, **Change Healthcare**, **Waystar**) or your EHR's RCM module.

### Production EHR Security Checklist
- Replace development secrets (`JWT_SECRET_KEY`, `N8N_WEBHOOK_SECRET`, PostgreSQL credentials) in `.env` and enable TLS (`https://`) behind a reverse proxy.
- Map hospital SSO / OIDC (Okta, Azure AD, SMART on FHIR) roles to CareFlow's 7 RBAC authority roles in `/authority`.
- Enable PostgreSQL encryption at rest and audit log retention in compliance with HIPAA / local healthcare regulations.
