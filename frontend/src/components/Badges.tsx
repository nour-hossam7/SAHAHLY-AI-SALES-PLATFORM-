"use client";

import React from "react";

export function TemperatureBadge({ temp }: { temp: string }) {
  const styles: Record<string, string> = {
    Hot: "bg-[#FEECEB] text-[#B42318] border border-[#F9C6C3]",
    Warm: "bg-sahahly-warnBg text-sahahly-warnText border border-[#F3D89B]",
    Cold: "bg-sahahly-surface2 text-sahahly-slate border border-sahahly-border",
  };
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-semibold ${
        styles[temp] || styles.Cold
      }`}
    >
      <span
        className={`h-1.5 w-1.5 rounded-full ${
          temp === "Hot" ? "bg-[#D92D20]" : temp === "Warm" ? "bg-[#D97706]" : "bg-[#64748B]"
        }`}
      />
      {temp}
    </span>
  );
}

export function StatusBadge({ status }: { status: string }) {
  const styles: Record<string, string> = {
    New: "bg-sahahly-surface2 text-sahahly-slate border border-sahahly-border",
    Contacted: "bg-[#E8F2FF] text-[#1668C9] border border-[#C3DDFD]",
    Engaged: "bg-[#E6F6F4] text-sahahly-tealText border border-[#B5E5DF]",
    Qualified: "bg-[#E0F2FE] text-[#0369A1] border border-[#BAE6FD]",
    "Human Handoff": "bg-sahahly-warnBg text-sahahly-warnText border border-[#F3D89B]",
    "Demo Scheduled": "bg-sahahly-okBg text-sahahly-okText border border-[#B5E4CA]",
  };
  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold whitespace-nowrap ${
        styles[status] || styles.New
      }`}
    >
      {status}
    </span>
  );
}

export function ServiceBadge({ service }: { service: string }) {
  if (!service || service === "Undecided") {
    return <span className="text-xs text-sahahly-slate">Undecided</span>;
  }
  const isManaged = service === "Managed Service";
  return (
    <span
      className={`inline-flex items-center rounded-lg px-2 py-0.5 text-xs font-semibold whitespace-nowrap ${
        isManaged
          ? "bg-[#E8F2FF] text-sahahly-blueStrong"
          : "bg-[#E6F6F4] text-sahahly-tealText"
      }`}
    >
      {service}
    </span>
  );
}

export function ScoreBar({ score, temp }: { score: number; temp: string }) {
  const barColor =
    temp === "Hot" ? "bg-[#D92D20]" : temp === "Warm" ? "bg-[#D97706]" : "bg-sahahly-blue";
  return (
    <div className="flex items-center gap-2.5 min-w-[110px]">
      <div className="h-2 flex-1 overflow-hidden rounded-full bg-sahahly-surface2">
        <div
          className={`h-full rounded-full transition-all duration-300 ${barColor}`}
          style={{ width: `${Math.min(100, Math.max(0, score))}%` }}
        />
      </div>
      <span className="text-xs font-bold text-sahahly-navy tabular-nums w-7 text-end">
        {score}
      </span>
    </div>
  );
}
