import type {
  AuthSession,
  IntakeSessionDetail,
  IntakeSessionSummary,
  OCRScanRecord,
  RolePolicy,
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
};
