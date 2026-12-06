# CareFlow OS — Hospital Workflow Automation System

A modular, full-stack hospital workflow automation platform built with **FastAPI**, **Next.js**, **PostgreSQL**, **RapidOCR**, and **n8n**.

## System Modules
1. **Module 1: Patient Intake & Registration** *(Implemented & Active)*
   - **Digital Pre-Check-In**: Mobile-first multi-step form for demographics, allergies, medications, medical history, and interactive HTML5 canvas consent signatures (`HIPAA`, `Treatment`, `Financial Responsibility`), synced directly into PostgreSQL EHR tables and formatted as an HL7 FHIR R4 Bundle.
   - **OCR ID & Insurance Card Scanning**: Real `rapidocr-onnxruntime` extraction pipeline for Photo IDs and Insurance Cards with per-field confidence scoring, inline verification, and direct EHR synchronization.
   - **Role-Based Data Authority (RBAC)**: 7 configurable hospital authority tiers (`patient` L10 -> `super_admin` L100) controlling field-level masking and workflow actions.
   - **n8n Workflow Automation**: Importable workflow in [`workflows/n8n/module1_patient_intake_workflow.json`](workflows/n8n/module1_patient_intake_workflow.json) with live outbound webhooks and FastAPI callback auditing.
2. **Module 2: Appointment & Staff Scheduling** *(Implemented & Active)*
   - **Automated Patient Reminders & Rescheduling**: Two-way SMS/WhatsApp reminders (`CONFIRM`, `CANCEL`, `RESCHEDULE`) with automatic waitlist backfilling when slots cancel.
   - **Dynamic Shift Rostering**: Rule-based doctor & nurse shift generator matching predicted patient volume, certifications, and weekly overtime caps, plus automated shift-swap eligibility validation and approval routing.
   - **n8n Workflow Automation**: Importable workflow in [`workflows/n8n/module2_appointment_scheduling_workflow.json`](workflows/n8n/module2_appointment_scheduling_workflow.json).
3. **Module 3: Revenue Cycle & Insurance Billing** *(Implemented & Active)*
   - **Real-Time Insurance Eligibility Verification**: X12 270/271-style verification + automated 48-hour pre-appointment sweep checking active coverage, copays, and deductibles.
   - **AI-Assisted Medical Coding & Claims Scrubbing**: Auto-suggests ICD-10-CM and CPT codes from clinical notes, flags missing modifiers (`-25`, `-95`, `-LT/-RT`), prior auth gaps, or inactive coverage, and supports 1-click auto-fix before claim submission.
   - **Prior Authorization Tracking**: Electronic 278 submission and payer portal status polling for imaging and procedures.
   - **n8n Workflow Automation**: Importable workflow in [`workflows/n8n/module3_revenue_cycle_workflow.json`](workflows/n8n/module3_revenue_cycle_workflow.json).
4. **Module 4: Clinical Documentation & Triage Support** *(Implemented & Active)*
   - **Ambient Clinical Scribing**: Speech-to-text consultation dictation (browser Web Speech API + transcript synthesis) drafting structured SOAP notes and patient discharge summaries for physician review and sign-off.
   - **Lab & Diagnostic Routing**: Flags critical lab values for immediate physician acknowledgment and auto-routes normal results directly to the patient portal with plain-language explanations.
   - **n8n Workflow Automation**: Importable workflow in [`workflows/n8n/module4_clinical_triage_workflow.json`](workflows/n8n/module4_clinical_triage_workflow.json).
5. **Module 5: Supply Chain, Pharmacy & Facility Operations** *(Planned)*
5. **Module 5: Supply Chain, Pharmacy & Facility Operations** *(Implemented & Active)*
   - **Automated Inventory Replenishment**: Barcode/RFID stock scanning that triggers Purchase Orders automatically when stock hits par levels.
   - **Discharge-to-Housekeeping Triggers**: Discharging a bed automatically creates an Environmental Services (EVS) sanitization task and updates live bed availability.
   - **Utility & Compliance Monitoring**: Automated cold-chain vaccine temperature, medical gas pressure, and wastewater effluent telemetry logging with regulatory excursion alerts.
   - **n8n Workflow Automation**: Importable workflow in [`workflows/n8n/module5_facility_operations_workflow.json`](workflows/n8n/module5_facility_operations_workflow.json).
6. **Unified Live Operations Dashboard** *(Implemented & Active at `/dashboard`)*
   - Auto-refreshing (5s) hospital command center consolidating real-time metrics, priority cross-module alerts, bed capacity bars, and n8n automation telemetry—dynamically scoped by each role's RBAC authority policy.

---

## Quick Start

### 1. Start PostgreSQL & n8n via Docker Compose
```powershell
docker compose up -d
```
- **PostgreSQL**: `localhost:5436` (database `hospital_ehr` + `n8n`)
- **n8n Studio**: `http://localhost:5678`

### 2. Start the FastAPI Backend (`http://localhost:8010`)
```powershell
cd backend
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8010
```
- Interactive API docs: `http://localhost:8010/docs`

### 3. Start the Next.js Frontend (`http://localhost:3000`)
```powershell
cd frontend
npm run dev
```
- **System Hub**: `http://localhost:3000`
- **Module 1 Intake Console & OCR**: `http://localhost:3000/intake`
- **Mobile Patient Pre-Check-In**: `http://localhost:3000/checkin?token=CHK-2048B`
- **Authority & RBAC Matrix**: `http://localhost:3000/authority`

### 4. Run Backend Tests
```powershell
cd backend
.\.venv\Scripts\pytest.exe -v
```
