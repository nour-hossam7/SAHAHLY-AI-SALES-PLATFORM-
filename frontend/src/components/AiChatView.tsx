"use client";

import React, { useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  BookOpen,
  Bot,
  CheckCircle2,
  PlayCircle,
  Send,
  Sparkles,
  User,
  UserCheck,
} from "lucide-react";
import { api } from "@/lib/api";
import type { Conversation, Lead, UILang } from "@/lib/types";
import { ScoreBar, ServiceBadge, StatusBadge, TemperatureBadge } from "./Badges";

interface AiChatViewProps {
  leads: Lead[];
  activeLead: Lead | null;
  activeConversation: Conversation | null;
  suggestedSteps: string[];
  lang: UILang;
  onConversationChange: (conv: Conversation, lead: Lead, steps?: string[]) => void;
  onRefreshAll: () => Promise<void>;
  onGoToHandoffs: () => void;
}

const DEFAULT_AHMED_STEPS = [
  "أنا مدرس IGCSE Physics وعندي حوالي 200 طالب. تصحيح الـ past papers بياخد مني وقت كبير. إزاي Sahahly ممكن تساعدني؟",
  "أنا مهتم أعرف أكتر عن Managed Service.",
  "ممكن أعرف الأسعار؟",
];

export function AiChatView({
  leads,
  activeLead,
  activeConversation,
  suggestedSteps,
  lang,
  onConversationChange,
  onRefreshAll,
  onGoToHandoffs,
}: AiChatViewProps) {
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [loadingChat, setLoadingChat] = useState(false);
  const [lastMode, setLastMode] = useState<string>("verified_rag");
  const [error, setError] = useState<string | null>(null);
  const messagesEndRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [activeConversation?.messages?.length]);

  const handleSelectLead = async (leadId: number) => {
    setLoadingChat(true);
    setError(null);
    try {
      const res = await api.startConversation({ lead_id: leadId, channel: "WEB_CHAT" });
      onConversationChange(res.conversation, res.lead, []);
      await onRefreshAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load chat");
    } finally {
      setLoadingChat(false);
    }
  };

  const handleLaunchAhmed = async () => {
    setLoadingChat(true);
    setError(null);
    try {
      const res = await api.launchAhmedDemo();
      onConversationChange(res.conversation, res.lead, res.suggested_steps);
      await onRefreshAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to launch Ahmed demo");
    } finally {
      setLoadingChat(false);
    }
  };

  const sendMessageText = async (text: string) => {
    if (!activeConversation || !text.trim() || sending) return;
    setSending(true);
    setError(null);
    try {
      const res = await api.sendChatMessage(activeConversation.id, text.trim());
      setLastMode(res.llm_mode_used);
      onConversationChange(res.conversation, res.lead, suggestedSteps);
      setInput("");
      await onRefreshAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to send message");
    } finally {
      setSending(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    await sendMessageText(input);
  };

  const stepsToShow =
    suggestedSteps.length > 0
      ? suggestedSteps
      : activeLead?.full_name.startsWith("Ahmed Hassan")
      ? DEFAULT_AHMED_STEPS
      : [];

  return (
    <div className="space-y-4">
      {/* Header Controls */}
      <div className="sahahly-card p-4 flex flex-col lg:flex-row lg:items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-extrabold text-sahahly-navy flex items-center gap-2">
            <Sparkles className="h-5 w-5 text-sahahly-blue" />
            {lang === "ar"
              ? "محادثة المبيعات الذكية للمدرسين (Web Chat)"
              : "Teacher Experience — AI Sales Chat"}
          </h1>
          <p className="text-xs text-sahahly-slate mt-0.5">
            {lang === "ar"
              ? "تجربة حية متصلة بمحرك المحادثة وقاعدة المعرفة (RAG) والتقييم الحتمي والتحويل للمبيعات."
              : "Live bilingual chat powered by the real backend RAG, entity extraction, deterministic scoring, and human handoff engine."}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <select
            value={activeLead?.id || ""}
            onChange={(e) => {
              const id = Number(e.target.value);
              if (id) handleSelectLead(id);
            }}
            className="rounded-xl border border-sahahly-border bg-white px-3 py-2 text-xs font-semibold text-sahahly-navy min-w-[200px]"
          >
            <option value="" disabled>
              Select a teacher lead...
            </option>
            {leads.map((l) => (
              <option key={l.id} value={l.id}>
                {l.full_name} ({l.lead_status})
              </option>
            ))}
          </select>

          <button
            type="button"
            disabled={loadingChat}
            onClick={handleLaunchAhmed}
            className="sahahly-btn-primary inline-flex items-center gap-1.5 px-4 py-2 text-xs"
          >
            <PlayCircle className="h-4 w-4" />
            {loadingChat
              ? "Loading..."
              : lang === "ar"
              ? "بدء/إعادة سيناريو أحمد (IGCSE Physics)"
              : "Reset & Launch Ahmed Demo"}
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-xl bg-[#FEECEB] border border-[#F9C6C3] px-4 py-3 text-xs font-medium text-[#B42318]">
          {error}
        </div>
      )}

      {/* Main Split: Chat Window + Live Qualification Inspector */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5 items-start">
        {/* Left: Chat Window */}
        <div className="xl:col-span-8 sahahly-card flex flex-col h-[640px] overflow-hidden">
          {/* Chat Top Bar */}
          <div className="px-5 py-3.5 border-b border-sahahly-border bg-sahahly-surface2/60 flex items-center justify-between gap-2">
            <div className="flex items-center gap-2.5">
              <div className="h-9 w-9 rounded-full bg-sahahly-blue text-white flex items-center justify-center font-bold text-sm">
                <Bot className="h-4 w-4" />
              </div>
              <div>
                <div className="text-sm font-bold text-sahahly-navy">
                  Sahahly AI Sales Assistant
                </div>
                <div className="text-[11px] text-sahahly-slate flex items-center gap-2">
                  <span>Channel: WEB_CHAT</span>
                  <span>·</span>
                  <span>
                    {activeLead ? `Teacher: ${activeLead.full_name}` : "Select a lead or launch demo"}
                  </span>
                </div>
              </div>
            </div>

            {activeConversation && (
              <span
                className={`rounded-full px-2.5 py-1 text-[11px] font-bold ${
                  activeConversation.ai_paused
                    ? "bg-sahahly-warnBg text-sahahly-warnText"
                    : "bg-sahahly-okBg text-sahahly-okText"
                }`}
              >
                {activeConversation.ai_paused
                  ? activeConversation.taken_over_by
                    ? `Human Rep Active (${activeConversation.taken_over_by})`
                    : "AI Paused · Human Handoff"
                  : "AI Active"}
              </span>
            )}
          </div>

          {/* Messages Area */}
          <div className="flex-1 overflow-y-auto p-5 space-y-4 bg-[#FAFBFD]">
            {!activeConversation ? (
              <div className="h-full flex flex-col items-center justify-center text-center max-w-md mx-auto space-y-3">
                <div className="h-12 w-12 rounded-2xl bg-[#E8F2FF] text-sahahly-blue flex items-center justify-center">
                  <Bot className="h-6 w-6" />
                </div>
                <h3 className="text-base font-bold text-sahahly-navy">
                  {lang === "ar" ? "جاهز لتجربة المحادثة الذكية" : "Ready for Live AI Sales Discovery"}
                </h3>
                <p className="text-xs text-sahahly-slate leading-relaxed">
                  {lang === "ar"
                    ? "اختر أي مدرس من القائمة بالأعلى أو اضغط على زر سيناريو أحمد لبدء محادثة حية بالعربي أو الإنجليزي."
                    : "Select any teacher from the dropdown above or launch the Ahmed IGCSE Physics demo scenario to test bilingual RAG qualification live."}
                </p>
                <button
                  type="button"
                  onClick={handleLaunchAhmed}
                  className="sahahly-btn-primary px-4 py-2 text-xs inline-flex items-center gap-2"
                >
                  <PlayCircle className="h-4 w-4" />
                  Launch Ahmed Live Demo
                </button>
              </div>
            ) : (
              <>
                {activeConversation.messages.map((msg) => {
                  const isTeacher = msg.sender_type === "teacher";
                  const isHuman = msg.sender_type === "human_agent";
                  const isSystem = msg.sender_type === "system";
                  const msgDir = msg.language === "ar" ? "rtl" : "ltr";

                  if (isSystem) {
                    return (
                      <div key={msg.id} className="text-center">
                        <span className="inline-block rounded-full bg-sahahly-surface2 border border-sahahly-border px-3 py-1 text-[11px] font-semibold text-sahahly-slate">
                          {msg.content}
                        </span>
                      </div>
                    );
                  }

                  return (
                    <div
                      key={msg.id}
                      className={`flex flex-col ${isTeacher ? "items-end" : "items-start"}`}
                    >
                      <div className="flex items-center gap-1.5 text-[11px] font-semibold text-sahahly-slate mb-1 px-1">
                        {isTeacher ? (
                          <>
                            <User className="h-3 w-3" />
                            <span>{activeLead?.full_name || "Teacher"}</span>
                          </>
                        ) : isHuman ? (
                          <>
                            <UserCheck className="h-3 w-3 text-sahahly-teal" />
                            <span className="text-sahahly-tealText">
                              Human Sales Rep ({activeConversation.taken_over_by || "Sahahly Sales"})
                            </span>
                          </>
                        ) : (
                          <>
                            <Bot className="h-3 w-3 text-sahahly-blue" />
                            <span>Sahahly AI Assistant</span>
                          </>
                        )}
                      </div>

                      <div
                        dir={msgDir}
                        className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm leading-relaxed whitespace-pre-wrap shadow-sm ${
                          isTeacher
                            ? "bg-sahahly-blue text-white rounded-ee-sm"
                            : isHuman
                            ? "bg-sahahly-okBg text-sahahly-navy border border-[#B5E4CA] rounded-es-sm"
                            : "bg-white text-sahahly-navy border border-sahahly-border rounded-es-sm"
                        }`}
                      >
                        {formatInlineBold(msg.content)}
                      </div>

                      {/* Extracted fields badge on teacher turn */}
                      {isTeacher && Object.keys(msg.extracted_updates || {}).length > 0 && (
                        <div className="mt-1.5 flex flex-wrap justify-end gap-1 max-w-[85%]">
                          {Object.entries(msg.extracted_updates).map(([k, v]) => (
                            <span
                              key={k}
                              className="inline-flex items-center gap-1 rounded-md bg-[#E8F2FF] px-2 py-0.5 text-[10px] font-bold text-sahahly-blueStrong"
                            >
                              <CheckCircle2 className="h-2.5 w-2.5" />
                              {k}: {String(v)}
                            </span>
                          ))}
                        </div>
                      )}

                      {/* Verified RAG sources cited on AI turn */}
                      {!isTeacher && !isHuman && (msg.rag_sources || []).length > 0 && (
                        <div className="mt-1.5 flex flex-wrap gap-1 max-w-[85%]">
                          {msg.rag_sources.slice(0, 3).map((src, idx) => (
                            <span
                              key={idx}
                              className="inline-flex items-center gap-1 rounded-md bg-sahahly-surface2 border border-sahahly-border/70 px-2 py-0.5 text-[10px] font-semibold text-sahahly-slate"
                            >
                              <BookOpen className="h-2.5 w-2.5 text-sahahly-blue" />
                              KB: {src.title}
                            </span>
                          ))}
                        </div>
                      )}
                    </div>
                  );
                })}
                <div ref={messagesEndRef} />
              </>
            )}
          </div>

          {/* Demo Step Quick Prompts (real live messages!) */}
          {activeConversation && !activeConversation.ai_paused && stepsToShow.length > 0 && (
            <div className="px-4 py-2.5 border-t border-sahahly-border bg-[#F5F9FF]">
              <div className="text-[11px] font-bold text-sahahly-blueStrong mb-1.5">
                Demo Quick-Send Steps (runs live through AI & RAG backend):
              </div>
              <div className="flex flex-wrap gap-1.5">
                {stepsToShow.map((step, i) => (
                  <button
                    key={i}
                    type="button"
                    disabled={sending}
                    onClick={() => sendMessageText(step)}
                    dir="rtl"
                    className="rounded-lg border border-[#C3DDFD] bg-white px-2.5 py-1.5 text-[11px] font-semibold text-sahahly-navy hover:bg-[#E8F2FF] transition-colors text-start"
                  >
                    <span className="font-extrabold text-sahahly-blue me-1">#{i + 1}</span>
                    {step.length > 64 ? `${step.slice(0, 64)}...` : step}
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Handoff Banner when AI Paused */}
          {activeConversation?.ai_paused && (
            <div className="px-4 py-3 border-t border-[#F3D89B] bg-sahahly-warnBg flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2 text-xs font-semibold text-sahahly-warnText">
                <AlertTriangle className="h-4 w-4 shrink-0" />
                <span>
                  Automated AI replies are paused for Human Handoff. A sales representative can reply from the Handoffs tab.
                </span>
              </div>
              <button
                type="button"
                onClick={onGoToHandoffs}
                className="rounded-lg bg-sahahly-navy px-3 py-1.5 text-xs font-bold text-white hover:opacity-90"
              >
                Open Handoffs Queue →
              </button>
            </div>
          )}

          {/* Message Composer */}
          <form
            onSubmit={handleSubmit}
            className="p-3.5 border-t border-sahahly-border bg-white flex items-center gap-2.5"
          >
            <input
              type="text"
              disabled={!activeConversation || sending}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={
                lang === "ar"
                  ? "اكتب رسالة المدرس بالعربي أو الإنجليزي..."
                  : "Type teacher message in Egyptian Arabic or English..."
              }
              className="flex-1 rounded-xl border border-sahahly-border bg-sahahly-bg/60 px-4 py-2.5 text-sm text-sahahly-navy focus:outline-none focus:border-sahahly-blue focus:bg-white disabled:opacity-50"
            />
            <button
              type="submit"
              disabled={!activeConversation || !input.trim() || sending}
              className="sahahly-btn-primary inline-flex items-center gap-1.5 px-4 py-2.5 text-sm"
            >
              <Send className="h-4 w-4" />
              {sending ? "..." : lang === "ar" ? "إرسال" : "Send"}
            </button>
          </form>
        </div>

        {/* Right: Live Qualification & Scoring Intelligence Panel */}
        <div className="xl:col-span-4 space-y-4">
          {activeLead ? (
            <>
              <div className="sahahly-card p-4 space-y-3">
                <div className="flex items-center justify-between gap-2">
                  <h3 className="text-sm font-extrabold text-sahahly-navy">
                    Live Extracted Profile
                  </h3>
                  <StatusBadge status={activeLead.lead_status} />
                </div>

                <div className="grid grid-cols-2 gap-2 text-xs">
                  <MiniField label="Curriculum" value={activeLead.curriculum || "Waiting..."} />
                  <MiniField label="Subject" value={activeLead.subject || "Waiting..."} />
                  <MiniField
                    label="Students"
                    value={activeLead.student_count ? `${activeLead.student_count}` : "Waiting..."}
                  />
                  <MiniField label="LMS" value={activeLead.current_lms || "Waiting..."} />
                </div>

                <div className="rounded-xl bg-sahahly-bg/70 border border-sahahly-border p-2.5 text-xs">
                  <div className="text-[10px] font-bold uppercase text-sahahly-slate">
                    Recommended Service
                  </div>
                  <div className="mt-1">
                    <ServiceBadge service={activeLead.recommended_service} />
                  </div>
                </div>

                <div className="rounded-xl bg-sahahly-bg/70 border border-sahahly-border p-2.5 text-xs">
                  <div className="text-[10px] font-bold uppercase text-sahahly-slate">
                    Main Challenges
                  </div>
                  <div className="mt-1 text-sahahly-navy">
                    {activeLead.main_challenges || "Not extracted yet"}
                  </div>
                </div>
              </div>

              {/* Live Deterministic Score */}
              <div className="sahahly-card p-4 space-y-3">
                <div className="flex items-center justify-between">
                  <div>
                    <h3 className="text-sm font-extrabold text-sahahly-navy">
                      Deterministic Lead Score
                    </h3>
                    <p className="text-[11px] text-sahahly-slate">
                      Backend rules · Engine mode: {lastMode}
                    </p>
                  </div>
                  <div className="text-end">
                    <div className="text-2xl font-extrabold text-sahahly-navy tabular-nums">
                      {activeLead.lead_score}
                    </div>
                    <TemperatureBadge temp={activeLead.lead_temperature} />
                  </div>
                </div>

                {activeLead.score_breakdown && (
                  <div className="space-y-2 pt-1">
                    {activeLead.score_breakdown.factors.map((f) => (
                      <div key={f.factor} className="space-y-0.5">
                        <div className="flex justify-between text-[11px]">
                          <span className="font-semibold text-sahahly-navy">{f.factor}</span>
                          <span className="font-bold text-sahahly-slate tabular-nums">
                            {f.points}/{f.max_points}
                          </span>
                        </div>
                        <ScoreBar
                          score={f.max_points > 0 ? Math.round((f.points / f.max_points) * 100) : 0}
                          temp={f.points >= f.max_points * 0.7 ? "Hot" : f.points > 0 ? "Warm" : "Cold"}
                        />
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </>
          ) : (
            <div className="sahahly-card p-5 text-xs text-sahahly-slate">
              Start a conversation to watch live profile extraction, RAG grounding, and deterministic lead scoring update in real time.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function formatInlineBold(text: string): React.ReactNode {
  const parts = text.split(/(\*\*[^*]+\*\*)/g);
  return parts.map((part, idx) => {
    if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
      return (
        <strong key={idx} className="font-bold">
          {part.slice(2, -2)}
        </strong>
      );
    }
    return <React.Fragment key={idx}>{part}</React.Fragment>;
  });
}

function MiniField({ label, value }: { label: string; value: string }) {
  const filled = value !== "Waiting...";
  return (
    <div
      className={`rounded-xl border p-2.5 ${
        filled
          ? "border-[#C3DDFD] bg-[#F5F9FF]"
          : "border-sahahly-border bg-sahahly-bg/50"
      }`}
    >
      <div className="text-[10px] font-bold uppercase text-sahahly-slate">{label}</div>
      <div className={`mt-0.5 font-bold ${filled ? "text-sahahly-navy" : "text-sahahly-slate/70"}`}>
        {value}
      </div>
    </div>
  );
}
