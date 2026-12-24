"use client";

import React, { useEffect, useState } from "react";
import {
  CheckCircle2,
  Edit3,
  MessageSquareText,
  Save,
  ShieldCheck,
  ShieldOff,
  UserCheck,
  X,
} from "lucide-react";
import { api } from "@/lib/api";
import type { Conversation, Lead, UILang } from "@/lib/types";
import { ScoreBar, ServiceBadge, StatusBadge, TemperatureBadge } from "./Badges";

interface LeadDetailPanelProps {
  lead: Lead;
  lang: UILang;
  onClose: () => void;
  onUpdated: (lead: Lead) => void;
  onOpenChatForLead: (lead: Lead) => void;
  onOpenHandoffs: () => void;
}

export function LeadDetailPanel({
  lead,
  lang,
  onClose,
  onUpdated,
  onOpenChatForLead,
  onOpenHandoffs,
}: LeadDetailPanelProps) {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [editing, setEditing] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [form, setForm] = useState({
    full_name: lead.full_name,
    phone_number: lead.phone_number,
    email: lead.email || "",
    curriculum: lead.curriculum || "",
    subject: lead.subject || "",
    student_count: lead.student_count?.toString() || "",
    current_lms: lead.current_lms || "",
    main_challenges: lead.main_challenges || "",
    lead_status: lead.lead_status,
    recommended_service: lead.recommended_service,
    preferred_language: lead.preferred_language,
    consent_whatsapp: lead.consent_whatsapp,
    consent_voice: lead.consent_voice,
    consent_email: lead.consent_email,
  });

  useEffect(() => {
    setForm({
      full_name: lead.full_name,
      phone_number: lead.phone_number,
      email: lead.email || "",
      curriculum: lead.curriculum || "",
      subject: lead.subject || "",
      student_count: lead.student_count?.toString() || "",
      current_lms: lead.current_lms || "",
      main_challenges: lead.main_challenges || "",
      lead_status: lead.lead_status,
      recommended_service: lead.recommended_service,
      preferred_language: lead.preferred_language,
      consent_whatsapp: lead.consent_whatsapp,
      consent_voice: lead.consent_voice,
      consent_email: lead.consent_email,
    });
    api
      .getLeadConversations(lead.id)
      .then(setConversations)
      .catch(() => setConversations([]));
  }, [lead]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      const updated = await api.updateLead(lead.id, {
        full_name: form.full_name,
        phone_number: form.phone_number,
        email: form.email || null,
        curriculum: form.curriculum || null,
        subject: form.subject || null,
        student_count: form.student_count ? parseInt(form.student_count, 10) : null,
        current_lms: form.current_lms || null,
        main_challenges: form.main_challenges || null,
        lead_status: form.lead_status,
        recommended_service: form.recommended_service,
        preferred_language: form.preferred_language,
        consent_whatsapp: form.consent_whatsapp,
        consent_voice: form.consent_voice,
        consent_email: form.consent_email,
      });
      onUpdated(updated);
      setEditing(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update lead");
    } finally {
      setSaving(false);
    }
  };

  const latestConv = conversations[conversations.length - 1];

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-sahahly-navy/35 backdrop-blur-[2px]">
      <div className="relative h-full w-full max-w-2xl overflow-y-auto bg-white shadow-2xl border-s border-sahahly-border flex flex-col">
        {/* Header */}
        <div className="sticky top-0 z-10 flex items-center justify-between gap-3 border-b border-sahahly-border bg-white/95 backdrop-blur px-6 py-4">
          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <h2 className="text-lg font-extrabold text-sahahly-navy">{lead.full_name}</h2>
              {lead.is_demo && (
                <span className="rounded bg-sahahly-surface2 px-2 py-0.5 text-[10px] font-bold text-sahahly-slate">
                  DEMO DATA
                </span>
              )}
              <TemperatureBadge temp={lead.lead_temperature} />
              <StatusBadge status={lead.lead_status} />
            </div>
            <p className="text-xs text-sahahly-slate mt-0.5">
              {lead.phone_number} {lead.email ? `· ${lead.email}` : ""} · Source: {lead.source}
            </p>
          </div>

          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-2 text-sahahly-slate hover:bg-sahahly-surface2 hover:text-sahahly-navy"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Body */}
        <div className="p-6 space-y-6 flex-1">
          {/* Quick Actions */}
          <div className="flex flex-wrap items-center gap-2.5">
            <button
              type="button"
              onClick={() => onOpenChatForLead(lead)}
              className="sahahly-btn-primary inline-flex items-center gap-1.5 px-3.5 py-2 text-xs"
            >
              <MessageSquareText className="h-3.5 w-3.5" />
              {lang === "ar" ? "فتح المحادثة الذكية" : "Open AI Sales Chat"}
            </button>

            {lead.handoff_required && (
              <button
                type="button"
                onClick={onOpenHandoffs}
                className="inline-flex items-center gap-1.5 rounded-lg bg-sahahly-warnBg px-3.5 py-2 text-xs font-bold text-sahahly-warnText border border-[#F3D89B]"
              >
                <UserCheck className="h-3.5 w-3.5" />
                {lang === "ar" ? "إدارة التحويل للمبيعات" : "Manage Human Handoff"}
              </button>
            )}

            <button
              type="button"
              onClick={() => setEditing((v) => !v)}
              className="sahahly-btn-secondary inline-flex items-center gap-1.5 px-3.5 py-2 text-xs"
            >
              <Edit3 className="h-3.5 w-3.5" />
              {editing ? (lang === "ar" ? "إلغاء التعديل" : "Cancel Edit") : lang === "ar" ? "تعديل البيانات" : "Edit Lead"}
            </button>
          </div>

          {error && (
            <div className="rounded-xl bg-[#FEECEB] border border-[#F9C6C3] px-4 py-3 text-xs font-medium text-[#B42318]">
              {error}
            </div>
          )}

          {/* Profile or Edit Form */}
          {editing ? (
            <form onSubmit={handleSave} className="rounded-2xl border border-sahahly-border bg-sahahly-bg/60 p-4 space-y-3">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-[11px] font-bold text-sahahly-slate mb-1">Full Name</label>
                  <input
                    value={form.full_name}
                    onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                    required
                    className="w-full rounded-lg border border-sahahly-border bg-white px-3 py-2 text-sm text-sahahly-navy"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-bold text-sahahly-slate mb-1">Phone Number</label>
                  <input
                    value={form.phone_number}
                    onChange={(e) => setForm({ ...form, phone_number: e.target.value })}
                    required
                    className="w-full rounded-lg border border-sahahly-border bg-white px-3 py-2 text-sm text-sahahly-navy"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-bold text-sahahly-slate mb-1">Email</label>
                  <input
                    value={form.email}
                    onChange={(e) => setForm({ ...form, email: e.target.value })}
                    className="w-full rounded-lg border border-sahahly-border bg-white px-3 py-2 text-sm text-sahahly-navy"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-bold text-sahahly-slate mb-1">Curriculum</label>
                  <select
                    value={form.curriculum}
                    onChange={(e) => setForm({ ...form, curriculum: e.target.value })}
                    className="w-full rounded-lg border border-sahahly-border bg-white px-3 py-2 text-sm text-sahahly-navy"
                  >
                    <option value="">Not specified</option>
                    <option value="IGCSE">IGCSE</option>
                    <option value="American">American</option>
                    <option value="IB">IB</option>
                    <option value="National">National</option>
                    <option value="French Bac">French Bac</option>
                  </select>
                </div>
                <div>
                  <label className="block text-[11px] font-bold text-sahahly-slate mb-1">Subject</label>
                  <input
                    value={form.subject}
                    onChange={(e) => setForm({ ...form, subject: e.target.value })}
                    className="w-full rounded-lg border border-sahahly-border bg-white px-3 py-2 text-sm text-sahahly-navy"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-bold text-sahahly-slate mb-1">Number of Students</label>
                  <input
                    type="number"
                    min={0}
                    value={form.student_count}
                    onChange={(e) => setForm({ ...form, student_count: e.target.value })}
                    className="w-full rounded-lg border border-sahahly-border bg-white px-3 py-2 text-sm text-sahahly-navy"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-bold text-sahahly-slate mb-1">Current LMS</label>
                  <input
                    value={form.current_lms}
                    onChange={(e) => setForm({ ...form, current_lms: e.target.value })}
                    className="w-full rounded-lg border border-sahahly-border bg-white px-3 py-2 text-sm text-sahahly-navy"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-bold text-sahahly-slate mb-1">Recommended Service</label>
                  <select
                    value={form.recommended_service}
                    onChange={(e) => setForm({ ...form, recommended_service: e.target.value })}
                    className="w-full rounded-lg border border-sahahly-border bg-white px-3 py-2 text-sm text-sahahly-navy"
                  >
                    <option value="Undecided">Undecided</option>
                    <option value="Teacher Tools">Teacher Tools</option>
                    <option value="Managed Service">Managed Service</option>
                    <option value="Both">Both</option>
                  </select>
                </div>
                <div>
                  <label className="block text-[11px] font-bold text-sahahly-slate mb-1">Lead Status</label>
                  <select
                    value={form.lead_status}
                    onChange={(e) => setForm({ ...form, lead_status: e.target.value })}
                    className="w-full rounded-lg border border-sahahly-border bg-white px-3 py-2 text-sm text-sahahly-navy"
                  >
                    <option value="New">New</option>
                    <option value="Contacted">Contacted</option>
                    <option value="Engaged">Engaged</option>
                    <option value="Qualified">Qualified</option>
                    <option value="Human Handoff">Human Handoff</option>
                    <option value="Demo Scheduled">Demo Scheduled</option>
                  </select>
                </div>
                <div>
                  <label className="block text-[11px] font-bold text-sahahly-slate mb-1">Language</label>
                  <select
                    value={form.preferred_language}
                    onChange={(e) => setForm({ ...form, preferred_language: e.target.value })}
                    className="w-full rounded-lg border border-sahahly-border bg-white px-3 py-2 text-sm text-sahahly-navy"
                  >
                    <option value="ar">Arabic</option>
                    <option value="en">English</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-[11px] font-bold text-sahahly-slate mb-1">Main Challenges</label>
                <textarea
                  rows={2}
                  value={form.main_challenges}
                  onChange={(e) => setForm({ ...form, main_challenges: e.target.value })}
                  className="w-full rounded-lg border border-sahahly-border bg-white px-3 py-2 text-sm text-sahahly-navy"
                />
              </div>

              <div className="flex flex-wrap gap-4 pt-1 text-xs text-sahahly-navy">
                <label className="inline-flex items-center gap-1.5">
                  <input
                    type="checkbox"
                    checked={form.consent_whatsapp}
                    onChange={(e) => setForm({ ...form, consent_whatsapp: e.target.checked })}
                  />
                  WhatsApp Consent
                </label>
                <label className="inline-flex items-center gap-1.5">
                  <input
                    type="checkbox"
                    checked={form.consent_voice}
                    onChange={(e) => setForm({ ...form, consent_voice: e.target.checked })}
                  />
                  Voice Consent
                </label>
                <label className="inline-flex items-center gap-1.5">
                  <input
                    type="checkbox"
                    checked={form.consent_email}
                    onChange={(e) => setForm({ ...form, consent_email: e.target.checked })}
                  />
                  Email Consent
                </label>
              </div>

              <button
                type="submit"
                disabled={saving}
                className="sahahly-btn-primary inline-flex items-center gap-1.5 px-4 py-2 text-xs"
              >
                <Save className="h-3.5 w-3.5" />
                {saving ? "Saving..." : "Save & Recalculate Score"}
              </button>
            </form>
          ) : (
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
              <InfoTile label="Curriculum" value={lead.curriculum || "—"} />
              <InfoTile label="Subject" value={lead.subject || "—"} />
              <InfoTile label="Students" value={lead.student_count?.toString() || "—"} />
              <InfoTile label="Current LMS" value={lead.current_lms || "—"} />
              <InfoTile label="Language" value={lead.preferred_language === "ar" ? "Arabic" : "English"} />
              <div className="rounded-xl border border-sahahly-border bg-sahahly-bg/50 p-3">
                <div className="text-[11px] font-semibold text-sahahly-slate">Recommended Service</div>
                <div className="mt-1">
                  <ServiceBadge service={lead.recommended_service} />
                </div>
              </div>
              <div className="col-span-2 sm:col-span-3 rounded-xl border border-sahahly-border bg-sahahly-bg/50 p-3">
                <div className="text-[11px] font-semibold text-sahahly-slate">Main Challenges</div>
                <div className="mt-1 text-sm text-sahahly-navy">
                  {lead.main_challenges || "Not captured yet"}
                </div>
              </div>
            </div>
          )}

          {/* Channel Consent Guardrails */}
          <div className="rounded-2xl border border-sahahly-border p-4">
            <h3 className="text-xs font-bold uppercase tracking-wider text-sahahly-slate mb-3">
              Channel Consent Status (Outbound Guardrail)
            </h3>
            <div className="flex flex-wrap gap-2">
              <ConsentPill label="Web Chat" allowed={lead.consent_web_chat} />
              <ConsentPill label="WhatsApp" allowed={lead.consent_whatsapp} />
              <ConsentPill label="Voice" allowed={lead.consent_voice} />
              <ConsentPill label="Email" allowed={lead.consent_email} />
            </div>
          </div>

          {/* Deterministic Score Breakdown */}
          {lead.score_breakdown && (
            <div className="rounded-2xl border border-sahahly-border p-4 space-y-3">
              <div className="flex items-center justify-between gap-2">
                <div>
                  <h3 className="text-sm font-bold text-sahahly-navy">
                    Deterministic Lead Score Breakdown
                  </h3>
                  <p className="text-xs text-sahahly-slate mt-0.5">
                    {lead.score_breakdown.explanation}
                  </p>
                </div>
                <div className="text-end shrink-0">
                  <div className="text-2xl font-extrabold text-sahahly-navy tabular-nums">
                    {lead.score_breakdown.total_score}/100
                  </div>
                  <TemperatureBadge temp={lead.score_breakdown.classification} />
                </div>
              </div>

              <div className="space-y-2.5 pt-2">
                {lead.score_breakdown.factors.map((f) => (
                  <div key={f.factor} className="space-y-1">
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-semibold text-sahahly-navy">{f.factor}</span>
                      <span className="font-bold text-sahahly-slate tabular-nums">
                        {f.points} / {f.max_points} pts
                      </span>
                    </div>
                    <ScoreBar
                      score={f.max_points > 0 ? Math.round((f.points / f.max_points) * 100) : 0}
                      temp={f.points >= f.max_points * 0.7 ? "Hot" : f.points > 0 ? "Warm" : "Cold"}
                    />
                    <p className="text-[11px] text-sahahly-slate">{f.reason}</p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* AI Sales Summary */}
          {lead.ai_summary && (
            <div className="rounded-2xl border border-[#C3DDFD] bg-[#F5F9FF] p-4 space-y-2.5">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-bold text-sahahly-navy">AI-Generated Sales Summary</h3>
                {lead.handoff_required && (
                  <span className="rounded-full bg-sahahly-warnBg px-2.5 py-0.5 text-[11px] font-bold text-sahahly-warnText">
                    Handoff: {lead.handoff_status}
                  </span>
                )}
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs">
                <div>
                  <span className="font-semibold text-sahahly-slate">Buying Intent: </span>
                  <span className="text-sahahly-navy font-medium">{lead.ai_summary.buying_intent}</span>
                </div>
                <div>
                  <span className="font-semibold text-sahahly-slate">Interested Service: </span>
                  <span className="text-sahahly-navy font-medium">{lead.ai_summary.interested_service}</span>
                </div>
              </div>
              {lead.ai_summary.questions_and_objections.length > 0 && (
                <div className="text-xs">
                  <div className="font-semibold text-sahahly-slate mb-1">Questions & Objections:</div>
                  <ul className="list-disc ps-5 space-y-0.5 text-sahahly-navy">
                    {lead.ai_summary.questions_and_objections.map((q, i) => (
                      <li key={i}>{q}</li>
                    ))}
                  </ul>
                </div>
              )}
              <div className="rounded-xl bg-white border border-[#D3E5FD] p-3 text-xs">
                <span className="font-bold text-sahahly-blueStrong">Recommended Next Action: </span>
                <span className="text-sahahly-navy">{lead.ai_summary.recommended_next_action}</span>
              </div>
            </div>
          )}

          {/* Conversation History */}
          <div className="rounded-2xl border border-sahahly-border p-4">
            <h3 className="text-sm font-bold text-sahahly-navy mb-3">
              Conversation History ({latestConv ? latestConv.messages.length : 0} messages)
            </h3>
            {!latestConv || latestConv.messages.length === 0 ? (
              <p className="text-xs text-sahahly-slate">
                No conversation started yet. Click &ldquo;Open AI Sales Chat&rdquo; to engage this lead.
              </p>
            ) : (
              <div className="space-y-2.5 max-h-80 overflow-y-auto pe-1">
                {latestConv.messages.map((m) => (
                  <div
                    key={m.id}
                    dir={m.language === "ar" ? "rtl" : "ltr"}
                    className={`rounded-xl px-3.5 py-2.5 text-xs leading-relaxed ${
                      m.sender_type === "teacher"
                        ? "bg-sahahly-blue text-white ms-8"
                        : m.sender_type === "human_agent"
                        ? "bg-sahahly-okBg text-sahahly-navy border border-[#B5E4CA] me-8"
                        : m.sender_type === "system"
                        ? "bg-sahahly-surface2 text-sahahly-slate text-center italic"
                        : "bg-sahahly-surface2 text-sahahly-navy me-8"
                    }`}
                  >
                    <div className="text-[10px] font-bold opacity-75 mb-1 flex items-center gap-1">
                      {m.sender_type === "teacher"
                        ? "Teacher"
                        : m.sender_type === "human_agent"
                        ? `Human Sales Rep (${lead.assigned_rep || "Sales"})`
                        : m.sender_type === "system"
                        ? "System"
                        : "Sahahly AI Assistant"}
                      {m.sender_type === "human_agent" && <CheckCircle2 className="h-3 w-3" />}
                    </div>
                    <div className="whitespace-pre-wrap">{m.content}</div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

function InfoTile({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-xl border border-sahahly-border bg-sahahly-bg/50 p-3">
      <div className="text-[11px] font-semibold text-sahahly-slate">{label}</div>
      <div className="mt-1 text-sm font-bold text-sahahly-navy">{value}</div>
    </div>
  );
}

function ConsentPill({ label, allowed }: { label: string; allowed: boolean }) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1 text-xs font-semibold ${
        allowed
          ? "bg-sahahly-okBg text-sahahly-okText"
          : "bg-sahahly-surface2 text-sahahly-slate"
      }`}
    >
      {allowed ? <ShieldCheck className="h-3.5 w-3.5" /> : <ShieldOff className="h-3.5 w-3.5" />}
      {label}: {allowed ? "Verified" : "Blocked"}
    </span>
  );
}
