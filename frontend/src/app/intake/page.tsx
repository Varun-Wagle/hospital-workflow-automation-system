"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  Activity,
  ExternalLink,
  PlusCircle,
  RefreshCw,
  Send,
  Workflow,
} from "lucide-react";
import { useAuth } from "@/components/AuthProvider";
import { IntakeDetailDrawer } from "@/components/IntakeDetailDrawer";
import { OcrScannerPanel } from "@/components/OcrScannerPanel";
import { api } from "@/lib/api";
import type {
  IntakeSessionDetail,
  IntakeSessionSummary,
  WorkflowEvent,
} from "@/lib/types";

const STATUS_BADGE: Record<string, string> = {
  invited: "bg-slate-100 text-slate-700",
  pre_checked_in: "bg-indigo-100 text-indigo-800",
  ocr_pending: "bg-amber-100 text-amber-800",
  verified: "bg-teal-100 text-teal-800",
  checked_in: "bg-emerald-100 text-emerald-800",
  cancelled: "bg-rose-100 text-rose-800",
};

export default function IntakeConsolePage() {
  const { policy, user } = useAuth();
  const [sessions, setSessions] = useState<IntakeSessionSummary[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [detail, setDetail] = useState<IntakeSessionDetail | null>(null);
  const [events, setEvents] = useState<WorkflowEvent[]>([]);
  const [statusFilter, setStatusFilter] = useState<string>("");
  const [loading, setLoading] = useState(false);

  // Invite form state
  const [showInviteForm, setShowInviteForm] = useState(false);
  const [inviteName, setInviteName] = useState("");
  const [invitePhone, setInvitePhone] = useState("");
  const [inviteEmail, setInviteEmail] = useState("");
  const [inviteDept, setInviteDept] = useState("Internal Medicine");
  const [inviteError, setInviteError] = useState<string | null>(null);

  const loadQueueAndEvents = useCallback(async () => {
    setLoading(true);
    try {
      const list = await api.listIntakeSessions(statusFilter || undefined);
      setSessions(list);
      if (list.length > 0 && !selectedId) {
        setSelectedId(list[0].id);
      }
      if (policy?.can_view_audit_logs || policy?.can_manage_intake) {
        const wf = await api.listWorkflowEvents(15);
        setEvents(wf);
      } else {
        setEvents([]);
      }
    } catch {
      // handled gracefully
    } finally {
      setLoading(false);
    }
  }, [policy, selectedId, statusFilter]);

  const loadDetail = useCallback(async (id: string) => {
    try {
      const d = await api.getIntakeSessionDetail(id);
      setDetail(d);
    } catch {
      setDetail(null);
    }
  }, []);

  useEffect(() => {
    if (user) {
      void loadQueueAndEvents();
    }
  }, [user, loadQueueAndEvents]);

  useEffect(() => {
    if (selectedId && user) {
      void loadDetail(selectedId);
    }
  }, [selectedId, user, policy, loadDetail]);

  const handleCreateInvite = async (e: React.FormEvent) => {
    e.preventDefault();
    setInviteError(null);
    try {
      const created = await api.createIntakeInvite({
        patient_name_hint: inviteName,
        patient_phone_hint: invitePhone,
        patient_email_hint: inviteEmail || undefined,
        department: inviteDept,
        visit_type: "Outpatient Visit",
      });
      setInviteName("");
      setInvitePhone("");
      setInviteEmail("");
      setShowInviteForm(false);
      setSelectedId(created.id);
      await loadQueueAndEvents();
    } catch (err) {
      setInviteError(err instanceof Error ? err.message : "Failed to create invite");
    }
  };

  const handleStatusChange = async (sessionId: string, nextStatus: string) => {
    await api.updateIntakeStatus(sessionId, nextStatus);
    await Promise.all([loadQueueAndEvents(), loadDetail(sessionId)]);
  };

  return (
    <div className="space-y-6">
      {/* Header Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-900">
            Module 1: Patient Intake &amp; Registration Console
          </h1>
          <p className="text-xs text-slate-500">
            Real-time pre-check-in queue, RapidOCR ID/insurance scanning, FHIR EHR sync, and n8n
            automation logs.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => {
              void loadQueueAndEvents();
              if (selectedId) void loadDetail(selectedId);
            }}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
            Refresh
          </button>
          {policy?.can_manage_intake && (
            <button
              type="button"
              onClick={() => setShowInviteForm((v) => !v)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-teal-600 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-teal-700"
            >
              <PlusCircle className="h-3.5 w-3.5" />
              New Pre-Check-In Invite
            </button>
          )}
        </div>
      </div>

      {/* Create Invite Drawer */}
      {showInviteForm && (
        <form
          onSubmit={handleCreateInvite}
          className="rounded-2xl border border-teal-200 bg-teal-50/40 p-4 space-y-3"
        >
          <div className="text-xs font-bold text-slate-900">
            Generate Mobile Pre-Check-In Link &amp; Trigger n8n SMS/Email Invite
          </div>
          <div className="grid gap-3 sm:grid-cols-4">
            <input
              required
              placeholder="Patient Full Name"
              value={inviteName}
              onChange={(e) => setInviteName(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs"
            />
            <input
              required
              placeholder="Mobile Phone"
              value={invitePhone}
              onChange={(e) => setInvitePhone(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs"
            />
            <input
              type="email"
              placeholder="Email (optional)"
              value={inviteEmail}
              onChange={(e) => setInviteEmail(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs"
            />
            <select
              value={inviteDept}
              onChange={(e) => setInviteDept(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs"
            >
              <option value="Internal Medicine">Internal Medicine</option>
              <option value="Cardiology">Cardiology</option>
              <option value="Orthopedics">Orthopedics</option>
              <option value="Pediatrics">Pediatrics</option>
              <option value="Urgent Care">Urgent Care</option>
            </select>
          </div>
          {inviteError && <div className="text-xs text-rose-600">{inviteError}</div>}
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setShowInviteForm(false)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-600"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="inline-flex items-center gap-1.5 rounded-lg bg-teal-600 px-4 py-1.5 text-xs font-semibold text-white hover:bg-teal-700"
            >
              <Send className="h-3.5 w-3.5" />
              Create Invite
            </button>
          </div>
        </form>
      )}

      {/* Main Split Workspace */}
      <div className="grid gap-6 lg:grid-cols-12">
        {/* Queue Column */}
        <div className="lg:col-span-4 space-y-3">
          <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs">
            <div className="mb-3 flex items-center justify-between">
              <h2 className="text-sm font-bold text-slate-900">Intake Queue ({sessions.length})</h2>
              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className="rounded-lg border border-slate-200 px-2 py-1 text-[11px] font-medium text-slate-700"
              >
                <option value="">All Statuses</option>
                <option value="invited">Invited</option>
                <option value="pre_checked_in">Pre-Checked-In</option>
                <option value="verified">Verified</option>
                <option value="checked_in">Checked-In</option>
              </select>
            </div>

            <div className="space-y-2 max-h-[540px] overflow-y-auto pr-1">
              {sessions.map((s) => {
                const active = s.id === selectedId;
                return (
                  <div
                    key={s.id}
                    onClick={() => setSelectedId(s.id)}
                    className={`cursor-pointer rounded-xl border p-3 transition ${
                      active
                        ? "border-teal-500 bg-teal-50/60 shadow-2xs"
                        : "border-slate-200 bg-white hover:border-slate-300"
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <div className="text-xs font-bold text-slate-900">{s.patient_name}</div>
                        <div className="text-[11px] text-slate-500">
                          {s.department} &middot; {s.patient_phone}
                        </div>
                      </div>
                      <span
                        className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                          STATUS_BADGE[s.status] || "bg-slate-100 text-slate-700"
                        }`}
                      >
                        {s.status.replaceAll("_", " ")}
                      </span>
                    </div>

                    <div className="mt-2 flex items-center justify-between text-[11px] text-slate-500">
                      <span className="font-mono font-medium text-slate-700">{s.invite_token}</span>
                      <div className="flex items-center gap-2">
                        <span>{s.ocr_scan_count} OCR</span>
                        <span>{s.consent_count} Consents</span>
                        <Link
                          href={`/checkin?token=${s.invite_token}`}
                          onClick={(e) => e.stopPropagation()}
                          className="inline-flex items-center gap-0.5 font-semibold text-teal-700 hover:underline"
                        >
                          Form <ExternalLink className="h-2.5 w-2.5" />
                        </Link>
                      </div>
                    </div>
                  </div>
                );
              })}
              {sessions.length === 0 && (
                <div className="py-8 text-center text-xs text-slate-400">
                  No intake sessions match this filter.
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Detail + OCR Column */}
        <div className="lg:col-span-8 space-y-6">
          <IntakeDetailDrawer
            detail={detail}
            policy={policy}
            onStatusChange={handleStatusChange}
          />

          <OcrScannerPanel
            intakeSessionId={detail?.id}
            patientId={detail?.patient?.id}
            canVerify={Boolean(policy?.can_verify_ocr)}
            onScanComplete={() => {
              void loadQueueAndEvents();
              if (selectedId) void loadDetail(selectedId);
            }}
          />
        </div>
      </div>

      {/* n8n Automation Event Log */}
      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="flex items-center gap-2 text-sm font-bold text-slate-900">
            <Workflow className="h-4 w-4 text-orange-500" />
            n8n Automation &amp; Webhook Audit Stream
          </h2>
          <span className="inline-flex items-center gap-1 text-[11px] text-slate-500">
            <Activity className="h-3.5 w-3.5 text-emerald-500" />
            Target: http://localhost:5678/webhook/patient-intake
          </span>
        </div>

        {events.length === 0 ? (
          <p className="text-xs text-slate-500">
            No workflow events visible for current role (or no events emitted yet).
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 text-[11px] uppercase text-slate-500">
                <tr>
                  <th className="py-2 pr-4">Timestamp</th>
                  <th className="py-2 pr-4">Event Type</th>
                  <th className="py-2 pr-4">Delivery</th>
                  <th className="py-2 pr-4">Summary</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {events.map((ev) => (
                  <tr key={ev.id}>
                    <td className="py-2 pr-4 text-slate-500 whitespace-nowrap">
                      {new Date(ev.created_at).toLocaleTimeString()}
                    </td>
                    <td className="py-2 pr-4 font-mono font-medium text-slate-800">
                      {ev.event_type}
                    </td>
                    <td className="py-2 pr-4">
                      <span
                        className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                          ev.delivery_status === "dispatched" ||
                          ev.delivery_status === "callback_received"
                            ? "bg-emerald-100 text-emerald-800"
                            : ev.delivery_status === "simulated_local"
                            ? "bg-amber-100 text-amber-800"
                            : "bg-rose-100 text-rose-800"
                        }`}
                      >
                        {ev.delivery_status}
                        {ev.http_status ? ` (${ev.http_status})` : ""}
                      </span>
                    </td>
                    <td className="py-2 text-slate-600">
                      {ev.response_body || JSON.stringify((ev.payload as Record<string, unknown>)?.data || {}).slice(0, 110)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
