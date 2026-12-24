"use client";

import React from "react";
import {
  ArrowRight,
  CheckCircle2,
  Flame,
  MessageSquareText,
  PlayCircle,
  Snowflake,
  Sun,
  UserCheck,
  Users,
} from "lucide-react";
import type { DashboardOverview, Lead, NavSection, UILang } from "@/lib/types";
import { t } from "@/lib/i18n";
import { ScoreBar, ServiceBadge, StatusBadge, TemperatureBadge } from "./Badges";

interface OverviewViewProps {
  overview: DashboardOverview | null;
  lang: UILang;
  onNavigate: (section: NavSection) => void;
  onSelectLead: (lead: Lead) => void;
  onLaunchAhmedDemo: () => void;
}

const PIPELINE_ORDER = [
  "New",
  "Contacted",
  "Engaged",
  "Qualified",
  "Human Handoff",
  "Demo Scheduled",
];

export function OverviewView({
  overview,
  lang,
  onNavigate,
  onSelectLead,
  onLaunchAhmedDemo,
}: OverviewViewProps) {
  const dict = t(lang);

  if (!overview) {
    return (
      <div className="sahahly-card p-10 text-center text-sm text-sahahly-slate">
        {lang === "ar" ? "جاري تحميل لوحة المبيعات..." : "Loading sales dashboard..."}
      </div>
    );
  }

  const kpis = [
    {
      label: dict.cards.totalLeads,
      value: overview.total_leads,
      icon: <Users className="h-4 w-4 text-sahahly-blue" />,
      tint: "bg-[#E8F2FF]",
    },
    {
      label: dict.cards.hotLeads,
      value: overview.hot_leads,
      icon: <Flame className="h-4 w-4 text-[#D92D20]" />,
      tint: "bg-[#FEECEB]",
    },
    {
      label: dict.cards.warmLeads,
      value: overview.warm_leads,
      icon: <Sun className="h-4 w-4 text-[#D97706]" />,
      tint: "bg-sahahly-warnBg",
    },
    {
      label: dict.cards.coldLeads,
      value: overview.cold_leads,
      icon: <Snowflake className="h-4 w-4 text-sahahly-slate" />,
      tint: "bg-sahahly-surface2",
    },
    {
      label: dict.cards.qualifiedLeads,
      value: overview.qualified_leads,
      icon: <CheckCircle2 className="h-4 w-4 text-sahahly-teal" />,
      tint: "bg-[#E6F6F4]",
    },
    {
      label: dict.cards.pendingHandoffs,
      value: overview.pending_handoffs,
      icon: <UserCheck className="h-4 w-4 text-[#8a5a00]" />,
      tint: "bg-sahahly-warnBg",
    },
  ];

  const totalForBar = Math.max(overview.total_leads, 1);

  return (
    <div className="space-y-6">
      {/* Top Hero / Quick Demo Action */}
      <div className="sahahly-card p-6 bg-gradient-to-br from-white via-white to-[#EEF5FF] flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-sahahly-navy">
            {lang === "ar"
              ? "لوحة المبيعات الذكية — Sahahly"
              : "Sahahly AI Sales Operations"}
          </h1>
          <p className="mt-1 text-sm text-sahahly-slate max-w-2xl">
            {lang === "ar"
              ? "الذكاء الاصطناعي يتولى التواصل الأولي وتأهيل المدرسين وحساب التقييم الحتمي، ثم يحوّل العملاء الجاهزين لفريق المبيعات البشري مع ملخص كامل."
              : "AI automates initial teacher engagement, verified RAG answers, and deterministic qualification — handing commercial decisions and demos to your human sales team."}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5 shrink-0">
          <button
            type="button"
            onClick={onLaunchAhmedDemo}
            className="sahahly-btn-primary inline-flex items-center gap-2 px-4 py-2.5 text-sm"
          >
            <PlayCircle className="h-4 w-4" />
            {dict.startLiveDemo}
          </button>
          <button
            type="button"
            onClick={() => onNavigate("leads")}
            className="sahahly-btn-secondary inline-flex items-center gap-2 px-4 py-2.5 text-sm"
          >
            <Users className="h-4 w-4" />
            {dict.nav.leads}
          </button>
        </div>
      </div>

      {/* 6 Overview KPI Cards */}
      <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-4">
        {kpis.map((kpi) => (
          <div key={kpi.label} className="sahahly-card p-4 flex flex-col justify-between gap-3">
            <div className="flex items-center justify-between gap-2">
              <span className="text-xs font-semibold text-sahahly-slate">{kpi.label}</span>
              <div className={`h-8 w-8 rounded-lg ${kpi.tint} flex items-center justify-center shrink-0`}>
                {kpi.icon}
              </div>
            </div>
            <div className="text-3xl font-extrabold text-sahahly-navy tabular-nums">{kpi.value}</div>
          </div>
        ))}
      </div>

      {/* Visual Sales Pipeline */}
      <div className="sahahly-card p-5">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-4">
          <div>
            <h2 className="text-base font-bold text-sahahly-navy">{dict.pipelineTitle}</h2>
            <p className="text-xs text-sahahly-slate">{dict.pipelineSub}</p>
          </div>
          <span className="text-xs font-semibold text-sahahly-blue">
            New → Contacted → Engaged → Qualified → Human Handoff → Demo Scheduled
          </span>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
          {PIPELINE_ORDER.map((stage, idx) => {
            const count = overview.pipeline_counts[stage] || 0;
            const pct = Math.round((count / totalForBar) * 100);
            return (
              <div
                key={stage}
                className="rounded-xl border border-sahahly-border bg-sahahly-bg/60 p-3.5 flex flex-col justify-between gap-2"
              >
                <div className="flex items-center justify-between text-[11px] font-bold text-sahahly-slate">
                  <span>0{idx + 1}</span>
                  <span>{pct}%</span>
                </div>
                <div className="text-2xl font-extrabold text-sahahly-navy tabular-nums">{count}</div>
                <div className="text-xs font-semibold text-sahahly-navy">{stage}</div>
                <div className="h-1.5 w-full rounded-full bg-sahahly-border/70 overflow-hidden">
                  <div
                    className={`h-full rounded-full ${
                      stage === "Demo Scheduled"
                        ? "bg-sahahly-teal"
                        : stage === "Human Handoff"
                        ? "bg-[#D97706]"
                        : "bg-sahahly-blue"
                    }`}
                    style={{ width: `${Math.max(count > 0 ? 12 : 0, pct)}%` }}
                  />
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Bottom Grid: Recent Leads + Channels */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <div className="xl:col-span-2 sahahly-card p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-bold text-sahahly-navy">{dict.recentLeadsTitle}</h2>
            <button
              type="button"
              onClick={() => onNavigate("leads")}
              className="inline-flex items-center gap-1 text-xs font-semibold text-sahahly-blue hover:text-sahahly-blueStrong"
            >
              {lang === "ar" ? "عرض الكل" : "View all leads"}
              <ArrowRight className="h-3.5 w-3.5" />
            </button>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-start border-collapse">
              <thead>
                <tr className="border-b border-sahahly-border text-[11px] font-bold uppercase tracking-wider text-sahahly-slate">
                  <th className="py-2.5 pe-4 text-start">{dict.table.teacher}</th>
                  <th className="py-2.5 pe-4 text-start">{dict.table.curriculum}</th>
                  <th className="py-2.5 pe-4 text-start">{dict.table.students}</th>
                  <th className="py-2.5 pe-4 text-start">{dict.table.score}</th>
                  <th className="py-2.5 pe-4 text-start">{dict.table.status}</th>
                  <th className="py-2.5 text-start">{dict.table.service}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-sahahly-border/60 text-sm">
                {overview.recent_leads.map((lead) => (
                  <tr
                    key={lead.id}
                    onClick={() => onSelectLead(lead)}
                    className="cursor-pointer hover:bg-sahahly-surface2/70 transition-colors"
                  >
                    <td className="py-3 pe-3">
                      <div className="font-semibold text-sahahly-navy flex items-center gap-1.5">
                        {lead.full_name}
                        {lead.is_demo && (
                          <span className="rounded bg-sahahly-surface2 px-1.5 py-0.5 text-[10px] font-bold text-sahahly-slate">
                            DEMO
                          </span>
                        )}
                      </div>
                      <div className="text-xs text-sahahly-slate">{lead.subject || "—"}</div>
                    </td>
                    <td className="py-3 pe-3 text-xs font-medium text-sahahly-navy">
                      {lead.curriculum || "—"}
                    </td>
                    <td className="py-3 pe-3 text-xs font-semibold tabular-nums text-sahahly-navy">
                      {lead.student_count ?? "—"}
                    </td>
                    <td className="py-3 pe-3">
                      <div className="flex items-center gap-2">
                        <TemperatureBadge temp={lead.lead_temperature} />
                        <ScoreBar score={lead.lead_score} temp={lead.lead_temperature} />
                      </div>
                    </td>
                    <td className="py-3 pe-3">
                      <StatusBadge status={lead.lead_status} />
                    </td>
                    <td className="py-3">
                      <ServiceBadge service={lead.recommended_service} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Channel Strategy Card */}
        <div className="sahahly-card p-5 flex flex-col justify-between gap-4">
          <div>
            <h2 className="text-base font-bold text-sahahly-navy mb-1">{dict.channelsTitle}</h2>
            <p className="text-xs text-sahahly-slate mb-4">
              {lang === "ar"
                ? "بنية مستقلة عن القناة لتوسيع المنصة مستقبلاً بدون إعادة بناء."
                : "Channel-independent conversation backend designed for phased expansion."}
            </p>

            <div className="space-y-3">
              {overview.channels.map((ch) => (
                <div
                  key={ch.id}
                  className={`rounded-xl p-3.5 border ${
                    ch.operational
                      ? "bg-[#EEF6FF] border-[#BBD7FB]"
                      : "bg-sahahly-bg/70 border-sahahly-border"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-sm font-bold text-sahahly-navy">{ch.name}</span>
                    <span
                      className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                        ch.operational
                          ? "bg-sahahly-okBg text-sahahly-okText"
                          : "bg-white text-sahahly-slate border border-sahahly-border"
                      }`}
                    >
                      {ch.status}
                    </span>
                  </div>
                  <p className="mt-1.5 text-xs text-sahahly-slate leading-relaxed">
                    {ch.description}
                  </p>
                </div>
              ))}
            </div>
          </div>

          <button
            type="button"
            onClick={() => onNavigate("chat")}
            className="sahahly-btn-secondary w-full py-2.5 text-xs inline-flex items-center justify-center gap-2"
          >
            <MessageSquareText className="h-4 w-4 text-sahahly-blue" />
            {dict.openChat}
          </button>
        </div>
      </div>
    </div>
  );
}
