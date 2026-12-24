"use client";

import React, { useEffect, useState } from "react";
import {
  CalendarCheck2,
  CheckCircle2,
  RotateCcw,
  Send,
  UserCheck,
} from "lucide-react";
import { api } from "@/lib/api";
import type { HandoffItem, UILang } from "@/lib/types";
import { t } from "@/lib/i18n";
import { ServiceBadge, StatusBadge, TemperatureBadge } from "./Badges";

interface HandoffsViewProps {
  handoffs: HandoffItem[];
  lang: UILang;
  onRefreshAll: () => Promise<void>;
}

export function HandoffsView({ handoffs, lang, onRefreshAll }: HandoffsViewProps) {
  const dict = t(lang);
  const [selectedLeadId, setSelectedLeadId] = useState<number | null>(
    handoffs[0]?.lead.id ?? null
  );
  const [repName, setRepName] = useState("Nour (Sales Rep)");
  const [replyText, setReplyText] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (handoffs.length > 0 && !handoffs.some((h) => h.lead.id === selectedLeadId)) {
      setSelectedLeadId(handoffs[0].lead.id);
    }
  }, [handoffs, selectedLeadId]);

  const activeItem = handoffs.find((h) => h.lead.id === selectedLeadId) || handoffs[0] || null;

  const handleTakeover = async () => {
    if (!activeItem) return;
    setBusy(true);
    setError(null);
    try {
      await api.takeoverHandoff(activeItem.lead.id, repName.trim() || "Sales Rep");
      await onRefreshAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Takeover failed");
    } finally {
      setBusy(false);
    }
  };

  const handleSendReply = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeItem || !replyText.trim()) return;
    setBusy(true);
    setError(null);
    try {
      await api.sendHumanReply(activeItem.lead.id, repName.trim() || "Sales Rep", replyText.trim());
      setReplyText("");
      await onRefreshAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to send message");
    } finally {
      setBusy(false);
    }
  };

  const handleScheduleDemo = async () => {
    if (!activeItem) return;
    setBusy(true);
    setError(null);
    try {
      await api.scheduleDemo(activeItem.lead.id, repName.trim() || "Sales Rep");
      await onRefreshAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update status");
    } finally {
      setBusy(false);
    }
  };

  const handleResumeAI = async () => {
    if (!activeItem) return;
    setBusy(true);
    setError(null);
    try {
      await api.resumeAI(activeItem.lead.id);
      await onRefreshAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to resume AI");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-sahahly-navy">{dict.handoffsTitle}</h1>
          <p className="text-xs text-sahahly-slate mt-0.5">{dict.handoffsSub}</p>
        </div>

        <div className="flex items-center gap-2">
          <label className="text-xs font-semibold text-sahahly-slate">Sales Rep:</label>
          <input
            value={repName}
            onChange={(e) => setRepName(e.target.value)}
            className="rounded-xl border border-sahahly-border bg-white px-3 py-1.5 text-xs font-semibold text-sahahly-navy w-44"
          />
        </div>
      </div>

      {error && (
        <div className="rounded-xl bg-[#FEECEB] border border-[#F9C6C3] px-4 py-3 text-xs text-[#B42318]">
          {error}
        </div>
      )}

      {handoffs.length === 0 ? (
        <div className="sahahly-card p-10 text-center text-sm text-sahahly-slate">
          No pending human handoffs yet. Ask about pricing or request a demo in AI Chat to trigger a live handoff.
        </div>
      ) : (
        <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 items-start">
          {/* Left Queue */}
          <div className="xl:col-span-4 space-y-2.5">
            {handoffs.map((item) => {
              const isSelected = activeItem?.lead.id === item.lead.id;
              return (
                <button
                  key={item.lead.id}
                  type="button"
                  onClick={() => setSelectedLeadId(item.lead.id)}
                  className={`w-full text-start rounded-2xl border p-4 transition-all ${
                    isSelected
                      ? "bg-[#EEF6FF] border-sahahly-blue shadow-soft"
                      : "bg-white border-sahahly-border hover:bg-sahahly-surface2/60"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-bold text-sm text-sahahly-navy">{item.lead.full_name}</span>
                    <TemperatureBadge temp={item.lead.lead_temperature} />
                  </div>
                  <div className="mt-1 text-xs text-sahahly-slate">
                    {item.lead.curriculum || "—"} · {item.lead.subject || "—"} ·{" "}
                    {item.lead.student_count ?? "—"} students
                  </div>
                  <div className="mt-2.5 flex items-center justify-between gap-2">
                    <StatusBadge status={item.lead.lead_status} />
                    <span className="text-xs font-extrabold text-sahahly-navy tabular-nums">
                      Score: {item.lead.lead_score}/100
                    </span>
                  </div>
                  {item.lead.handoff_reason && (
                    <p className="mt-2 text-[11px] text-sahahly-warnText bg-sahahly-warnBg/80 rounded-lg px-2.5 py-1.5">
                      {item.lead.handoff_reason}
                    </p>
                  )}
                </button>
              );
            })}
          </div>

          {/* Right: Structured AI Summary + Takeover Conversation */}
          {activeItem && (
            <div className="xl:col-span-8 space-y-4">
              {/* Structured Sales Summary Card */}
              <div className="sahahly-card p-5 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-3 border-b border-sahahly-border pb-3.5">
                  <div>
                    <div className="flex items-center gap-2 flex-wrap">
                      <h2 className="text-lg font-extrabold text-sahahly-navy">
                        {activeItem.lead.full_name}
                      </h2>
                      <StatusBadge status={activeItem.lead.lead_status} />
                      <TemperatureBadge temp={activeItem.lead.lead_temperature} />
                    </div>
                    <p className="text-xs text-sahahly-slate mt-0.5">
                      {activeItem.lead.phone_number}
                      {activeItem.lead.email ? ` · ${activeItem.lead.email}` : ""}
                      {activeItem.lead.assigned_rep ? ` · Rep: ${activeItem.lead.assigned_rep}` : ""}
                    </p>
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    {activeItem.lead.handoff_status === "pending" && (
                      <button
                        type="button"
                        disabled={busy}
                        onClick={handleTakeover}
                        className="sahahly-btn-primary inline-flex items-center gap-1.5 px-3.5 py-2 text-xs"
                      >
                        <UserCheck className="h-3.5 w-3.5" />
                        {dict.takeOver}
                      </button>
                    )}

                    {activeItem.lead.lead_status !== "Demo Scheduled" && (
                      <button
                        type="button"
                        disabled={busy}
                        onClick={handleScheduleDemo}
                        className="inline-flex items-center gap-1.5 rounded-xl bg-sahahly-teal px-3.5 py-2 text-xs font-bold text-white hover:opacity-90"
                      >
                        <CalendarCheck2 className="h-3.5 w-3.5" />
                        {dict.markDemo}
                      </button>
                    )}

                    {activeItem.conversation?.ai_paused && (
                      <button
                        type="button"
                        disabled={busy}
                        onClick={handleResumeAI}
                        className="sahahly-btn-secondary inline-flex items-center gap-1.5 px-3 py-2 text-xs"
                      >
                        <RotateCcw className="h-3.5 w-3.5" />
                        {dict.resumeAi}
                      </button>
                    )}
                  </div>
                </div>

                {/* Summary Details Grid */}
                {activeItem.lead.ai_summary && (
                  <div className="space-y-3">
                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                      <SummaryBox
                        label="Curriculum & Subject"
                        value={activeItem.lead.ai_summary.curriculum_and_subject}
                      />
                      <SummaryBox
                        label="Students"
                        value={
                          activeItem.lead.ai_summary.student_count
                            ? `${activeItem.lead.ai_summary.student_count} students`
                            : "Not specified"
                        }
                      />
                      <div className="rounded-xl bg-sahahly-bg/70 border border-sahahly-border p-3">
                        <div className="text-[10px] font-bold uppercase text-sahahly-slate">
                          Interested Service
                        </div>
                        <div className="mt-1">
                          <ServiceBadge service={activeItem.lead.ai_summary.interested_service} />
                        </div>
                      </div>
                      <SummaryBox
                        label="Lead Score"
                        value={`${activeItem.lead.lead_score}/100 (${activeItem.lead.lead_temperature})`}
                      />
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
                      <div className="rounded-xl bg-sahahly-bg/70 border border-sahahly-border p-3">
                        <div className="text-[10px] font-bold uppercase text-sahahly-slate">
                          Main Challenges
                        </div>
                        <div className="mt-1 text-sahahly-navy font-medium">
                          {activeItem.lead.ai_summary.main_challenges}
                        </div>
                      </div>
                      <div className="rounded-xl bg-sahahly-bg/70 border border-sahahly-border p-3">
                        <div className="text-[10px] font-bold uppercase text-sahahly-slate">
                          Buying Intent
                        </div>
                        <div className="mt-1 text-sahahly-navy font-medium">
                          {activeItem.lead.ai_summary.buying_intent}
                        </div>
                      </div>
                    </div>

                    {activeItem.lead.ai_summary.questions_and_objections.length > 0 && (
                      <div className="rounded-xl bg-sahahly-bg/70 border border-sahahly-border p-3 text-xs">
                        <div className="text-[10px] font-bold uppercase text-sahahly-slate mb-1">
                          Questions & Objections
                        </div>
                        <ul className="list-disc ps-4 space-y-0.5 text-sahahly-navy">
                          {activeItem.lead.ai_summary.questions_and_objections.map((q, idx) => (
                            <li key={idx} dir="auto">
                              {q}
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}

                    <div className="rounded-xl bg-[#EEF6FF] border border-[#C3DDFD] p-3.5 text-xs">
                      <span className="font-extrabold text-sahahly-blueStrong">
                        Recommended Next Action:{" "}
                      </span>
                      <span className="text-sahahly-navy font-medium">
                        {activeItem.lead.ai_summary.recommended_next_action}
                      </span>
                    </div>
                  </div>
                )}
              </div>

              {/* Conversation Thread + Human Rep Reply Composer */}
              <div className="sahahly-card overflow-hidden">
                <div className="px-5 py-3 border-b border-sahahly-border bg-sahahly-surface2/60 flex items-center justify-between">
                  <span className="text-xs font-extrabold text-sahahly-navy">
                    Live Conversation Thread (Human Takeover)
                  </span>
                  <span className="text-[11px] font-semibold text-sahahly-slate">
                    {activeItem.conversation?.ai_paused ? "AI Paused" : "AI Active"}
                  </span>
                </div>

                <div className="p-5 space-y-3 max-h-80 overflow-y-auto bg-[#FAFBFD]">
                  {!activeItem.conversation || activeItem.conversation.messages.length === 0 ? (
                    <p className="text-xs text-sahahly-slate">No messages recorded yet.</p>
                  ) : (
                    activeItem.conversation.messages.map((m) => (
                      <div
                        key={m.id}
                        dir={m.language === "ar" ? "rtl" : "ltr"}
                        className={`rounded-xl px-4 py-2.5 text-xs leading-relaxed whitespace-pre-wrap ${
                          m.sender_type === "teacher"
                            ? "bg-sahahly-blue text-white ms-10"
                            : m.sender_type === "human_agent"
                            ? "bg-sahahly-okBg text-sahahly-navy border border-[#B5E4CA] me-10"
                            : m.sender_type === "system"
                            ? "bg-sahahly-surface2 text-sahahly-slate text-center italic"
                            : "bg-white text-sahahly-navy border border-sahahly-border me-10"
                        }`}
                      >
                        <div className="text-[10px] font-bold opacity-75 mb-1 flex items-center gap-1">
                          {m.sender_type === "teacher"
                            ? activeItem.lead.full_name
                            : m.sender_type === "human_agent"
                            ? `Human Sales Rep (${activeItem.lead.assigned_rep || repName})`
                            : m.sender_type === "system"
                            ? "System"
                            : "Sahahly AI Assistant"}
                          {m.sender_type === "human_agent" && <CheckCircle2 className="h-3 w-3" />}
                        </div>
                        {m.content}
                      </div>
                    ))
                  )}
                </div>

                <form
                  onSubmit={handleSendReply}
                  className="p-3.5 border-t border-sahahly-border bg-white flex items-center gap-2.5"
                >
                  <input
                    type="text"
                    value={replyText}
                    onChange={(e) => setReplyText(e.target.value)}
                    placeholder={
                      lang === "ar"
                        ? "اكتب رد ممثل المبيعات للمدرس..."
                        : "Reply directly to teacher as Human Sales Rep..."
                    }
                    className="flex-1 rounded-xl border border-sahahly-border bg-sahahly-bg/60 px-4 py-2.5 text-xs text-sahahly-navy focus:outline-none focus:border-sahahly-blue focus:bg-white"
                  />
                  <button
                    type="submit"
                    disabled={busy || !replyText.trim()}
                    className="sahahly-btn-primary inline-flex items-center gap-1.5 px-4 py-2.5 text-xs"
                  >
                    <Send className="h-3.5 w-3.5" />
                    Send as Rep
                  </button>
                </form>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function SummaryBox({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-xl bg-sahahly-bg/70 border border-sahahly-border p-3">
      <div className="text-[10px] font-bold uppercase text-sahahly-slate">{label}</div>
      <div className="mt-1 font-bold text-sahahly-navy">{value}</div>
    </div>
  );
}
