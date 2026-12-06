import type {
  Appointment,
  AuthSession,
  ClinicalNote,
  CPTCodeItem,
  EligibilityVerification,
  HospitalBed,
  HousekeepingTask,
  ICD10CodeItem,
  IntakeSessionDetail,
  IntakeSessionSummary,
  InventoryItem,
  LabResult,
  LiveDashboardSnapshot,
  MedicalClaim,
  OCRScanRecord,
  PriorAuthorization,
  PurchaseOrder,
  RolePolicy,
  ShiftSwapRequest,
  StaffMember,
  StaffShift,
  UtilityComplianceLog,
  VolumeForecast,
  WaitlistEntry,
  WorkflowEvent,
} from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8010";
const TOKEN_STORAGE_KEY = "hospital_workflow_jwt";

export function getStoredToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_STORAGE_KEY);
}

export function setStoredToken(token: string | null): void {
  if (typeof window === "undefined") return;
  if (token) {
    window.localStorage.setItem(TOKEN_STORAGE_KEY, token);
  } else {
    window.localStorage.removeItem(TOKEN_STORAGE_KEY);
  }
}

async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(init.headers);
  if (token && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (!(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers,
  });

  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const errBody = await res.json();
      detail = errBody.detail || JSON.stringify(errBody);
    } catch {
      // ignore non-json error bodies
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  apiBase: API_BASE,

  async switchDemoRole(role: string): Promise<AuthSession> {
    const data = await apiFetch<AuthSession>("/api/v1/auth/demo-switch", {
      method: "POST",
      body: JSON.stringify({ role }),
    });
    setStoredToken(data.access_token);
    return data;
  },

  async login(email: string, password: string): Promise<AuthSession> {
    const data = await apiFetch<AuthSession>("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    setStoredToken(data.access_token);
    return data;
  },

  async getMe(): Promise<AuthSession> {
    return apiFetch<AuthSession>("/api/v1/auth/me");
  },

  async listPolicies(): Promise<RolePolicy[]> {
    return apiFetch<RolePolicy[]>("/api/v1/auth/policies");
  },

  async updatePolicy(role: string, patch: Partial<RolePolicy>): Promise<RolePolicy> {
    return apiFetch<RolePolicy>(`/api/v1/auth/policies/${role}`, {
      method: "PATCH",
      body: JSON.stringify(patch),
    });
  },

  async listIntakeSessions(statusFilter?: string): Promise<IntakeSessionSummary[]> {
    const query = statusFilter ? `?status_filter=${encodeURIComponent(statusFilter)}` : "";
    return apiFetch<IntakeSessionSummary[]>(`/api/v1/intake/sessions${query}`);
  },

  async getIntakeSessionDetail(sessionId: string): Promise<IntakeSessionDetail> {
    return apiFetch<IntakeSessionDetail>(`/api/v1/intake/sessions/${sessionId}`);
  },

  async createIntakeInvite(payload: {
    patient_name_hint: string;
    patient_phone_hint: string;
    patient_email_hint?: string;
    department: string;
    visit_type: string;
    assigned_clinician?: string;
  }): Promise<IntakeSessionSummary> {
    return apiFetch<IntakeSessionSummary>("/api/v1/intake/invites", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async updateIntakeStatus(
    sessionId: string,
    status: string,
    notes?: string
  ): Promise<IntakeSessionSummary> {
    return apiFetch<IntakeSessionSummary>(`/api/v1/intake/sessions/${sessionId}/status`, {
      method: "PATCH",
      body: JSON.stringify({ status, notes }),
    });
  },

  async lookupPreCheckInInvite(token: string) {
    return apiFetch<{
      invite_token: string;
      patient_name_hint: string;
      patient_phone_hint: string;
      patient_email_hint?: string | null;
      department: string;
      visit_type: string;
      assigned_clinician?: string | null;
      status: string;
    }>(`/api/v1/intake/pre-checkin/${encodeURIComponent(token)}`);
  },

  async submitPreCheckIn(payload: Record<string, unknown>) {
    return apiFetch<{
      intake_session_id: string;
      invite_token: string;
      patient_id: string;
      mrn: string;
      status: string;
      ehr_sync_status: string;
      ehr_external_id?: string | null;
      submitted_at: string;
    }>("/api/v1/intake/pre-checkin/submit", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async scanOcrDocument(params: {
    file: File;
    documentType: string;
    intakeSessionId?: string;
    patientId?: string;
  }): Promise<OCRScanRecord> {
    const formData = new FormData();
    formData.append("document_type", params.documentType);
    if (params.intakeSessionId) {
      formData.append("intake_session_id", params.intakeSessionId);
    }
    if (params.patientId) {
      formData.append("patient_id", params.patientId);
    }
    formData.append("file", params.file);

    return apiFetch<OCRScanRecord>("/api/v1/intake/ocr/scan", {
      method: "POST",
      body: formData,
    });
  },

  async fetchSampleCardFile(documentType: string): Promise<File> {
    const res = await fetch(`${API_BASE}/api/v1/intake/ocr/sample/${documentType}`);
    if (!res.ok) {
      throw new Error(`Failed to fetch sample ${documentType} image`);
    }
    const blob = await res.blob();
    return new File([blob], `sample_${documentType}.png`, { type: "image/png" });
  },

  async verifyOcrScan(
    scanId: string,
    payload: {
      verified_fields: Record<string, string>;
      apply_to_patient: boolean;
      intake_session_id?: string;
      patient_id?: string;
    }
  ): Promise<OCRScanRecord> {
    return apiFetch<OCRScanRecord>(`/api/v1/intake/ocr/${scanId}/verify`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async listWorkflowEvents(limit = 30): Promise<WorkflowEvent[]> {
    return apiFetch<WorkflowEvent[]>(`/api/v1/intake/workflow-events?limit=${limit}`);
  },

  // Module 2: Appointment & Staff Scheduling
  async listAppointments(department?: string): Promise<Appointment[]> {
    const q = department ? `?department=${encodeURIComponent(department)}` : "";
    return apiFetch<Appointment[]>(`/api/v1/scheduling/appointments${q}`);
  },

  async createAppointment(payload: {
    patient_name: string;
    patient_phone: string;
    patient_email?: string;
    department: string;
    clinician_name: string;
    visit_type: string;
    scheduled_start: string;
    scheduled_end: string;
    reminder_channel: "sms" | "whatsapp";
  }): Promise<Appointment> {
    return apiFetch<Appointment>("/api/v1/scheduling/appointments", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async sendReminder(appointmentId: string, channel: "sms" | "whatsapp"): Promise<Appointment> {
    return apiFetch<Appointment>(`/api/v1/scheduling/appointments/${appointmentId}/send-reminder`, {
      method: "POST",
      body: JSON.stringify({ channel }),
    });
  },

  async sendInboundReply(payload: {
    appointment_id: string;
    channel: "sms" | "whatsapp";
    message_body: string;
  }): Promise<{
    appointment: Appointment;
    parsed_intent: string;
    reply_message: string;
    backfilled_appointment?: Appointment | null;
  }> {
    return apiFetch("/api/v1/scheduling/appointments/inbound-reply", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async listWaitlist(): Promise<WaitlistEntry[]> {
    return apiFetch<WaitlistEntry[]>("/api/v1/scheduling/waitlist");
  },

  async addWaitlistEntry(payload: {
    patient_name: string;
    patient_phone: string;
    department: string;
    preferred_window: "morning" | "afternoon" | "any";
    urgency_score: number;
  }): Promise<WaitlistEntry> {
    return apiFetch<WaitlistEntry>("/api/v1/scheduling/waitlist", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async listStaff(department?: string): Promise<StaffMember[]> {
    const q = department ? `?department=${encodeURIComponent(department)}` : "";
    return apiFetch<StaffMember[]>(`/api/v1/scheduling/staff${q}`);
  },

  async listForecasts(department?: string): Promise<VolumeForecast[]> {
    const q = department ? `?department=${encodeURIComponent(department)}` : "";
    return apiFetch<VolumeForecast[]>(`/api/v1/scheduling/forecasts${q}`);
  },

  async listShifts(department?: string): Promise<StaffShift[]> {
    const q = department ? `?department=${encodeURIComponent(department)}` : "";
    return apiFetch<StaffShift[]>(`/api/v1/scheduling/shifts${q}`);
  },

  async generateRoster(payload: {
    department: string;
    start_date: string;
    days: number;
  }): Promise<{
    department: string;
    created_shifts: StaffShift[];
    unfilled_gaps: Record<string, unknown>[];
  }> {
    return apiFetch("/api/v1/scheduling/roster/generate", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async listShiftSwaps(): Promise<ShiftSwapRequest[]> {
    return apiFetch<ShiftSwapRequest[]>("/api/v1/scheduling/shift-swaps");
  },

  async requestShiftSwap(payload: {
    shift_id: string;
    target_staff_id: string;
    reason: string;
  }): Promise<ShiftSwapRequest> {
    return apiFetch<ShiftSwapRequest>("/api/v1/scheduling/shift-swaps", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async reviewShiftSwap(
    swapId: string,
    decision: "approved" | "rejected",
    review_notes?: string
  ): Promise<ShiftSwapRequest> {
    return apiFetch<ShiftSwapRequest>(`/api/v1/scheduling/shift-swaps/${swapId}/review`, {
      method: "POST",
      body: JSON.stringify({ decision, review_notes }),
    });
  },

  async listSchedulingEvents(limit = 30): Promise<WorkflowEvent[]> {
    return apiFetch<WorkflowEvent[]>(`/api/v1/scheduling/workflow-events?limit=${limit}`);
  },

  // Module 3: Revenue Cycle & Insurance Billing
  async listEligibility(): Promise<EligibilityVerification[]> {
    return apiFetch<EligibilityVerification[]>("/api/v1/billing/eligibility");
  },

  async verifyEligibility(payload: {
    patient_name: string;
    payer_name: string;
    member_id: string;
    verification_window?: "48h_auto" | "manual_desk";
  }): Promise<EligibilityVerification> {
    return apiFetch<EligibilityVerification>("/api/v1/billing/eligibility/verify", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async sweep48hEligibility(): Promise<EligibilityVerification[]> {
    return apiFetch<EligibilityVerification[]>("/api/v1/billing/eligibility/sweep-48h", {
      method: "POST",
    });
  },

  async suggestCodes(payload: {
    clinical_notes: string;
    visit_type?: string;
    department?: string;
  }): Promise<{
    icd10_codes: ICD10CodeItem[];
    cpt_codes: CPTCodeItem[];
    rationale: string;
  }> {
    return apiFetch("/api/v1/billing/coding/suggest", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async listClaims(): Promise<MedicalClaim[]> {
    return apiFetch<MedicalClaim[]>("/api/v1/billing/claims");
  },

  async createClaim(payload: {
    patient_name: string;
    payer_name: string;
    member_id: string;
    rendering_provider?: string;
    clinical_notes: string;
    auto_code_from_notes?: boolean;
    icd10_codes?: ICD10CodeItem[];
    cpt_codes?: CPTCodeItem[];
  }): Promise<MedicalClaim> {
    return apiFetch<MedicalClaim>("/api/v1/billing/claims", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async autoFixClaim(claimId: string): Promise<MedicalClaim> {
    return apiFetch<MedicalClaim>(`/api/v1/billing/claims/${claimId}/auto-fix`, {
      method: "POST",
    });
  },

  async submitClaim(claimId: string): Promise<MedicalClaim> {
    return apiFetch<MedicalClaim>(`/api/v1/billing/claims/${claimId}/submit`, {
      method: "POST",
    });
  },

  async listPriorAuths(): Promise<PriorAuthorization[]> {
    return apiFetch<PriorAuthorization[]>("/api/v1/billing/prior-auths");
  },

  async createPriorAuth(payload: {
    patient_name: string;
    payer_name: string;
    member_id: string;
    procedure_name: string;
    cpt_code: string;
    icd10_code: string;
    ordering_provider?: string;
    clinical_justification: string;
  }): Promise<PriorAuthorization> {
    return apiFetch<PriorAuthorization>("/api/v1/billing/prior-auths", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async pollPriorAuth(paId: string): Promise<PriorAuthorization> {
    return apiFetch<PriorAuthorization>(`/api/v1/billing/prior-auths/${paId}/poll`, {
      method: "POST",
    });
  },

  async listBillingEvents(limit = 30): Promise<WorkflowEvent[]> {
    return apiFetch<WorkflowEvent[]>(`/api/v1/billing/workflow-events?limit=${limit}`);
  },

  // Module 4: Clinical Documentation & Triage Support
  async listClinicalNotes(): Promise<ClinicalNote[]> {
    return apiFetch<ClinicalNote[]>("/api/v1/clinical/notes");
  },

  async createAmbientScribeNote(payload: {
    patient_name: string;
    patient_email?: string;
    department: string;
    encounter_type: "outpatient_consult" | "urgent_triage" | "discharge";
    clinician_name: string;
    transcript: string;
  }): Promise<ClinicalNote> {
    return apiFetch<ClinicalNote>("/api/v1/clinical/notes/ambient-scribe", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async updateClinicalNote(
    noteId: string,
    patch: Partial<
      Pick<ClinicalNote, "soap_subjective" | "soap_objective" | "soap_assessment" | "soap_plan">
    >
  ): Promise<ClinicalNote> {
    return apiFetch<ClinicalNote>(`/api/v1/clinical/notes/${noteId}`, {
      method: "PATCH",
      body: JSON.stringify(patch),
    });
  },

  async signClinicalNote(noteId: string): Promise<ClinicalNote> {
    return apiFetch<ClinicalNote>(`/api/v1/clinical/notes/${noteId}/sign`, {
      method: "POST",
    });
  },

  async listLabResults(severity?: string): Promise<LabResult[]> {
    const q = severity ? `?severity=${encodeURIComponent(severity)}` : "";
    return apiFetch<LabResult[]>(`/api/v1/clinical/labs${q}`);
  },

  async ingestLabResult(payload: {
    patient_name: string;
    patient_email?: string;
    test_name: string;
    value: number;
    unit?: string;
  }): Promise<LabResult> {
    return apiFetch<LabResult>("/api/v1/clinical/labs/ingest", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async acknowledgeLabAlert(
    labId: string,
    payload: { clinical_action_note: string; release_to_portal: boolean }
  ): Promise<LabResult> {
    return apiFetch<LabResult>(`/api/v1/clinical/labs/${labId}/acknowledge`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async listClinicalEvents(limit = 30): Promise<WorkflowEvent[]> {
    return apiFetch<WorkflowEvent[]>(`/api/v1/clinical/workflow-events?limit=${limit}`);
  },

  // Module 5: Supply Chain, Pharmacy & Facility Operations
  async listInventory(): Promise<InventoryItem[]> {
    return apiFetch<InventoryItem[]>("/api/v1/operations/inventory");
  },

  async scanInventory(payload: {
    barcode_or_sku: string;
    quantity_change: number;
  }): Promise<{
    item: InventoryItem;
    below_par: boolean;
    purchase_order_triggered?: PurchaseOrder | null;
  }> {
    return apiFetch("/api/v1/operations/inventory/scan", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async listPurchaseOrders(): Promise<PurchaseOrder[]> {
    return apiFetch<PurchaseOrder[]>("/api/v1/operations/purchase-orders");
  },

  async receivePurchaseOrder(poId: string): Promise<PurchaseOrder> {
    return apiFetch<PurchaseOrder>(`/api/v1/operations/purchase-orders/${poId}/receive`, {
      method: "POST",
    });
  },

  async listBeds(): Promise<HospitalBed[]> {
    return apiFetch<HospitalBed[]>("/api/v1/operations/beds");
  },

  async admitToBed(
    bedId: string,
    payload: { patient_name: string; patient_mrn?: string }
  ): Promise<HospitalBed> {
    return apiFetch<HospitalBed>(`/api/v1/operations/beds/${bedId}/admit`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async dischargeBed(
    bedId: string,
    payload: { priority?: "standard" | "stat_isolation"; notes?: string }
  ): Promise<{ bed: HospitalBed; housekeeping_task: HousekeepingTask }> {
    return apiFetch(`/api/v1/operations/beds/${bedId}/discharge`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async listHousekeepingTasks(): Promise<HousekeepingTask[]> {
    return apiFetch<HousekeepingTask[]>("/api/v1/operations/housekeeping");
  },

  async completeHousekeepingTask(
    taskId: string
  ): Promise<{ bed: HospitalBed; housekeeping_task: HousekeepingTask }> {
    return apiFetch(`/api/v1/operations/housekeeping/${taskId}/complete`, {
      method: "POST",
    });
  },

  async listComplianceLogs(): Promise<UtilityComplianceLog[]> {
    return apiFetch<UtilityComplianceLog[]>("/api/v1/operations/compliance");
  },

  async logUtilityTelemetry(payload: {
    category: "vaccine_cold_chain" | "medical_gas" | "wastewater_effluent";
    sensor_id: string;
    location: string;
    parameter_name: string;
    measured_value: number;
    unit: string;
  }): Promise<UtilityComplianceLog> {
    return apiFetch<UtilityComplianceLog>("/api/v1/operations/compliance/telemetry", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  async listOperationsEvents(limit = 30): Promise<WorkflowEvent[]> {
    return apiFetch<WorkflowEvent[]>(`/api/v1/operations/workflow-events?limit=${limit}`);
  },

  // Unified Live Operations Dashboard
  async getLiveDashboard(): Promise<LiveDashboardSnapshot> {
    return apiFetch<LiveDashboardSnapshot>("/api/v1/dashboard/live");
  },
};
