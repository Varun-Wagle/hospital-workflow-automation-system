"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity,
  CalendarClock,
  ClipboardCheck,
  CreditCard,
  Hospital,
  LayoutDashboard,
  Package,
  ShieldCheck,
  Smartphone,
  Stethoscope,
  Workflow,
} from "lucide-react";
import { useAuth } from "./AuthProvider";

const ROLE_OPTIONS = [
  { value: "front_desk", label: "Front Desk Registrar (Lvl 20)" },
  { value: "billing_specialist", label: "Billing Specialist (Lvl 30)" },
  { value: "nurse", label: "Triage Nurse (Lvl 40)" },
  { value: "physician", label: "Attending Physician (Lvl 50)" },
  { value: "facility_admin", label: "Facility Ops Admin (Lvl 80)" },
  { value: "super_admin", label: "CMIO / Super Admin (Lvl 100)" },
  { value: "patient", label: "Patient Self-Service (Lvl 10)" },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const { user, policy, switchRole, loading, error } = useAuth();

  const navItems = [
    { href: "/", label: "System Hub", icon: Hospital },
    { href: "/dashboard", label: "Live Dashboard", icon: LayoutDashboard },
    { href: "/intake", label: "Mod 1: Intake", icon: ClipboardCheck },
    { href: "/checkin", label: "Pre-Check-In", icon: Smartphone },
    { href: "/scheduling", label: "Mod 2: Scheduling", icon: CalendarClock },
    { href: "/billing", label: "Mod 3: Billing", icon: CreditCard },
    { href: "/clinical", label: "Mod 4: Clinical", icon: Stethoscope },
    { href: "/operations", label: "Mod 5: Ops", icon: Package },
    { href: "/authority", label: "Authority & RBAC", icon: ShieldCheck },
  ];

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-teal-600 text-white shadow-xs">
              <Activity className="h-5 w-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="text-sm font-bold tracking-tight text-slate-900 sm:text-base">
                  CareFlow OS
                </span>
                <span className="rounded-full bg-teal-50 px-2 py-0.5 text-[11px] font-semibold text-teal-700 ring-1 ring-teal-600/20">
                  Live Command Center
                </span>
              </div>
              <p className="text-xs text-slate-500">
                Hospital Workflow Automation &amp; EHR Intake Platform
              </p>
            </div>
          </div>

          <nav className="flex flex-wrap items-center gap-1.5">
            {navItems.map((item) => {
              const Icon = item.icon;
              const active = pathname === item.href;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition ${
                    active
                      ? "bg-teal-600 text-white shadow-xs"
                      : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                  }`}
                >
                  <Icon className="h-3.5 w-3.5" />
                  {item.label}
                </Link>
              );
            })}
            <a
              href="http://localhost:5678"
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-50"
            >
              <Workflow className="h-3.5 w-3.5 text-orange-500" />
              n8n Studio
            </a>
          </nav>

          <div className="flex items-center gap-2">
            <div className="text-right hidden md:block">
              <div className="text-xs font-semibold text-slate-800">
                {user?.full_name || "Connecting..."}
              </div>
              <div className="text-[11px] text-slate-500">
                Authority Level {policy?.authority_level ?? "--"}
              </div>
            </div>
            <select
              aria-label="Switch active authority role"
              value={user?.role || "front_desk"}
              disabled={loading}
              onChange={(e) => void switchRole(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-800 shadow-2xs focus:border-teal-500 focus:outline-none"
            >
              {ROLE_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>
        </div>
        {error && (
          <div className="border-t border-rose-200 bg-rose-50 px-4 py-1.5 text-center text-xs text-rose-700">
            Backend connection notice: {error}
          </div>
        )}
      </header>

      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6">{children}</main>
    </div>
  );
}
