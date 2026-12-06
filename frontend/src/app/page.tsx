"use client";

import React from "react";
import Link from "next/link";
import {
  ArrowRight,
  CalendarClock,
  ClipboardCheck,
  CreditCard,
  LayoutDashboard,
  Lock,
  Package,
  ShieldCheck,
  Smartphone,
  Stethoscope,
  Workflow,
} from "lucide-react";
import { useAuth } from "@/components/AuthProvider";

const ROADMAP_MODULES = [
  {
    number: "02",
    title: "Appointment & Staff Scheduling",
    summary: "Two-way SMS/WhatsApp reminders, waitlist backfilling, and rule-based shift rostering.",
    icon: CalendarClock,
    status: "Live & Active",
    href: "/scheduling",
  },
  {
    number: "03",
    title: "Revenue Cycle & Insurance Billing",
    summary: "48h eligibility verification, AI ICD-10/CPT coding scrub, and prior auth polling.",
    icon: CreditCard,
    status: "Live & Active",
    href: "/billing",
  },
  {
    number: "04",
    title: "Clinical Documentation & Triage Support",
    summary: "Ambient SOAP scribing and critical lab value routing to physicians & portals.",
    icon: Stethoscope,
    status: "Live & Active",
    href: "/clinical",
  },
  {
    number: "05",
    title: "Supply Chain, Pharmacy & Facility Ops",
    summary: "RFID/barcode par-level reorders, discharge-to-housekeeping triggers, cold-chain logs.",
    icon: Package,
    status: "Live & Active",
    href: "/operations",
  },
];

export default function SystemHubPage() {
  const { user, policy } = useAuth();

  return (
    <div className="space-y-6">
      {/* Hero */}
      <section className="rounded-2xl border border-teal-200/80 bg-gradient-to-br from-white via-teal-50/40 to-cyan-50/50 p-6 shadow-2xs">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="max-w-2xl space-y-2">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-teal-100 px-3 py-1 text-xs font-semibold text-teal-800">
              All 5 Modules + Unified Live Dashboard Active
            </span>
            <h1 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
              Hospital Workflow Automation System
            </h1>
            <p className="text-sm text-slate-600">
              End-to-end hospital automation across Patient Intake &amp; OCR, Scheduling &amp;
              Rostering, Revenue Cycle &amp; Claims Scrubbing, Ambient SOAP &amp; Lab Routing,
              and Supply Chain / Bed Operations — unified in a role-scoped Live Command Center.
            </p>
            <div className="pt-2">
              <Link
                href="/dashboard"
                className="inline-flex items-center gap-2 rounded-xl bg-slate-900 px-4 py-2.5 text-xs font-semibold text-white shadow-sm hover:bg-slate-800"
              >
                <LayoutDashboard className="h-4 w-4 text-emerald-400" />
                Open Live Operations Dashboard
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white px-4 py-3 text-xs shadow-2xs">
            <div className="text-slate-400">Active Persona</div>
            <div className="font-semibold text-slate-900">{user?.full_name || "Loading..."}</div>
            <div className="mt-0.5 text-teal-700 font-medium">
              {policy?.display_name} &middot; Authority Lvl {policy?.authority_level ?? "--"}
            </div>
          </div>
        </div>

        <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <Link
            href="/intake"
            className="group flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-4 transition hover:border-teal-400 hover:shadow-sm"
          >
            <div>
              <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-lg bg-teal-600 text-white">
                <ClipboardCheck className="h-5 w-5" />
              </div>
              <h2 className="text-sm font-bold text-slate-900">Mod 1: Intake &amp; OCR Console</h2>
              <p className="mt-1 text-xs text-slate-500">
                Manage pre-check-in invites, scan IDs &amp; insurance cards with RapidOCR, and verify
                EHR sync.
              </p>
            </div>
            <span className="mt-4 inline-flex items-center gap-1 text-xs font-semibold text-teal-700 group-hover:translate-x-0.5 transition">
              Open Intake Console <ArrowRight className="h-3.5 w-3.5" />
            </span>
          </Link>

          <Link
            href="/checkin?token=CHK-2048B"
            className="group flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-4 transition hover:border-teal-400 hover:shadow-sm"
          >
            <div>
              <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-lg bg-indigo-600 text-white">
                <Smartphone className="h-5 w-5" />
              </div>
              <h2 className="text-sm font-bold text-slate-900">Mobile Patient Pre-Check-In</h2>
              <p className="mt-1 text-xs text-slate-500">
                Patient-facing mobile intake form for demographics, allergies, medications, and
                canvas signatures.
              </p>
            </div>
            <span className="mt-4 inline-flex items-center gap-1 text-xs font-semibold text-indigo-700 group-hover:translate-x-0.5 transition">
              Launch Patient Form <ArrowRight className="h-3.5 w-3.5" />
            </span>
          </Link>

          <Link
            href="/scheduling"
            className="group flex flex-col justify-between rounded-xl border border-cyan-200 bg-white p-4 transition hover:border-cyan-500 hover:shadow-sm"
          >
            <div>
              <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-lg bg-cyan-600 text-white">
                <CalendarClock className="h-5 w-5" />
              </div>
              <h2 className="text-sm font-bold text-slate-900">Mod 2: Scheduling &amp; Rostering</h2>
              <p className="mt-1 text-xs text-slate-500">
                Two-way SMS/WhatsApp reminders, automatic waitlist backfill, dynamic rostering &amp;
                shift swaps.
              </p>
            </div>
            <span className="mt-4 inline-flex items-center gap-1 text-xs font-semibold text-cyan-700 group-hover:translate-x-0.5 transition">
              Open Scheduling <ArrowRight className="h-3.5 w-3.5" />
            </span>
          </Link>

          <Link
            href="/authority"
            className="group flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-4 transition hover:border-teal-400 hover:shadow-sm"
          >
            <div>
              <div className="mb-3 flex h-10 w-10 items-center justify-center rounded-lg bg-amber-600 text-white">
                <ShieldCheck className="h-5 w-5" />
              </div>
              <h2 className="text-sm font-bold text-slate-900">Authority &amp; Visibility Matrix</h2>
              <p className="mt-1 text-xs text-slate-500">
                Control who can see clinical history, insurance, consents, schedules, and audit
                logs.
              </p>
            </div>
            <span className="mt-4 inline-flex items-center gap-1 text-xs font-semibold text-amber-700 group-hover:translate-x-0.5 transition">
              Configure Authority <ArrowRight className="h-3.5 w-3.5" />
            </span>
          </Link>
        </div>
      </section>

      {/* Architecture & Upcoming Modules */}
      <section className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-bold uppercase tracking-wider text-slate-500">
            Modular Expansion Roadmap &amp; Live Dashboard Foundation
          </h2>
          <a
            href="http://localhost:5678"
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-orange-600 hover:underline"
          >
            <Workflow className="h-3.5 w-3.5" />
            Open n8n Workflow Engine (localhost:5678)
          </a>
        </div>

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {ROADMAP_MODULES.map((mod) => {
            const Icon = mod.icon;
            const isLive = Boolean(mod.href);
            const cardBody = (
              <div
                className={`rounded-2xl border p-4 h-full transition ${
                  isLive
                    ? "border-cyan-200 bg-white hover:border-cyan-400 hover:shadow-sm"
                    : "border-slate-200 bg-white opacity-90"
                }`}
              >
                <div className="mb-3 flex items-center justify-between">
                  <div
                    className={`flex h-9 w-9 items-center justify-center rounded-lg ${
                      isLive ? "bg-cyan-600 text-white" : "bg-slate-100 text-slate-600"
                    }`}
                  >
                    <Icon className="h-4 w-4" />
                  </div>
                  <span
                    className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                      isLive
                        ? "bg-emerald-100 text-emerald-800"
                        : "bg-slate-100 text-slate-600"
                    }`}
                  >
                    {!isLive && <Lock className="h-2.5 w-2.5" />}
                    Mod {mod.number} &middot; {mod.status}
                  </span>
                </div>
                <h3 className="text-sm font-semibold text-slate-800">{mod.title}</h3>
                <p className="mt-1 text-xs text-slate-500">{mod.summary}</p>
              </div>
            );
            return mod.href ? (
              <Link key={mod.number} href={mod.href} className="block">
                {cardBody}
              </Link>
            ) : (
              <div key={mod.number}>{cardBody}</div>
            );
          })}
        </div>
      </section>
    </div>
  );
}
