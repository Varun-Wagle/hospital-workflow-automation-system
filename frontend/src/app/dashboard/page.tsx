"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  Activity,
  AlertOctagon,
  AlertTriangle,
  ArrowRight,
  BedDouble,
  CalendarClock,
  ClipboardCheck,
  CreditCard,
  Info,
  Lock,
  Pause,
  Play,
  RefreshCw,
  ShieldCheck,
  Stethoscope,
  Workflow,
} from "lucide-react";
import { useAuth } from "@/components/AuthProvider";
import { api } from "@/lib/api";
import type { LiveDashboardSnapshot } from "@/lib/types";

function LockedModuleCard({
  title,
  permission,
  icon: Icon,
}: {
  title: string;
  permission?: string;
  icon: React.ComponentType<{ className?: string }>;
}) {
  return (
    <div className="flex flex-col justify-between rounded-2xl border border-amber-200 bg-amber-50/50 p-5 text-xs">
      <div>
        <div className="mb-3 flex items-center justify-between">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-amber-100 text-amber-800">
            <Icon className="h-4 w-4" />
          </div>
          <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2.5 py-0.5 text-[10px] font-bold text-amber-900">
            <Lock className="h-3 w-3" /> Restricted
          </span>
        </div>
        <h3 className="text-sm font-bold text-slate-900">{title}</h3>
        <p className="mt-1.5 text-amber-900">
          Hidden under your current role authority policy.
        </p>
        {permission && (
          <p className="mt-1 font-mono text-[11px] text-amber-700">Requires: {permission}</p>
        )}
      </div>
      <Link
        href="/authority"
        className="mt-4 inline-flex items-center gap-1 font-semibold text-amber-900 hover:underline"
      >
        Review Authority Matrix <ArrowRight className="h-3.5 w-3.5" />
      </Link>
    </div>
  );
}

export default function LiveDashboardPage() {
  const { user } = useAuth();
  const [snapshot, setSnapshot] = useState<LiveDashboardSnapshot | null>(null);
  const [autoRefresh, setAutoRefresh] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchSnapshot = useCallback(async () => {
    setLoading(true);
    try {
      const data = await api.getLiveDashboard();
      setSnapshot(data);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load live dashboard");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (user) {
      void fetchSnapshot();
    }
  }, [user, fetchSnapshot]);

  useEffect(() => {
    if (!user || !autoRefresh) return;
    const timer = setInterval(() => {
      void fetchSnapshot();
    }, 5000);
    return () => clearInterval(timer);
  }, [user, autoRefresh, fetchSnapshot]);

  const mods = snapshot?.modules;
  const intake = mods?.intake;
  const sched = mods?.scheduling;
  const billing = mods?.billing;
  const clinical = mods?.clinical;
  const ops = mods?.operations;

  const bedsTotal = Number(ops?.beds_total || 0);
  const bedsAvail = Number(ops?.beds_available || 0);
  const bedsOcc = Number(ops?.beds_occupied || 0);
  const bedsClean = Number(ops?.beds_cleaning || 0);

  return (
    <div className="space-y-6">
      {/* Command Center Header */}
      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-100 px-2.5 py-0.5 text-[11px] font-bold text-emerald-800">
                <span
                  className={`h-2 w-2 rounded-full ${
                    autoRefresh ? "bg-emerald-600 animate-pulse" : "bg-slate-400"
                  }`}
                />
                {autoRefresh ? "LIVE · 5s Auto-Refresh" : "PAUSED"}
              </span>
              {snapshot && (
                <span className="text-[11px] text-slate-500">
                  Updated {new Date(snapshot.generated_at).toLocaleTimeString()}
                </span>
              )}
            </div>
            <h1 className="mt-1.5 text-xl font-bold text-slate-900">
              Hospital Live Operations Command Center
            </h1>
            <p className="text-xs text-slate-500">
              Unified real-time telemetry across Intake, Scheduling, Revenue Cycle, Clinical
              Triage, and Facility Operations — dynamically filtered by your role&apos;s authority
              level.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {snapshot && (
              <div className="rounded-xl border border-teal-200 bg-teal-50/70 px-3 py-1.5 text-xs">
                <span className="font-semibold text-teal-900">{snapshot.viewer.display_name}</span>{" "}
                <span className="font-mono text-teal-700">
                  (Lvl {snapshot.viewer.authority_level})
                </span>
              </div>
            )}
            <Link
              href="/authority"
              className="inline-flex items-center gap-1.5 rounded-lg border border-amber-300 bg-amber-50 px-3 py-1.5 text-xs font-semibold text-amber-900 hover:bg-amber-100"
            >
              <ShieldCheck className="h-3.5 w-3.5" />
              Configure Authority
            </Link>
            <button
              type="button"
              onClick={() => setAutoRefresh((v) => !v)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
            >
              {autoRefresh ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
              {autoRefresh ? "Pause" : "Resume"}
            </button>
            <button
              type="button"
              onClick={() => void fetchSnapshot()}
              className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-800"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
              Refresh
            </button>
          </div>
        </div>
      </section>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs text-rose-700">
          {error}
        </div>
      )}

      {/* Priority Cross-Module Alerts */}
      {snapshot && snapshot.alerts.length > 0 && (
        <section className="space-y-2">
          <h2 className="text-xs font-bold uppercase tracking-wider text-slate-500">
            Role-Authorized Priority Alerts ({snapshot.alerts.length})
          </h2>
          <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
            {snapshot.alerts.map((al) => (
              <Link
                key={al.id}
                href={al.href}
                className={`flex items-start justify-between gap-2 rounded-xl border p-3 text-xs transition hover:shadow-xs ${
                  al.severity === "critical"
                    ? "border-rose-300 bg-rose-50 text-rose-900"
                    : al.severity === "warning"
                    ? "border-amber-300 bg-amber-50 text-amber-900"
                    : "border-cyan-200 bg-cyan-50 text-cyan-900"
                }`}
              >
                <div className="flex items-start gap-2">
                  {al.severity === "critical" ? (
                    <AlertOctagon className="h-4 w-4 shrink-0 text-rose-600 mt-0.5" />
                  ) : al.severity === "warning" ? (
                    <AlertTriangle className="h-4 w-4 shrink-0 text-amber-600 mt-0.5" />
                  ) : (
                    <Info className="h-4 w-4 shrink-0 text-cyan-700 mt-0.5" />
                  )}
                  <div>
                    <div className="text-[10px] font-bold uppercase opacity-75">{al.module}</div>
                    <div className="font-semibold">{al.title}</div>
                  </div>
                </div>
                <ArrowRight className="h-3.5 w-3.5 shrink-0 mt-1" />
              </Link>
            ))}
          </div>
        </section>
      )}

      {/* 5-Module Live KPI Grid */}
      {snapshot && (
        <section className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {/* Mod 1 */}
          {intake?.authorized ? (
            <div className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs text-xs">
              <div>
                <div className="mb-3 flex items-center justify-between">
                  <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-teal-600 text-white">
                    <ClipboardCheck className="h-4 w-4" />
                  </div>
                  <span className="rounded-full bg-teal-50 px-2.5 py-0.5 text-[10px] font-bold text-teal-800">
                    Module 1
                  </span>
                </div>
                <h3 className="text-sm font-bold text-slate-900">Patient Intake &amp; EHR</h3>
                <div className="mt-3 grid grid-cols-2 gap-2">
                  <div className="rounded-lg bg-slate-50 p-2">
                    <div className="text-slate-400">Pre-Checked-In</div>
                    <div className="text-lg font-bold text-slate-900">
                      {String(intake.pre_checked_in ?? 0)}
                    </div>
                  </div>
                  <div className="rounded-lg bg-slate-50 p-2">
                    <div className="text-slate-400">Checked-In</div>
                    <div className="text-lg font-bold text-emerald-700">
                      {String(intake.checked_in ?? 0)}
                    </div>
                  </div>
                  <div className="rounded-lg bg-slate-50 p-2">
                    <div className="text-slate-400">OCR Pending Review</div>
                    <div className="text-base font-bold text-amber-700">
                      {String(intake.ocr_pending_review ?? 0)}
                    </div>
                  </div>
                  <div className="rounded-lg bg-slate-50 p-2">
                    <div className="text-slate-400">FHIR Synced</div>
                    <div className="text-base font-bold text-teal-700">
                      {String(intake.ehr_synced_patients ?? 0)}
                    </div>
                  </div>
                </div>
              </div>
              <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3">
                <Link href="/intake" className="font-semibold text-teal-700 hover:underline">
                  Intake Console &rarr;
                </Link>
                <Link href="/checkin" className="font-medium text-slate-500 hover:underline">
                  Mobile Check-In
                </Link>
              </div>
            </div>
          ) : (
            <LockedModuleCard
              title="Module 1: Patient Intake & EHR"
              permission={intake?.required_permission}
              icon={ClipboardCheck}
            />
          )}

          {/* Mod 2 */}
          {sched?.authorized ? (
            <div className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs text-xs">
              <div>
                <div className="mb-3 flex items-center justify-between">
                  <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-cyan-600 text-white">
                    <CalendarClock className="h-4 w-4" />
                  </div>
                  <span className="rounded-full bg-cyan-50 px-2.5 py-0.5 text-[10px] font-bold text-cyan-800">
                    Module 2
                  </span>
                </div>
                <h3 className="text-sm font-bold text-slate-900">Scheduling &amp; Rostering</h3>
                <div className="mt-3 grid grid-cols-2 gap-2">
                  <div className="rounded-lg bg-slate-50 p-2">
                    <div className="text-slate-400">Confirmed / Reminded</div>
                    <div className="text-lg font-bold text-slate-900">
                      {String(sched.confirmed ?? 0)} / {String(sched.reminded ?? 0)}
                    </div>
                  </div>
                  <div className="rounded-lg bg-slate-50 p-2">
                    <div className="text-slate-400">Waitlist Waiting</div>
                    <div className="text-lg font-bold text-cyan-700">
                      {String(sched.waitlist_waiting ?? 0)}
                    </div>
                  </div>
                  <div className="rounded-lg bg-slate-50 p-2">
                    <div className="text-slate-400">Rostered Shifts</div>
                    <div className="text-base font-bold text-slate-900">
                      {String(sched.scheduled_shifts ?? 0)}
                    </div>
                  </div>
                  <div className="rounded-lg bg-slate-50 p-2">
                    <div className="text-slate-400">Pending Swaps</div>
                    <div className="text-base font-bold text-amber-700">
                      {String(sched.pending_shift_swaps ?? 0)}
                    </div>
                  </div>
                </div>
              </div>
              <div className="mt-4 border-t border-slate-100 pt-3">
                <Link href="/scheduling" className="font-semibold text-cyan-700 hover:underline">
                  Open Scheduling &amp; Roster &rarr;
                </Link>
              </div>
            </div>
          ) : (
            <LockedModuleCard
              title="Module 2: Scheduling & Rostering"
              permission={sched?.required_permission}
              icon={CalendarClock}
            />
          )}

          {/* Mod 3 */}
          {billing?.authorized ? (
            <div className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs text-xs">
              <div>
                <div className="mb-3 flex items-center justify-between">
                  <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-600 text-white">
                    <CreditCard className="h-4 w-4" />
                  </div>
                  <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-[10px] font-bold text-indigo-800">
                    Module 3
                  </span>
                </div>
                <h3 className="text-sm font-bold text-slate-900">Revenue Cycle &amp; Billing</h3>
                <div className="mt-3 grid grid-cols-2 gap-2">
                  <div className="rounded-lg bg-slate-50 p-2">
                    <div className="text-slate-400">Active Eligibility</div>
                    <div className="text-lg font-bold text-emerald-700">
                      {String(billing.eligibility_active ?? 0)}
                    </div>
                  </div>
                  <div className="rounded-lg bg-slate-50 p-2">
                    <div className="text-slate-400">Prior Auth Approved</div>
                    <div className="text-lg font-bold text-indigo-700">
                      {String(billing.prior_auth_approved ?? 0)}
                    </div>
                  </div>
                  <div className="rounded-lg bg-slate-50 p-2">
                    <div className="text-slate-400">Claims Scrub Failed</div>
                    <div className="text-base font-bold text-rose-700">
                      {billing.can_view_claims ? String(billing.claims_scrub_failed ?? 0) : "Masked"}
                    </div>
                  </div>
                  <div className="rounded-lg bg-slate-50 p-2">
                    <div className="text-slate-400">Claims Total Value</div>
                    <div className="text-base font-bold text-slate-900">
                      {billing.can_view_claims
                        ? `$${Number(billing.claims_total_value ?? 0).toFixed(0)}`
                        : "Masked"}
                    </div>
                  </div>
                </div>
              </div>
              <div className="mt-4 border-t border-slate-100 pt-3">
                <Link href="/billing" className="font-semibold text-indigo-700 hover:underline">
                  Open Billing &amp; Scrubber &rarr;
                </Link>
              </div>
            </div>
          ) : (
            <LockedModuleCard
              title="Module 3: Revenue Cycle & Billing"
              permission={billing?.required_permission}
              icon={CreditCard}
            />
          )}

          {/* Mod 4 */}
          {clinical?.authorized ? (
            <div className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs text-xs">
              <div>
                <div className="mb-3 flex items-center justify-between">
                  <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-rose-600 text-white">
                    <Stethoscope className="h-4 w-4" />
                  </div>
                  <span className="rounded-full bg-rose-50 px-2.5 py-0.5 text-[10px] font-bold text-rose-800">
                    Module 4
                  </span>
                </div>
                <h3 className="text-sm font-bold text-slate-900">Clinical SOAP &amp; Labs</h3>
                <div className="mt-3 grid grid-cols-2 gap-2">
                  <div className="rounded-lg bg-slate-50 p-2">
                    <div className="text-slate-400">SOAP Pending Sign</div>
                    <div className="text-lg font-bold text-amber-700">
                      {String(clinical.notes_pending_review ?? 0)}
                    </div>
                  </div>
                  <div className="rounded-lg bg-slate-50 p-2">
                    <div className="text-slate-400">Signed Notes</div>
                    <div className="text-lg font-bold text-emerald-700">
                      {String(clinical.notes_signed ?? 0)}
                    </div>
                  </div>
                  <div className="rounded-lg bg-slate-50 p-2">
                    <div className="text-slate-400">Unack Critical Labs</div>
                    <div className="text-base font-bold text-rose-700">
                      {String(clinical.critical_labs_unacknowledged ?? 0)}
                    </div>
                  </div>
                  <div className="rounded-lg bg-slate-50 p-2">
                    <div className="text-slate-400">Portal Normal Labs</div>
                    <div className="text-base font-bold text-teal-700">
                      {String(clinical.normal_labs_portal_released ?? 0)}
                    </div>
                  </div>
                </div>
              </div>
              <div className="mt-4 border-t border-slate-100 pt-3">
                <Link href="/clinical" className="font-semibold text-rose-700 hover:underline">
                  Open Clinical &amp; Lab Triage &rarr;
                </Link>
              </div>
            </div>
          ) : (
            <LockedModuleCard
              title="Module 4: Clinical SOAP & Labs"
              permission={clinical?.required_permission}
              icon={Stethoscope}
            />
          )}

          {/* Mod 5 */}
          {ops?.authorized ? (
            <div className="flex flex-col justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs text-xs md:col-span-2">
              <div>
                <div className="mb-3 flex items-center justify-between">
                  <div className="flex items-center gap-2.5">
                    <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-emerald-700 text-white">
                      <BedDouble className="h-4 w-4" />
                    </div>
                    <div>
                      <h3 className="text-sm font-bold text-slate-900">
                        Module 5: Bed Availability, Supply Chain &amp; Compliance
                      </h3>
                      <p className="text-[11px] text-slate-500">
                        Live bed capacity, EVS turnovers, par-level POs, and cold-chain/gas audits
                      </p>
                    </div>
                  </div>
                  <span className="rounded-full bg-emerald-50 px-2.5 py-0.5 text-[10px] font-bold text-emerald-800">
                    Module 5
                  </span>
                </div>

                {/* Live Bed Capacity Bar */}
                {bedsTotal > 0 && (
                  <div className="mb-3 space-y-1.5 rounded-xl bg-slate-50 p-3">
                    <div className="flex justify-between text-[11px] font-semibold">
                      <span>Real-Time Bed Capacity ({bedsTotal} beds)</span>
                      <span>
                        {bedsAvail} Available &middot; {bedsOcc} Occupied &middot; {bedsClean}{" "}
                        Cleaning
                      </span>
                    </div>
                    <div className="flex h-2.5 w-full overflow-hidden rounded-full bg-slate-200">
                      <div
                        className="bg-emerald-500"
                        style={{ width: `${(bedsAvail / bedsTotal) * 100}%` }}
                      />
                      <div
                        className="bg-indigo-500"
                        style={{ width: `${(bedsOcc / bedsTotal) * 100}%` }}
                      />
                      <div
                        className="bg-amber-500"
                        style={{ width: `${(bedsClean / bedsTotal) * 100}%` }}
                      />
                    </div>
                  </div>
                )}

                <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
                  <div className="rounded-lg bg-slate-50 p-2">
                    <div className="text-slate-400">EVS Pending</div>
                    <div className="text-base font-bold text-amber-700">
                      {String(ops.evs_pending_tasks ?? 0)}
                    </div>
                  </div>
                  <div className="rounded-lg bg-slate-50 p-2">
                    <div className="text-slate-400">Low-Stock SKUs</div>
                    <div className="text-base font-bold text-amber-700">
                      {String(ops.inventory_below_par ?? 0)}
                    </div>
                  </div>
                  <div className="rounded-lg bg-slate-50 p-2">
                    <div className="text-slate-400">Open POs</div>
                    <div className="text-base font-bold text-indigo-700">
                      {String(ops.open_purchase_orders ?? 0)}
                    </div>
                  </div>
                  <div className="rounded-lg bg-slate-50 p-2">
                    <div className="text-slate-400">Compliance Excursions</div>
                    <div className="text-base font-bold text-rose-700">
                      {String(ops.compliance_excursions ?? 0)}
                    </div>
                  </div>
                </div>
              </div>
              <div className="mt-4 border-t border-slate-100 pt-3">
                <Link href="/operations" className="font-semibold text-emerald-700 hover:underline">
                  Open Operations &amp; Bed Board &rarr;
                </Link>
              </div>
            </div>
          ) : (
            <LockedModuleCard
              title="Module 5: Facility Operations"
              permission={ops?.required_permission}
              icon={BedDouble}
            />
          )}
        </section>
      )}

      {/* Cross-Module n8n Automation Telemetry */}
      {snapshot && (
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-2xs">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <h2 className="flex items-center gap-2 text-sm font-bold text-slate-900">
              <Workflow className="h-4 w-4 text-orange-500" />
              Cross-Module n8n Automation Telemetry
            </h2>
            {snapshot.n8n_telemetry.authorized && (
              <div className="flex items-center gap-3 text-xs text-slate-600">
                <span>
                  Total Events: <strong>{snapshot.n8n_telemetry.total_events}</strong>
                </span>
                <span className="inline-flex items-center gap-1 text-emerald-700 font-semibold">
                  <Activity className="h-3.5 w-3.5" />
                  {snapshot.n8n_telemetry.dispatched_or_callback} Dispatched / Confirmed
                </span>
              </div>
            )}
          </div>

          {!snapshot.n8n_telemetry.authorized ? (
            <div className="flex items-center gap-2 rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
              <Lock className="h-4 w-4 shrink-0" />
              Audit telemetry is restricted for this role (requires{" "}
              <span className="font-mono">{snapshot.n8n_telemetry.required_permission}</span>).
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-200 text-[11px] uppercase text-slate-500">
                  <tr>
                    <th className="py-2 pr-4">Time</th>
                    <th className="py-2 pr-4">Module</th>
                    <th className="py-2 pr-4">Event Type</th>
                    <th className="py-2">Delivery Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {(snapshot.n8n_telemetry.recent_events || []).map((ev) => (
                    <tr key={ev.id}>
                      <td className="py-2 pr-4 text-slate-500 whitespace-nowrap">
                        {new Date(ev.created_at).toLocaleTimeString()}
                      </td>
                      <td className="py-2 pr-4 font-semibold text-slate-700">{ev.module}</td>
                      <td className="py-2 pr-4 font-mono text-slate-900">{ev.event_type}</td>
                      <td className="py-2">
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
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}
    </div>
  );
}
