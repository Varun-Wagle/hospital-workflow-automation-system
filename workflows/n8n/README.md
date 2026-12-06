# n8n Workflows — Module 1: Patient Intake & Registration

## Importing into n8n
1. Ensure Docker services are running (`docker compose up -d`).
2. Open n8n at `http://localhost:5678` and complete the initial owner setup.
3. Click **Add Workflow -> Import from File** and select `/home/node/.n8n-workflows/module1_patient_intake_workflow.json` (or `workflows/n8n/module1_patient_intake_workflow.json` from the repo).
4. Toggle the workflow **Active** so the production webhook `http://localhost:5678/webhook/patient-intake` begins receiving live events from FastAPI.

## Event Types Emitted by FastAPI
- `intake.invite_created`: Triggered when front desk generates a mobile pre-check-in link (`CHK-XXXXXX`).
- `intake.pre_checkin_submitted`: Triggered when a patient submits demographics, medical history, and signed consents; n8n evaluates allergy flags and calls back `/api/v1/intake/n8n/callback`.
- `intake.ocr_scanned`: Triggered when front desk scans a photo ID or insurance card via RapidOCR; routes low-confidence scans (`needs_manual_review: true`) for desk verification.
- `intake.ocr_verified` / `intake.status_checked_in`: Triggered when staff verify scanned data and finalize check-in.
