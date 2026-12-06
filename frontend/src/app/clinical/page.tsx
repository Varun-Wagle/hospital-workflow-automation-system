"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  AlertOctagon,
  CheckCircle2,
  FileSignature,
  FlaskConical,
  Lock,
  Mic,
  MicOff,
  RefreshCw,
  Sparkles,
  Stethoscope,
  Workflow,
} from "lucide-react";
import { useAuth } from "@/components/AuthProvider";
import { api } from "@/lib/api";
import type { ClinicalNote, LabResult, WorkflowEvent } from "@/lib/types";

interface SpeechRecognitionLike {
  continuous: boolean;
  interimResults: boolean;
  lang: string;
  onresult: ((event: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null;
  onerror: (() => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
}

export default function ClinicalPage() {
  const { user, policy } = useAuth();
  const [activeTab, setActiveTab] = useState<"scribe" | "labs" | "events">("scribe");
  const [loading, setLoading] = useState(false);
  const [banner, setBanner] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [notes, setNotes] = useState<ClinicalNote[]>([]);
  const [selectedNoteId, setSelectedNoteId] = useState<string | null>(null);
  const [labs, setLabs] = useState<LabResult[]>([]);
  const [events, setEvents] = useState<WorkflowEvent[]>([]);

  // Ambient Scribe state
  const [patientName, setPatientName] = useState("Jordan Taylor");
  const [department, setDepartment] = useState("Internal Medicine");
  const [encounterType, setEncounterType] = useState<
    "outpatient_consult" | "urgent_triage" | "discharge"
  >("outpatient_consult");
  const [transcript, setTranscript] = useState(
    "Patient Jordan Taylor presents with mild shortness of breath and elevated home blood pressure readings. Vitals show BP 146/90, heart rate 88, temperature 98.6, SpO2 97%. Physical exam shows clear lungs bilaterally and no peripheral edema. Assessment is uncontrolled essential hypertension, clinically stable. Plan is to increase Lisinopril to 20 mg daily, order Basic Metabolic Panel, and follow up in 2 weeks."
  );
  const [isRecording, setIsRecording] = useState(false);
  const recognitionRef = useRef<SpeechRecognitionLike | null>(null);

  // Editable SOAP fields for selected draft note
  const [editSubj, setEditSubj] = useState("");
  const [editObj, setEditObj] = useState("");
  const [editAssess, setEditAssess] = useState("");
  const [editPlan, setEditPlan] = useState("");

  // Lab ingest state
  const [labPatient, setLabPatient] = useState("Jordan Taylor");
  const [labTest, setLabTest] = useState("Glucose");
  const [labValue, setLabValue] = useState("96");
  const [labUnit, setLabUnit] = useState("mg/dL");
  const [ackNotes, setAckNotes] = useState<Record<string, string>>({});

  const loadAll = useCallback(async () => {
    setLoading(true);
    try {
      if (policy?.can_view_clinical_notes) {
        const fetchedNotes = await api.listClinicalNotes();
        setNotes(fetchedNotes);
        if (fetchedNotes.length > 0 && !selectedNoteId) {
          setSelectedNoteId(fetchedNotes[0].id);
        }
      } else {
        setNotes([]);
      }

      if (
        policy?.can_view_clinical_notes ||
        policy?.can_manage_lab_routing ||
        user?.role === "patient"
      ) {
        setLabs(await api.listLabResults());
      } else {
        setLabs([]);
      }

      if (
        policy?.can_view_audit_logs ||
        policy?.can_view_clinical_notes ||
        policy?.can_manage_lab_routing
      ) {
        setEvents(await api.listClinicalEvents(25));
      } else {
        setEvents([]);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load clinical data");
    } finally {
      setLoading(false);
    }
  }, [policy, selectedNoteId, user]);

  useEffect(() => {
    if (user) {
      void loadAll();
    }
  }, [user, loadAll]);

  const selectedNote = notes.find((n) => n.id === selectedNoteId) || null;

  useEffect(() => {
    if (selectedNote) {
      setEditSubj(selectedNote.soap_subjective);
      setEditObj(selectedNote.soap_objective);
      setEditAssess(selectedNote.soap_assessment);
      setEditPlan(selectedNote.soap_plan);
    }
  }, [selectedNote]);

  const toggleMicDictation = () => {
    if (isRecording && recognitionRef.current) {
      recognitionRef.current.stop();
      setIsRecording(false);
      return;
    }

    const win = window as unknown as {
      SpeechRecognition?: new () => SpeechRecognitionLike;
      webkitSpeechRecognition?: new () => SpeechRecognitionLike;
    };
    const SpeechRec = win.SpeechRecognition || win.webkitSpeechRecognition;
    if (!SpeechRec) {
      setError("Web Speech API dictation is not supported in this browser; type or load a sample transcript.");
      return;
    }

    const rec = new SpeechRec();
    rec.continuous = true;
    rec.interimResults = false;
    rec.lang = "en-US";
    rec.onresult = (ev) => {
      let chunk = "";
      for (let i = 0; i < ev.results.length; i += 1) {
        chunk += ev.results[i][0].transcript + " ";
      }
      setTranscript(chunk.trim());
    };
    rec.onerror = () => setIsRecording(false);
    rec.onend = () => setIsRecording(false);
    recognitionRef.current = rec;
    rec.start();
    setIsRecording(true);
  };

  const handleGenerateSoap = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      const created = await api.createAmbientScribeNote({
        patient_name: patientName,
        department,
        encounter_type: encounterType,
        clinician_name: user?.full_name || "Attending Clinician",
        transcript,
      });
      setSelectedNoteId(created.id);
      setBanner(`Drafted SOAP note ${created.note_number} & discharge summary for ${created.patient_name}.`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to synthesize SOAP note");
    }
  };

  const handleSaveNoteEdits = async () => {
    if (!selectedNote) return;
    setError(null);
    try {
      await api.updateClinicalNote(selectedNote.id, {
        soap_subjective: editSubj,
        soap_objective: editObj,
        soap_assessment: editAssess,
        soap_plan: editPlan,
      });
      setBanner(`Saved edits to ${selectedNote.note_number}.`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update draft");
    }
  };

  const handleSignOff = async () => {
    if (!selectedNote) return;
    setError(null);
    try {
      const signed = await api.signClinicalNote(selectedNote.id);
      setBanner(`Signed & locked ${signed.note_number} by ${signed.signed_by_name}.`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sign-off failed");
    }
  };

  const submitLab = async (name: string, val: number, unit: string) => {
    setError(null);
    try {
      const created = await api.ingestLabResult({
        patient_name: labPatient,
        patient_email:
          labPatient.toLowerCase().includes("jordan") ? "jordan.taylor@example.com" : undefined,
        test_name: name,
        value: val,
        unit,
      });
      setBanner(
        created.severity === "critical"
          ? `CRITICAL ALERT: ${created.test_name} (${created.value} ${created.unit}) routed to Physician Alert Queue!`
          : `Normal ${created.test_name} (${created.value} ${created.unit}) auto-released to Patient Portal.`
      );
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Lab ingestion failed");
    }
  };

  const handleAckLab = async (labId: string, releaseToPortal: boolean) => {
    setError(null);
    try {
      const note = ackNotes[labId]?.trim() || "Reviewed by physician; clinical follow-up initiated.";
      await api.acknowledgeLabAlert(labId, {
        clinical_action_note: note,
        release_to_portal: releaseToPortal,
      });
      setBanner("Critical lab alert acknowledged and logged.");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to acknowledge alert");
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-900">
            Module 4: Clinical Documentation &amp; Triage Support
          </h1>
          <p className="text-xs text-slate-500">
            Ambient speech-to-text SOAP scribing with physician sign-off, and automated critical vs.
            normal lab routing to the patient portal.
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
          onClick={() => setActiveTab("scribe")}
          className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-semibold transition ${
            activeTab === "scribe"
              ? "bg-rose-600 text-white"
              : "bg-white text-slate-600 border border-slate-200 hover:bg-slate-50"
          }`}
        >
          <Stethoscope className="h-3.5 w-3.5" />
          Ambient Clinical Scribing &amp; SOAP
        </button>
        <button
          type="button"
          onClick={() => setActiveTab("labs")}
          className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-semibold transition ${
            activeTab === "labs"
              ? "bg-rose-600 text-white"
              : "bg-white text-slate-600 border border-slate-200 hover:bg-slate-50"
          }`}
        >
          <FlaskConical className="h-3.5 w-3.5" />
          Lab &amp; Diagnostic Routing ({labs.length})
        </button>
        <button
          type="button"
          onClick={() => setActiveTab("events")}
          className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-semibold transition ${
            activeTab === "events"
              ? "bg-rose-600 text-white"
              : "bg-white text-slate-600 border border-slate-200 hover:bg-slate-50"
          }`}
        >
          <Workflow className="h-3.5 w-3.5" />
          n8n Clinical Stream ({events.length})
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

      {/* TAB 1: AMBIENT CLINICAL SCRIBING */}
      {activeTab === "scribe" && (
        <div>
          {!policy?.can_view_clinical_notes ? (
            <div className="flex items-center gap-2 rounded-xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900">
              <Lock className="h-4 w-4 shrink-0" />
              Active role (<strong>{policy?.display_name}</strong>) does not have clinical note
              authority (`can_view_clinical_notes`). Switch to Triage Nurse, Attending Physician,
              or CMIO / Super Admin.
            </div>
          ) : (
            <div className="grid gap-6 lg:grid-cols-12">
              {/* Left: Consultation Dictation & Note List */}
              <div className="lg:col-span-5 space-y-4">
                {user?.role !== "patient" && (
                  <form
                    onSubmit={handleGenerateSoap}
                    className="rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs space-y-3 text-xs"
                  >
                    <div className="flex items-center justify-between">
                      <h2 className="flex items-center gap-1.5 text-sm font-bold text-slate-900">
                        <Sparkles className="h-4 w-4 text-rose-600" />
                        Ambient Consultation Recorder
                      </h2>
                      <button
                        type="button"
                        onClick={toggleMicDictation}
                        className={`inline-flex items-center gap-1 rounded-lg px-2.5 py-1 font-semibold ${
                          isRecording
                            ? "bg-rose-600 text-white animate-pulse"
                            : "border border-slate-300 bg-white text-slate-700 hover:bg-slate-50"
                        }`}
                      >
                        {isRecording ? <MicOff className="h-3.5 w-3.5" /> : <Mic className="h-3.5 w-3.5" />}
                        {isRecording ? "Stop Mic" : "Live Dictate"}
                      </button>
                    </div>

                    <div className="grid grid-cols-2 gap-2">
                      <input
                        required
                        placeholder="Patient Name"
                        value={patientName}
                        onChange={(e) => setPatientName(e.target.value)}
                        className="rounded-lg border border-slate-300 px-2.5 py-1.5"
                      />
                      <select
                        value={encounterType}
                        onChange={(e) =>
                          setEncounterType(
                            e.target.value as "outpatient_consult" | "urgent_triage" | "discharge"
                          )
                        }
                        className="rounded-lg border border-slate-300 px-2 py-1.5"
                      >
                        <option value="outpatient_consult">Outpatient Consult</option>
                        <option value="urgent_triage">Urgent Triage</option>
                        <option value="discharge">Hospital Discharge</option>
                      </select>
                    </div>

                    <input
                      required
                      placeholder="Department"
                      value={department}
                      onChange={(e) => setDepartment(e.target.value)}
                      className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5"
                    />

                    <textarea
                      rows={5}
                      required
                      value={transcript}
                      onChange={(e) => setTranscript(e.target.value)}
                      className="w-full rounded-lg border border-slate-300 p-2.5"
                    />

                    <button
                      type="submit"
                      className="w-full rounded-lg bg-rose-600 py-2 font-semibold text-white hover:bg-rose-700"
                    >
                      Draft SOAP Note &amp; Discharge Summary
                    </button>
                  </form>
                )}

                <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs space-y-2">
                  <h3 className="text-xs font-bold uppercase tracking-wider text-slate-500">
                    Clinical Encounters ({notes.length})
                  </h3>
                  <div className="space-y-2 max-h-[300px] overflow-y-auto">
                    {notes.map((n) => (
                      <div
                        key={n.id}
                        onClick={() => setSelectedNoteId(n.id)}
                        className={`cursor-pointer rounded-xl border p-3 text-xs transition ${
                          n.id === selectedNoteId
                            ? "border-rose-500 bg-rose-50/40"
                            : "border-slate-200 hover:border-slate-300"
                        }`}
                      >
                        <div className="flex items-center justify-between">
                          <span className="font-bold text-slate-900">{n.patient_name}</span>
                          <span
                            className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                              n.status === "signed"
                                ? "bg-emerald-100 text-emerald-800"
                                : "bg-amber-100 text-amber-800"
                            }`}
                          >
                            {n.status.replaceAll("_", " ")}
                          </span>
                        </div>
                        <div className="mt-0.5 text-[11px] text-slate-500">
                          <span className="font-mono">{n.note_number}</span> &middot; {n.department}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              {/* Right: Structured SOAP Editor & Discharge Summary */}
              <div className="lg:col-span-7">
                {selectedNote ? (
                  <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs space-y-4 text-xs">
                    <div className="flex flex-wrap items-start justify-between gap-2 border-b border-slate-100 pb-3">
                      <div>
                        <div className="flex items-center gap-2">
                          <span className="font-mono text-sm font-bold text-slate-900">
                            {selectedNote.note_number}
                          </span>
                          <span className="font-bold text-slate-800">
                            {selectedNote.patient_name}
                          </span>
                        </div>
                        <div className="text-[11px] text-slate-500">
                          {selectedNote.department} &middot; {selectedNote.clinician_name}
                          {selectedNote.signed_by_name
                            ? ` · Signed by ${selectedNote.signed_by_name}`
                            : ""}
                        </div>
                      </div>

                      <div className="flex items-center gap-2">
                        {selectedNote.status !== "signed" && user?.role !== "patient" && (
                          <button
                            type="button"
                            onClick={() => void handleSaveNoteEdits()}
                            className="rounded-lg border border-slate-300 px-3 py-1.5 font-semibold text-slate-700 hover:bg-slate-50"
                          >
                            Save Draft
                          </button>
                        )}
                        {selectedNote.status !== "signed" && policy?.can_sign_clinical_notes && (
                          <button
                            type="button"
                            onClick={() => void handleSignOff()}
                            className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-3.5 py-1.5 font-semibold text-white hover:bg-emerald-700"
                          >
                            <FileSignature className="h-3.5 w-3.5" />
                            Physician Sign-Off
                          </button>
                        )}
                        {selectedNote.status !== "signed" && !policy?.can_sign_clinical_notes && (
                          <span className="rounded-lg bg-amber-50 px-2.5 py-1 text-[11px] text-amber-800 border border-amber-200">
                            Awaiting Physician Sign-Off
                          </span>
                        )}
                      </div>
                    </div>

                    {Object.keys(selectedNote.vitals || {}).length > 0 && (
                      <div className="flex flex-wrap gap-2">
                        {Object.entries(selectedNote.vitals).map(([k, v]) => (
                          <span
                            key={k}
                            className="rounded-lg bg-slate-100 px-2.5 py-1 text-[11px] font-medium text-slate-800"
                          >
                            <strong>{k.replaceAll("_", " ")}:</strong> {v}
                          </span>
                        ))}
                      </div>
                    )}

                    <div className="grid gap-3 sm:grid-cols-2">
                      <div>
                        <label className="mb-1 block font-bold text-slate-700">S — Subjective</label>
                        <textarea
                          rows={3}
                          disabled={selectedNote.status === "signed"}
                          value={editSubj}
                          onChange={(e) => setEditSubj(e.target.value)}
                          className="w-full rounded-lg border border-slate-300 p-2 disabled:bg-slate-50"
                        />
                      </div>
                      <div>
                        <label className="mb-1 block font-bold text-slate-700">O — Objective</label>
                        <textarea
                          rows={3}
                          disabled={selectedNote.status === "signed"}
                          value={editObj}
                          onChange={(e) => setEditObj(e.target.value)}
                          className="w-full rounded-lg border border-slate-300 p-2 disabled:bg-slate-50"
                        />
                      </div>
                      <div>
                        <label className="mb-1 block font-bold text-slate-700">A — Assessment</label>
                        <textarea
                          rows={3}
                          disabled={selectedNote.status === "signed"}
                          value={editAssess}
                          onChange={(e) => setEditAssess(e.target.value)}
                          className="w-full rounded-lg border border-slate-300 p-2 disabled:bg-slate-50"
                        />
                      </div>
                      <div>
                        <label className="mb-1 block font-bold text-slate-700">P — Plan</label>
                        <textarea
                          rows={3}
                          disabled={selectedNote.status === "signed"}
                          value={editPlan}
                          onChange={(e) => setEditPlan(e.target.value)}
                          className="w-full rounded-lg border border-slate-300 p-2 disabled:bg-slate-50"
                        />
                      </div>
                    </div>

                    <div className="rounded-xl border border-teal-200 bg-teal-50/50 p-3 space-y-1">
                      <div className="font-bold text-teal-900">Patient Discharge Summary</div>
                      <div>{selectedNote.discharge_summary.visit_summary}</div>
                      <div className="text-slate-600">
                        <strong>Care Plan:</strong>{" "}
                        {selectedNote.discharge_summary.medication_and_care_plan}
                      </div>
                      <div className="text-rose-700">
                        <strong>Warning Signs:</strong>{" "}
                        {selectedNote.discharge_summary.warning_signs}
                      </div>
                    </div>
                  </div>
                ) : (
                  <div className="rounded-2xl border border-dashed border-slate-200 bg-white p-10 text-center text-xs text-slate-500">
                    No clinical notes available for this role.
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB 2: LAB & DIAGNOSTIC ROUTING */}
      {activeTab === "labs" && (
        <div className="grid gap-6 lg:grid-cols-12">
          {policy?.can_manage_lab_routing && (
            <div className="lg:col-span-4 rounded-2xl border border-slate-200 bg-white p-4 shadow-2xs space-y-4 text-xs h-fit">
              <h2 className="text-sm font-bold text-slate-900">Ingest Diagnostic Lab Result</h2>
              <div className="space-y-2.5">
                <input
                  value={labPatient}
                  onChange={(e) => setLabPatient(e.target.value)}
                  placeholder="Patient Name"
                  className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5"
                />
                <div className="grid grid-cols-3 gap-2">
                  <select
                    value={labTest}
                    onChange={(e) => setLabTest(e.target.value)}
                    className="col-span-2 rounded-lg border border-slate-300 px-2 py-1.5"
                  >
                    <option value="Glucose">Glucose (mg/dL)</option>
                    <option value="Potassium">Potassium (mmol/L)</option>
                    <option value="Troponin I">Troponin I (ng/mL)</option>
                    <option value="Hemoglobin">Hemoglobin (g/dL)</option>
                    <option value="WBC">WBC (K/uL)</option>
                    <option value="Lactate">Lactate (mmol/L)</option>
                  </select>
                  <input
                    type="number"
                    step="0.01"
                    value={labValue}
                    onChange={(e) => setLabValue(e.target.value)}
                    className="rounded-lg border border-slate-300 px-2 py-1.5"
                  />
                </div>
                <input
                  value={labUnit}
                  onChange={(e) => setLabUnit(e.target.value)}
                  placeholder="Unit"
                  className="w-full rounded-lg border border-slate-300 px-2.5 py-1.5"
                />
                <button
                  type="button"
                  onClick={() => void submitLab(labTest, Number(labValue), labUnit)}
                  className="w-full rounded-lg bg-slate-900 py-2 font-semibold text-white hover:bg-slate-800"
                >
                  Evaluate &amp; Auto-Route Lab
                </button>
              </div>

              <div className="border-t border-slate-100 pt-3 space-y-2">
                <div className="text-[11px] font-semibold text-slate-500">Quick Triage Presets</div>
                <button
                  type="button"
                  onClick={() => void submitLab("Glucose", 95, "mg/dL")}
                  className="w-full rounded-lg border border-emerald-200 bg-emerald-50 py-1.5 font-semibold text-emerald-800 hover:bg-emerald-100"
                >
                  Normal Glucose (95) &rarr; Patient Portal
                </button>
                <button
                  type="button"
                  onClick={() => void submitLab("Potassium", 6.7, "mmol/L")}
                  className="w-full rounded-lg border border-rose-200 bg-rose-50 py-1.5 font-semibold text-rose-800 hover:bg-rose-100"
                >
                  Critical Potassium (6.7) &rarr; Physician Alert
                </button>
              </div>
            </div>
          )}

          <div
            className={`${
              policy?.can_manage_lab_routing ? "lg:col-span-8" : "lg:col-span-12"
            } space-y-3`}
          >
            <h2 className="text-sm font-bold text-slate-900">
              {user?.role === "patient"
                ? "Your Patient Portal Lab Results (Plain-Language Explanations)"
                : `Lab Triage & Portal Routing Feed (${labs.length})`}
            </h2>
            {labs.map((lab) => (
              <div
                key={lab.id}
                className={`rounded-2xl border bg-white p-4 shadow-2xs text-xs space-y-2 ${
                  lab.severity === "critical" && !lab.critical_acknowledged
                    ? "border-rose-400 bg-rose-50/30"
                    : "border-slate-200"
                }`}
              >
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <div className="flex items-center gap-2">
                      {lab.severity === "critical" && (
                        <AlertOctagon className="h-4 w-4 text-rose-600" />
                      )}
                      <span className="font-bold text-slate-900">
                        {lab.test_name}: {lab.value} {lab.unit}
                      </span>
                      <span className="text-slate-500">
                        (Ref: {lab.reference_low}–{lab.reference_high} {lab.unit})
                      </span>
                    </div>
                    <div className="text-[11px] text-slate-500">
                      {lab.patient_name} &middot; {lab.test_panel} &middot; {lab.accession_number}
                    </div>
                  </div>

                  <div className="flex items-center gap-2">
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold uppercase ${
                        lab.severity === "critical"
                          ? "bg-rose-600 text-white"
                          : lab.severity === "abnormal"
                          ? "bg-amber-100 text-amber-900"
                          : "bg-emerald-100 text-emerald-800"
                      }`}
                    >
                      {lab.severity}
                    </span>
                    <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[10px] font-semibold text-slate-700">
                      {lab.portal_released ? "Released to Portal" : "Physician Queue"}
                    </span>
                  </div>
                </div>

                <div className="rounded-xl bg-slate-50 p-3 text-slate-700">
                  {lab.plain_language_summary}
                </div>

                {lab.critical_acknowledged && (
                  <div className="text-[11px] text-emerald-800">
                    Acknowledged by <strong>{lab.acknowledged_by_name}</strong>:{" "}
                    {lab.clinical_action_note}
                  </div>
                )}

                {lab.severity !== "normal" &&
                  !lab.critical_acknowledged &&
                  policy?.can_manage_lab_routing && (
                    <div className="flex flex-wrap items-center gap-2 pt-1">
                      <input
                        placeholder="Clinical action note (e.g. Ordered stat repeat & ECG)..."
                        value={ackNotes[lab.id] || ""}
                        onChange={(e) =>
                          setAckNotes((prev) => ({ ...prev, [lab.id]: e.target.value }))
                        }
                        className="flex-1 rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs"
                      />
                      <button
                        type="button"
                        onClick={() => void handleAckLab(lab.id, false)}
                        className="rounded-lg bg-rose-600 px-3 py-1.5 font-semibold text-white hover:bg-rose-700"
                      >
                        Acknowledge Alert
                      </button>
                    </div>
                  )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* TAB 3: N8N STREAM */}
      {activeTab === "events" && (
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-sm font-bold text-slate-900">
              <Workflow className="h-4 w-4 text-orange-500" />
              Module 4 n8n Clinical &amp; Triage Automation Stream
            </h2>
            <span className="text-[11px] text-slate-500">
              Target: http://localhost:5678/webhook/clinical-triage
            </span>
          </div>
          {events.length === 0 ? (
            <p className="text-xs text-slate-500">No clinical triage events emitted yet.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-200 text-[11px] uppercase text-slate-500">
                  <tr>
                    <th className="py-2 pr-4">Time</th>
                    <th className="py-2 pr-4">Event Type</th>
                    <th className="py-2 pr-4">Delivery</th>
                    <th className="py-2">Summary</th>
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
