"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  ArrowLeftRight,
  CalendarClock,
  CheckCircle2,
  Clock,
  MessageSquare,
  PlusCircle,
  RefreshCw,
  Send,
  ShieldCheck,
  Sparkles,
  Users,
  Workflow,
  XCircle,
} from "lucide-react";
import { useAuth } from "@/components/AuthProvider";
import { api } from "@/lib/api";
import type {
  Appointment,
  ShiftSwapRequest,
  StaffMember,
  StaffShift,
  VolumeForecast,
  WaitlistEntry,
  WorkflowEvent,
} from "@/lib/types";

const APPT_BADGE: Record<string, string> = {
  scheduled: "bg-slate-100 text-slate-700",
  reminded: "bg-amber-100 text-amber-800",
  confirmed: "bg-emerald-100 text-emerald-800",
  reschedule_requested: "bg-indigo-100 text-indigo-800",
  cancelled: "bg-rose-100 text-rose-800",
  backfilled: "bg-cyan-100 text-cyan-800",
};

export default function SchedulingPage() {
  const { user, policy } = useAuth();
  const [activeTab, setActiveTab] = useState<"reminders" | "rostering" | "events">("reminders");
  const [loading, setLoading] = useState(false);
  const [banner, setBanner] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Tab 1 state
  const [appointments, setAppointments] = useState<Appointment[]>([]);
  const [selectedApptId, setSelectedApptId] = useState<string | null>(null);
  const [waitlist, setWaitlist] = useState<WaitlistEntry[]>([]);
  const [customReply, setCustomReply] = useState("");
  const [showNewAppt, setShowNewAppt] = useState(false);
  const [newApptName, setNewApptName] = useState("");
  const [newApptPhone, setNewApptPhone] = useState("");
  const [newApptDept, setNewApptDept] = useState("Internal Medicine");
  const [newApptChannel, setNewApptChannel] = useState<"sms" | "whatsapp">("whatsapp");

  const [showNewWait, setShowNewWait] = useState(false);
  const [waitName, setWaitName] = useState("");
  const [waitPhone, setWaitPhone] = useState("");
  const [waitDept, setWaitDept] = useState("Internal Medicine");
  const [waitUrgency, setWaitUrgency] = useState(8);

  // Tab 2 state
  const [rosterDept, setRosterDept] = useState("Emergency & Urgent Care");
  const [rosterStartDate, setRosterStartDate] = useState(() =>
    new Date().toISOString().slice(0, 10)
  );
  const [rosterDays, setRosterDays] = useState(3);
  const [staff, setStaff] = useState<StaffMember[]>([]);
  const [forecasts, setForecasts] = useState<VolumeForecast[]>([]);
  const [shifts, setShifts] = useState<StaffShift[]>([]);
  const [swaps, setSwaps] = useState<ShiftSwapRequest[]>([]);
  const [swapShiftId, setSwapShiftId] = useState<string | null>(null);
  const [swapTargetId, setSwapTargetId] = useState("");
  const [swapReason, setSwapReason] = useState("");

  // Tab 3 state
  const [events, setEvents] = useState<WorkflowEvent[]>([]);

  const loadAll = useCallback(async () => {
    setLoading(true);
    try {
      const [appts, wl, stList, fcList, shList, swList] = await Promise.all([
        api.listAppointments(),
        api.listWaitlist(),
        api.listStaff(rosterDept),
        api.listForecasts(rosterDept),
        api.listShifts(rosterDept),
        api.listShiftSwaps(),
      ]);
      setAppointments(appts);
      setWaitlist(wl);
      setStaff(stList);
      setForecasts(fcList);
      setShifts(shList);
      setSwaps(swList);
      if (appts.length > 0 && !selectedApptId) {
        setSelectedApptId(appts[0].id);
      }
      if (policy?.can_view_audit_logs || policy?.can_manage_appointments || policy?.can_manage_roster) {
        const evs = await api.listSchedulingEvents(25);
        setEvents(evs);
      } else {
        setEvents([]);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load scheduling data");
    } finally {
      setLoading(false);
    }
  }, [policy, rosterDept, selectedApptId]);

  useEffect(() => {
    if (user) {
      void loadAll();
    }
  }, [user, loadAll]);

  const selectedAppt = appointments.find((a) => a.id === selectedApptId) || null;

  const handleCreateAppointment = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    const start = new Date(Date.now() + 24 * 3600 * 1000);
    start.setHours(10, 0, 0, 0);
    const end = new Date(start.getTime() + 30 * 60000);
    try {
      const created = await api.createAppointment({
        patient_name: newApptName,
        patient_phone: newApptPhone,
        department: newApptDept,
        clinician_name:
          newApptDept === "Cardiology" ? "Dr. Amir Haddad, MD" : "Dr. Sarah Patel, MD",
        visit_type: "Outpatient Consultation",
        scheduled_start: start.toISOString(),
        scheduled_end: end.toISOString(),
        reminder_channel: newApptChannel,
      });
      setNewApptName("");
      setNewApptPhone("");
      setShowNewAppt(false);
      setSelectedApptId(created.id);
      setBanner(`Booked ${created.confirmation_code} for ${created.patient_name}.`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create appointment");
    }
  };

  const handleSendReminder = async (channel: "sms" | "whatsapp") => {
    if (!selectedAppt) return;
    setError(null);
    try {
      await api.sendReminder(selectedAppt.id, channel);
      setBanner(`Sent ${channel.toUpperCase()} reminder to ${selectedAppt.patient_name}.`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to send reminder");
    }
  };

  const handleSimulateReply = async (messageBody: string) => {
    if (!selectedAppt || !messageBody.trim()) return;
    setError(null);
    try {
      const res = await api.sendInboundReply({
        appointment_id: selectedAppt.id,
        channel: selectedAppt.reminder_channel,
        message_body: messageBody,
      });
      setCustomReply("");
      if (res.backfilled_appointment) {
        setBanner(
          `Slot cancelled -> Automatically backfilled to ${res.backfilled_appointment.patient_name} (${res.backfilled_appointment.confirmation_code}) from waitlist!`
        );
      } else {
        setBanner(`Processed patient reply (${res.parsed_intent.toUpperCase()}): ${res.reply_message}`);
      }
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to process patient reply");
    }
  };

  const handleAddWaitlist = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await api.addWaitlistEntry({
        patient_name: waitName,
        patient_phone: waitPhone,
        department: waitDept,
        preferred_window: "any",
        urgency_score: waitUrgency,
      });
      setWaitName("");
      setWaitPhone("");
      setShowNewWait(false);
      setBanner("Added patient to digital waitlist.");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to add waitlist entry");
    }
  };

  const handleGenerateRoster = async () => {
    setError(null);
    try {
      const res = await api.generateRoster({
        department: rosterDept,
        start_date: rosterStartDate,
        days: rosterDays,
      });
      setBanner(
        `Generated ${res.created_shifts.length} rule-based shifts for ${res.department}` +
          (res.unfilled_gaps.length ? ` (${res.unfilled_gaps.length} unfilled gaps flagged)` : ".")
      );
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Roster generation failed");
    }
  };

  const handleRequestSwap = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!swapShiftId || !swapTargetId) return;
    setError(null);
    try {
      const created = await api.requestShiftSwap({
        shift_id: swapShiftId,
        target_staff_id: swapTargetId,
        reason: swapReason || "Schedule adjustment requested",
      });
      setSwapShiftId(null);
      setSwapTargetId("");
      setSwapReason("");
      setBanner(`Shift swap request submitted (${created.status.replaceAll("_", " ")}).`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit swap request");
    }
  };

  const handleReviewSwap = async (swapId: string, decision: "approved" | "rejected") => {
    setError(null);
    try {
      await api.reviewShiftSwap(swapId, decision, `Reviewed in UI (${decision})`);
      setBanner(`Shift swap ${decision}.`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to review swap");
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-900">
            Module 2: Appointment &amp; Staff Scheduling
          </h1>
          <p className="text-xs text-slate-500">
            Two-way SMS/WhatsApp reminders with automatic waitlist backfill, plus rule-based
            clinician shift rostering &amp; swap approvals.
          </p>
        </div>

        <button
          type="button"
          onClick={() => void loadAll()}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
          Refresh
        </button>
      </div>

      {/* Tabs */}
      <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-3">
        <button
          type="button"
          onClick={() => setActiveTab("reminders")}
          className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-semibold transition ${
            activeTab === "reminders"
              ? "bg-cyan-600 text-white"
              : "bg-white text-slate-600 border border-slate-200 hover:bg-slate-50"
          }`}
        >
          <MessageSquare className="h-3.5 w-3.5" />
          Two-Way Reminders &amp; Waitlist Backfill
        </button>
        <button
          type="button"
          onClick={() => setActiveTab("rostering")}
          className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-semibold transition ${
            activeTab === "rostering"
              ? "bg-cyan-600 text-white"
              : "bg-white text-slate-600 border border-slate-200 hover:bg-slate-50"
          }`}
        >
          <Users className="h-3.5 w-3.5" />
          Dynamic Shift Rostering &amp; Swaps
        </button>
        <button
          type="button"
          onClick={() => setActiveTab("events")}
          className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-semibold transition ${
            activeTab === "events"
              ? "bg-cyan-600 text-white"
              : "bg-white text-slate-600 border border-slate-200 hover:bg-slate-50"
          }`}
        >
          <Workflow className="h-3.5 w-3.5" />
          n8n Scheduling Stream ({events.length})
        </button>
      </div>

      {banner && (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs text-emerald-900">
          <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" />
          <span>{banner}</span>
        </div>
      )}
      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs text-rose-700">
          {error}
        </div>
      )}

      {/* TAB 1: REMINDERS & WAITLIST BACKFILL */}
      {activeTab === "reminders" && (
        <div className="grid gap-6 lg:grid-cols-12">
          {/* Appointments List */}
          <div className="lg:col-span-5 space-y-4">
            <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-bold text-slate-900">
                  Upcoming Appointments ({appointments.length})
                </h2>
                {policy?.can_manage_appointments && (
                  <button
                    type="button"
                    onClick={() => setShowNewAppt((v) => !v)}
                    className="inline-flex items-center gap-1 rounded-lg bg-cyan-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-cyan-700"
                  >
                    <PlusCircle className="h-3.5 w-3.5" /> Book
                  </button>
                )}
              </div>

              {showNewAppt && (
                <form
                  onSubmit={handleCreateAppointment}
                  className="space-y-2 rounded-xl border border-cyan-200 bg-cyan-50/40 p-3 text-xs"
                >
                  <input
                    required
                    placeholder="Patient Name"
                    value={newApptName}
                    onChange={(e) => setNewApptName(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5"
                  />
                  <div className="grid grid-cols-2 gap-2">
                    <input
                      required
                      placeholder="Phone (+1-555-...)"
                      value={newApptPhone}
                      onChange={(e) => setNewApptPhone(e.target.value)}
                      className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5"
                    />
                    <select
                      value={newApptChannel}
                      onChange={(e) => setNewApptChannel(e.target.value as "sms" | "whatsapp")}
                      className="rounded-lg border border-slate-300 bg-white px-2 py-1.5"
                    >
                      <option value="whatsapp">WhatsApp</option>
                      <option value="sms">SMS</option>
                    </select>
                  </div>
                  <div className="flex items-center justify-between gap-2">
                    <select
                      value={newApptDept}
                      onChange={(e) => setNewApptDept(e.target.value)}
                      className="flex-1 rounded-lg border border-slate-300 bg-white px-2 py-1.5"
                    >
                      <option value="Internal Medicine">Internal Medicine</option>
                      <option value="Cardiology">Cardiology</option>
                      <option value="Emergency & Urgent Care">Emergency &amp; Urgent Care</option>
                    </select>
                    <button
                      type="submit"
                      className="rounded-lg bg-cyan-600 px-3 py-1.5 font-semibold text-white"
                    >
                      Save
                    </button>
                  </div>
                </form>
              )}

              <div className="space-y-2 max-h-[380px] overflow-y-auto pr-1">
                {appointments.map((a) => (
                  <div
                    key={a.id}
                    onClick={() => setSelectedApptId(a.id)}
                    className={`cursor-pointer rounded-xl border p-3 transition ${
                      a.id === selectedApptId
                        ? "border-cyan-500 bg-cyan-50/50"
                        : "border-slate-200 hover:border-slate-300"
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <div className="text-xs font-bold text-slate-900">{a.patient_name}</div>
                        <div className="text-[11px] text-slate-500">
                          {a.department} &middot; {a.clinician_name}
                        </div>
                      </div>
                      <span
                        className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                          APPT_BADGE[a.status] || "bg-slate-100 text-slate-700"
                        }`}
                      >
                        {a.status.replaceAll("_", " ")}
                      </span>
                    </div>
                    <div className="mt-2 flex items-center justify-between text-[11px] text-slate-500">
                      <span className="font-mono font-semibold text-slate-700">
                        {a.confirmation_code}
                      </span>
                      <span>
                        {new Date(a.scheduled_start).toLocaleString([], {
                          month: "short",
                          day: "numeric",
                          hour: "2-digit",
                          minute: "2-digit",
                        })}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Digital Waitlist */}
            <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-bold text-slate-900">
                  Digital Waitlist ({waitlist.length})
                </h2>
                {policy?.can_manage_appointments && (
                  <button
                    type="button"
                    onClick={() => setShowNewWait((v) => !v)}
                    className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
                  >
                    <PlusCircle className="h-3.5 w-3.5" /> Add Patient
                  </button>
                )}
              </div>

              {showNewWait && (
                <form
                  onSubmit={handleAddWaitlist}
                  className="space-y-2 rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs"
                >
                  <div className="grid grid-cols-2 gap-2">
                    <input
                      required
                      placeholder="Patient Name"
                      value={waitName}
                      onChange={(e) => setWaitName(e.target.value)}
                      className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5"
                    />
                    <input
                      required
                      placeholder="Phone"
                      value={waitPhone}
                      onChange={(e) => setWaitPhone(e.target.value)}
                      className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5"
                    />
                  </div>
                  <div className="flex items-center gap-2">
                    <select
                      value={waitDept}
                      onChange={(e) => setWaitDept(e.target.value)}
                      className="flex-1 rounded-lg border border-slate-300 bg-white px-2 py-1.5"
                    >
                      <option value="Internal Medicine">Internal Medicine</option>
                      <option value="Cardiology">Cardiology</option>
                    </select>
                    <label className="text-[11px] text-slate-600">
                      Urgency:
                      <input
                        type="number"
                        min={1}
                        max={10}
                        value={waitUrgency}
                        onChange={(e) => setWaitUrgency(Number(e.target.value))}
                        className="ml-1 w-12 rounded border border-slate-300 px-1.5 py-1"
                      />
                    </label>
                    <button
                      type="submit"
                      className="rounded-lg bg-slate-900 px-3 py-1.5 font-semibold text-white"
                    >
                      Add
                    </button>
                  </div>
                </form>
              )}

              <div className="space-y-2">
                {waitlist.map((w) => (
                  <div
                    key={w.id}
                    className="flex items-center justify-between rounded-xl border border-slate-100 bg-slate-50 px-3 py-2 text-xs"
                  >
                    <div>
                      <div className="font-semibold text-slate-900">
                        {w.patient_name}{" "}
                        <span className="ml-1 rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-bold text-amber-800">
                          Urgency {w.urgency_score}/10
                        </span>
                      </div>
                      <div className="text-[11px] text-slate-500">
                        {w.department} &middot; Window: {w.preferred_window}
                      </div>
                    </div>
                    <span
                      className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                        w.status === "booked"
                          ? "bg-emerald-100 text-emerald-800"
                          : "bg-slate-200 text-slate-700"
                      }`}
                    >
                      {w.status}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Two-Way SMS/WhatsApp Thread & Simulator */}
          <div className="lg:col-span-7">
            {selectedAppt ? (
              <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-3">
                  <div>
                    <h3 className="text-base font-bold text-slate-900">
                      Two-Way Messaging: {selectedAppt.patient_name}
                    </h3>
                    <p className="text-xs text-slate-500">
                      {selectedAppt.confirmation_code} &middot; {selectedAppt.patient_phone} &middot;{" "}
                      {selectedAppt.department}
                    </p>
                  </div>

                  {policy?.can_manage_appointments && selectedAppt.status !== "cancelled" && (
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        onClick={() => void handleSendReminder("sms")}
                        className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                      >
                        <Send className="h-3 w-3" /> Send SMS
                      </button>
                      <button
                        type="button"
                        onClick={() => void handleSendReminder("whatsapp")}
                        className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700"
                      >
                        <Send className="h-3 w-3" /> Send WhatsApp
                      </button>
                    </div>
                  )}
                </div>

                {/* Conversation Thread */}
                <div className="space-y-2.5 rounded-xl border border-slate-200 bg-slate-50 p-4 min-h-[240px] max-h-[340px] overflow-y-auto">
                  {selectedAppt.messages.length === 0 ? (
                    <p className="text-center text-xs text-slate-400 py-10">
                      No reminder messages dispatched yet. Click Send SMS or Send WhatsApp above.
                    </p>
                  ) : (
                    selectedAppt.messages.map((msg) => (
                      <div
                        key={msg.id}
                        className={`flex ${
                          msg.direction === "outbound" ? "justify-end" : "justify-start"
                        }`}
                      >
                        <div
                          className={`max-w-[82%] rounded-2xl px-3.5 py-2 text-xs shadow-2xs ${
                            msg.direction === "outbound"
                              ? "bg-teal-600 text-white"
                              : "bg-white border border-slate-200 text-slate-800"
                          }`}
                        >
                          <div className="mb-0.5 flex items-center justify-between gap-3 text-[10px] opacity-80">
                            <span className="uppercase font-semibold">
                              {msg.direction === "outbound" ? "CareFlow" : "Patient"} &middot;{" "}
                              {msg.channel}
                            </span>
                            {msg.parsed_intent && (
                              <span className="rounded bg-black/15 px-1.5 py-0.2 font-mono">
                                intent:{msg.parsed_intent}
                              </span>
                            )}
                          </div>
                          <div>{msg.message_body}</div>
                        </div>
                      </div>
                    ))
                  )}
                </div>

                {/* Patient Reply Simulator */}
                <div className="space-y-2 rounded-xl border border-slate-200 bg-slate-50/70 p-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="text-xs font-semibold text-slate-700">
                      Simulate Inbound Patient Reply ({selectedAppt.reminder_channel.toUpperCase()})
                    </span>
                    <div className="flex flex-wrap gap-1.5">
                      <button
                        type="button"
                        onClick={() => void handleSimulateReply("CONFIRM")}
                        className="rounded-md bg-emerald-100 px-2.5 py-1 text-[11px] font-semibold text-emerald-800 hover:bg-emerald-200"
                      >
                        Reply: CONFIRM
                      </button>
                      <button
                        type="button"
                        onClick={() => void handleSimulateReply("CANCEL")}
                        className="rounded-md bg-rose-100 px-2.5 py-1 text-[11px] font-semibold text-rose-800 hover:bg-rose-200"
                      >
                        Reply: CANCEL (Triggers Backfill)
                      </button>
                      <button
                        type="button"
                        onClick={() => void handleSimulateReply("RESCHEDULE 15:00")}
                        className="rounded-md bg-indigo-100 px-2.5 py-1 text-[11px] font-semibold text-indigo-800 hover:bg-indigo-200"
                      >
                        Reply: RESCHEDULE 15:00
                      </button>
                    </div>
                  </div>
                  <div className="flex gap-2">
                    <input
                      value={customReply}
                      onChange={(e) => setCustomReply(e.target.value)}
                      placeholder="Or type custom SMS/WhatsApp reply..."
                      className="flex-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs"
                    />
                    <button
                      type="button"
                      onClick={() => void handleSimulateReply(customReply)}
                      className="rounded-lg bg-slate-900 px-4 py-1.5 text-xs font-semibold text-white"
                    >
                      Send Reply
                    </button>
                  </div>
                </div>
              </div>
            ) : (
              <div className="rounded-2xl border border-dashed border-slate-200 bg-white p-10 text-center text-xs text-slate-500">
                Select an appointment to manage two-way SMS/WhatsApp reminders.
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 2: DYNAMIC ROSTERING & SHIFT SWAPS */}
      {activeTab === "rostering" && (
        <div className="space-y-6">
          {/* Controls & Forecasts */}
          <div className="grid gap-6 lg:grid-cols-12">
            <div className="lg:col-span-5 rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="flex items-center gap-1.5 text-sm font-bold text-slate-900">
                  <Sparkles className="h-4 w-4 text-cyan-600" />
                  Rule-Based Roster Generator
                </h2>
              </div>

              <div className="grid gap-3 sm:grid-cols-3">
                <div>
                  <label className="mb-1 block text-[11px] font-medium text-slate-500">
                    Department
                  </label>
                  <select
                    value={rosterDept}
                    onChange={(e) => setRosterDept(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-2 py-1.5 text-xs"
                  >
                    <option value="Emergency & Urgent Care">Emergency &amp; Urgent Care</option>
                    <option value="Internal Medicine">Internal Medicine</option>
                    <option value="Cardiology">Cardiology</option>
                  </select>
                </div>
                <div>
                  <label className="mb-1 block text-[11px] font-medium text-slate-500">
                    Start Date
                  </label>
                  <input
                    type="date"
                    value={rosterStartDate}
                    onChange={(e) => setRosterStartDate(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-2 py-1.5 text-xs"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-[11px] font-medium text-slate-500">
                    Days
                  </label>
                  <input
                    type="number"
                    min={1}
                    max={7}
                    value={rosterDays}
                    onChange={(e) => setRosterDays(Number(e.target.value))}
                    className="w-full rounded-lg border border-slate-300 px-2 py-1.5 text-xs"
                  />
                </div>
              </div>

              <button
                type="button"
                disabled={!policy?.can_manage_roster}
                onClick={() => void handleGenerateRoster()}
                className="w-full rounded-lg bg-cyan-600 py-2 text-xs font-semibold text-white hover:bg-cyan-700 disabled:opacity-50"
              >
                {policy?.can_manage_roster
                  ? "Generate Shifts (Volume + Certifications + Overtime Rules)"
                  : "Requires Facility Admin / CMIO Authority to Generate Roster"}
              </button>

              <div className="space-y-2 pt-2 border-t border-slate-100">
                <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                  Predicted Patient Volume ({forecasts.length})
                </h3>
                <div className="max-h-44 overflow-y-auto space-y-1.5">
                  {forecasts.map((fc) => (
                    <div
                      key={fc.id}
                      className="flex items-center justify-between rounded-lg border border-slate-100 bg-slate-50 px-3 py-1.5 text-xs"
                    >
                      <span>
                        <strong>{fc.forecast_date}</strong> &middot; {fc.shift_window}
                      </span>
                      <span className="text-slate-600">
                        {fc.predicted_patients} pts &rarr; {fc.required_physicians} MD /{" "}
                        {fc.required_nurses} RN
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            </div>

            {/* Staff Utilization & Overtime Caps */}
            <div className="lg:col-span-7 rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs space-y-3">
              <h2 className="flex items-center gap-1.5 text-sm font-bold text-slate-900">
                <Clock className="h-4 w-4 text-teal-600" />
                Department Clinicians, Certifications &amp; Overtime Limits
              </h2>
              <div className="grid gap-3 sm:grid-cols-2">
                {staff.map((st) => {
                  const pct = Math.min(
                    100,
                    Math.round((st.assigned_weekly_hours / st.max_weekly_hours) * 100)
                  );
                  return (
                    <div
                      key={st.id}
                      className="rounded-xl border border-slate-200 bg-slate-50/70 p-3 text-xs space-y-1.5"
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-bold text-slate-900">{st.full_name}</span>
                        <span className="rounded-full bg-slate-200 px-2 py-0.5 text-[10px] font-semibold uppercase text-slate-700">
                          {st.staff_role}
                        </span>
                      </div>
                      <div className="flex flex-wrap gap-1">
                        {st.certifications.map((c) => (
                          <span
                            key={c}
                            className="rounded bg-teal-100 px-1.5 py-0.5 text-[10px] font-medium text-teal-800"
                          >
                            {c}
                          </span>
                        ))}
                      </div>
                      <div className="pt-1">
                        <div className="flex justify-between text-[11px] text-slate-600 mb-1">
                          <span>Weekly Hours</span>
                          <span className="font-semibold">
                            {st.assigned_weekly_hours}h / {st.max_weekly_hours}h cap
                          </span>
                        </div>
                        <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-200">
                          <div
                            className={`h-full ${pct >= 90 ? "bg-amber-500" : "bg-teal-600"}`}
                            style={{ width: `${pct}%` }}
                          />
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>

          {/* Shift Schedule & Swap Request Modal */}
          <div className="grid gap-6 lg:grid-cols-12">
            <div className="lg:col-span-7 rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs space-y-3">
              <h2 className="flex items-center gap-1.5 text-sm font-bold text-slate-900">
                <CalendarClock className="h-4 w-4 text-indigo-600" />
                Active Shift Roster ({shifts.length})
              </h2>
              <div className="overflow-x-auto max-h-[340px]">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-slate-200 text-[11px] uppercase text-slate-500">
                    <tr>
                      <th className="py-2 pr-3">Date / Window</th>
                      <th className="py-2 pr-3">Clinician</th>
                      <th className="py-2 pr-3">Status</th>
                      <th className="py-2 text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {shifts.map((sh) => (
                      <tr key={sh.id}>
                        <td className="py-2 pr-3 whitespace-nowrap">
                          <div className="font-semibold text-slate-800">{sh.shift_date}</div>
                          <div className="text-[11px] text-slate-500">
                            {sh.shift_window} ({sh.hours}h)
                          </div>
                        </td>
                        <td className="py-2 pr-3">
                          <div className="font-semibold text-slate-900">{sh.staff_name}</div>
                          <div className="text-[11px] text-slate-500">{sh.staff_role}</div>
                        </td>
                        <td className="py-2 pr-3">
                          <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-semibold text-slate-700">
                            {sh.status}
                          </span>
                        </td>
                        <td className="py-2 text-right">
                          <button
                            type="button"
                            onClick={() => {
                              setSwapShiftId(sh.id);
                              const eligiblePeer = staff.find(
                                (st) => st.staff_role === sh.staff_role && st.id !== sh.staff_member_id
                              );
                              setSwapTargetId(eligiblePeer?.id || "");
                            }}
                            className="inline-flex items-center gap-1 rounded border border-slate-200 px-2 py-1 text-[11px] font-medium text-slate-700 hover:bg-slate-50"
                          >
                            <ArrowLeftRight className="h-3 w-3" /> Swap
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {swapShiftId && (
                <form
                  onSubmit={handleRequestSwap}
                  className="rounded-xl border border-indigo-200 bg-indigo-50/50 p-3 text-xs space-y-2"
                >
                  <div className="font-bold text-slate-900">Request Automated Shift Swap</div>
                  <div className="grid gap-2 sm:grid-cols-2">
                    <select
                      required
                      value={swapTargetId}
                      onChange={(e) => setSwapTargetId(e.target.value)}
                      className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5"
                    >
                      <option value="">Select replacement clinician...</option>
                      {staff.map((st) => (
                        <option key={st.id} value={st.id}>
                          {st.full_name} ({st.staff_role} &middot; {st.assigned_weekly_hours}/
                          {st.max_weekly_hours}h)
                        </option>
                      ))}
                    </select>
                    <input
                      required
                      placeholder="Reason for swap"
                      value={swapReason}
                      onChange={(e) => setSwapReason(e.target.value)}
                      className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5"
                    />
                  </div>
                  <div className="flex justify-end gap-2">
                    <button
                      type="button"
                      onClick={() => setSwapShiftId(null)}
                      className="rounded-lg border border-slate-300 bg-white px-3 py-1"
                    >
                      Cancel
                    </button>
                    <button
                      type="submit"
                      className="rounded-lg bg-indigo-600 px-3 py-1 font-semibold text-white"
                    >
                      Submit for Rule Check &amp; Approval
                    </button>
                  </div>
                </form>
              )}
            </div>

            {/* Shift-Swap Approval Queue */}
            <div className="lg:col-span-5 rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs space-y-3">
              <h2 className="flex items-center gap-1.5 text-sm font-bold text-slate-900">
                <ShieldCheck className="h-4 w-4 text-amber-600" />
                Shift-Swap Approval Queue ({swaps.length})
              </h2>
              <div className="space-y-2.5 max-h-[380px] overflow-y-auto">
                {swaps.length === 0 ? (
                  <p className="py-8 text-center text-xs text-slate-400">
                    No shift swap requests submitted yet. Click Swap on any shift to test rule
                    routing.
                  </p>
                ) : (
                  swaps.map((sw) => {
                    const elig = sw.eligibility_check;
                    return (
                      <div
                        key={sw.id}
                        className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs space-y-2"
                      >
                        <div className="flex items-start justify-between">
                          <div>
                            <div className="font-bold text-slate-900">
                              {sw.requesting_staff_name} &rarr; {sw.target_staff_name}
                            </div>
                            <div className="text-[11px] text-slate-500">
                              {sw.department} &middot; {sw.shift_date} ({sw.shift_window})
                            </div>
                          </div>
                          <span
                            className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                              sw.status === "approved"
                                ? "bg-emerald-100 text-emerald-800"
                                : sw.status === "pending_approval"
                                ? "bg-amber-100 text-amber-800"
                                : "bg-rose-100 text-rose-800"
                            }`}
                          >
                            {sw.status.replaceAll("_", " ")}
                          </span>
                        </div>

                        <div className="text-[11px] text-slate-600">Reason: {sw.reason}</div>
                        <div className="flex flex-wrap gap-1.5 text-[10px]">
                          <span
                            className={`rounded px-1.5 py-0.5 font-medium ${
                              elig.certifications_compatible
                                ? "bg-emerald-100 text-emerald-800"
                                : "bg-rose-100 text-rose-800"
                            }`}
                          >
                            Certs: {elig.certifications_compatible ? "Match" : "Mismatch"}
                          </span>
                          <span
                            className={`rounded px-1.5 py-0.5 font-medium ${
                              elig.within_overtime_limit
                                ? "bg-emerald-100 text-emerald-800"
                                : "bg-rose-100 text-rose-800"
                            }`}
                          >
                            Overtime:{" "}
                            {elig.within_overtime_limit ? "Within Cap" : "Exceeds Cap"}
                          </span>
                        </div>

                        {sw.status === "pending_approval" && (
                          <div className="flex justify-end gap-2 pt-1">
                            {policy?.can_approve_shift_swaps ? (
                              <>
                                <button
                                  type="button"
                                  onClick={() => void handleReviewSwap(sw.id, "rejected")}
                                  className="inline-flex items-center gap-1 rounded-md border border-rose-200 bg-white px-2.5 py-1 text-[11px] font-semibold text-rose-700 hover:bg-rose-50"
                                >
                                  <XCircle className="h-3 w-3" /> Reject
                                </button>
                                <button
                                  type="button"
                                  onClick={() => void handleReviewSwap(sw.id, "approved")}
                                  className="inline-flex items-center gap-1 rounded-md bg-emerald-600 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-emerald-700"
                                >
                                  <CheckCircle2 className="h-3 w-3" /> Approve Swap
                                </button>
                              </>
                            ) : (
                              <span className="text-[11px] text-amber-700">
                                Requires Physician / Ops Admin authority to approve
                              </span>
                            )}
                          </div>
                        )}
                      </div>
                    );
                  })
                )}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* TAB 3: N8N SCHEDULING EVENT LOG */}
      {activeTab === "events" && (
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-sm font-bold text-slate-900">
              <Workflow className="h-4 w-4 text-orange-500" />
              Module 2 n8n Automation Stream
            </h2>
            <span className="text-[11px] text-slate-500">
              Target: http://localhost:5678/webhook/appointment-scheduling
            </span>
          </div>

          {events.length === 0 ? (
            <p className="text-xs text-slate-500">No scheduling events emitted yet.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-200 text-[11px] uppercase text-slate-500">
                  <tr>
                    <th className="py-2 pr-4">Time</th>
                    <th className="py-2 pr-4">Event Type</th>
                    <th className="py-2 pr-4">Delivery</th>
                    <th className="py-2">Payload</th>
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
                              : "bg-amber-100 text-amber-800"
                          }`}
                        >
                          {ev.delivery_status}
                        </span>
                      </td>
                      <td className="py-2 text-slate-600">
                        {ev.response_body ||
                          JSON.stringify((ev.payload as Record<string, unknown>)?.data || {}).slice(
                            0,
                            120
                          )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
