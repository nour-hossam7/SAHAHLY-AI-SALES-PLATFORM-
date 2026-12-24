"use client";

import React, { useEffect, useState } from "react";
import { CheckCircle2, Cpu, Save, ShieldCheck, Sliders } from "lucide-react";
import { api } from "@/lib/api";
import type { DashboardOverview, ScoringConfig, UILang } from "@/lib/types";
import { t } from "@/lib/i18n";

interface SettingsViewProps {
  scoringConfig: ScoringConfig | null;
  overview: DashboardOverview | null;
  lang: UILang;
  onUpdated: () => Promise<void>;
}

export function SettingsView({
  scoringConfig,
  overview,
  lang,
  onUpdated,
}: SettingsViewProps) {
  const dict = t(lang);
  const [form, setForm] = useState({
    hot_threshold: 70,
    warm_threshold: 40,
    weight_business_need: 20,
    weight_student_count: 25,
    weight_buying_intent: 20,
    weight_urgency: 10,
    weight_service_fit: 15,
    weight_demo_interest: 10,
  });
  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (scoringConfig) {
      setForm({
        hot_threshold: scoringConfig.hot_threshold,
        warm_threshold: scoringConfig.warm_threshold,
        weight_business_need: scoringConfig.weight_business_need,
        weight_student_count: scoringConfig.weight_student_count,
        weight_buying_intent: scoringConfig.weight_buying_intent,
        weight_urgency: scoringConfig.weight_urgency,
        weight_service_fit: scoringConfig.weight_service_fit,
        weight_demo_interest: scoringConfig.weight_demo_interest,
      });
    }
  }, [scoringConfig]);

  const totalWeight =
    form.weight_business_need +
    form.weight_student_count +
    form.weight_buying_intent +
    form.weight_urgency +
    form.weight_service_fit +
    form.weight_demo_interest;

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    setSavedMsg(null);
    try {
      await api.updateScoringConfig(form);
      await onUpdated();
      setSavedMsg("Scoring rules updated and all leads deterministically rescored.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save scoring config");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-extrabold text-sahahly-navy">{dict.settingsTitle}</h1>
        <p className="text-xs text-sahahly-slate mt-0.5">{dict.settingsSub}</p>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
        {/* Deterministic Lead Scoring Configuration */}
        <form onSubmit={handleSave} className="xl:col-span-7 sahahly-card p-6 space-y-4">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <Sliders className="h-4 w-4 text-sahahly-blue" />
              <h2 className="text-base font-extrabold text-sahahly-navy">
                Deterministic Lead Scoring Rules (Demo Thresholds)
              </h2>
            </div>
            <span className="rounded-lg bg-sahahly-surface2 px-2.5 py-1 text-xs font-bold text-sahahly-navy">
              Weight Sum: {totalWeight} pts
            </span>
          </div>

          <p className="text-xs text-sahahly-slate">
            Scores are normalized to 0–100 by deterministic backend logic — never invented by the LLM.
            Note: Hot (70–100), Warm (40–69), Cold (0–39) are initial configurable demo thresholds.
          </p>

          {error && (
            <div className="rounded-xl bg-[#FEECEB] px-3.5 py-2.5 text-xs text-[#B42318]">
              {error}
            </div>
          )}
          {savedMsg && (
            <div className="rounded-xl bg-sahahly-okBg px-3.5 py-2.5 text-xs font-semibold text-sahahly-okText flex items-center gap-2">
              <CheckCircle2 className="h-4 w-4" />
              {savedMsg}
            </div>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-1">
            <NumberField
              label={lang === "ar" ? "الحد الأدنى للعميل الساخن (Hot Min)" : "Hot Lead Minimum Score"}
              value={form.hot_threshold}
              onChange={(v) => setForm({ ...form, hot_threshold: v })}
            />
            <NumberField
              label={lang === "ar" ? "الحد الأدنى للعميل المهتم (Warm Min)" : "Warm Lead Minimum Score"}
              value={form.warm_threshold}
              onChange={(v) => setForm({ ...form, warm_threshold: v })}
            />
            <NumberField
              label="Business Need Weight"
              value={form.weight_business_need}
              onChange={(v) => setForm({ ...form, weight_business_need: v })}
            />
            <NumberField
              label="Student Count Weight"
              value={form.weight_student_count}
              onChange={(v) => setForm({ ...form, weight_student_count: v })}
            />
            <NumberField
              label="Buying Intent Weight"
              value={form.weight_buying_intent}
              onChange={(v) => setForm({ ...form, weight_buying_intent: v })}
            />
            <NumberField
              label="Urgency Weight"
              value={form.weight_urgency}
              onChange={(v) => setForm({ ...form, weight_urgency: v })}
            />
            <NumberField
              label="Service Fit Weight"
              value={form.weight_service_fit}
              onChange={(v) => setForm({ ...form, weight_service_fit: v })}
            />
            <NumberField
              label="Demo Interest Weight"
              value={form.weight_demo_interest}
              onChange={(v) => setForm({ ...form, weight_demo_interest: v })}
            />
          </div>

          <button
            type="submit"
            disabled={saving}
            className="sahahly-btn-primary inline-flex items-center gap-2 px-5 py-2.5 text-xs"
          >
            <Save className="h-4 w-4" />
            {saving ? "Saving..." : "Save & Recalculate All Leads"}
          </button>
        </form>

        {/* Right Column: LLM Provider Status & Guardrails */}
        <div className="xl:col-span-5 space-y-4">
          <div className="sahahly-card p-5 space-y-3">
            <div className="flex items-center gap-2">
              <Cpu className="h-4 w-4 text-sahahly-blue" />
              <h2 className="text-base font-extrabold text-sahahly-navy">
                LLM Provider Status
              </h2>
            </div>

            {overview?.llm_status ? (
              <div className="space-y-2 text-xs">
                <StatusRow label="Configured Provider" value={overview.llm_status.configured_provider} />
                <StatusRow label="Active Runtime Mode" value={overview.llm_status.active_mode} />
                <StatusRow
                  label="Local Ollama"
                  value={
                    overview.llm_status.ollama_reachable
                      ? `Connected (${overview.llm_status.ollama_model})`
                      : `Not reachable (${overview.llm_status.ollama_url})`
                  }
                />
                <StatusRow
                  label="External API Provider"
                  value={
                    overview.llm_status.external_configured
                      ? `Configured (${overview.llm_status.external_model})`
                      : "Not configured (optional)"
                  }
                />
                <StatusRow
                  label="Verified RAG Fallback"
                  value="Active & Ready (zero-crash guarantee)"
                />
              </div>
            ) : (
              <p className="text-xs text-sahahly-slate">Checking provider status...</p>
            )}
          </div>

          <div className="sahahly-card p-5 space-y-3">
            <div className="flex items-center gap-2">
              <ShieldCheck className="h-4 w-4 text-sahahly-teal" />
              <h2 className="text-base font-extrabold text-sahahly-navy">
                Data Safety & Business Guardrails
              </h2>
            </div>

            <ul className="space-y-2 text-xs text-sahahly-slate leading-relaxed list-disc ps-4">
              <li>
                <strong className="text-sahahly-navy">Zero Unconsented Outreach:</strong> Imported CSV leads never trigger automatic WhatsApp, voice, or email messages.
              </li>
              <li>
                <strong className="text-sahahly-navy">Per-Channel Consent:</strong> Consent is stored separately for Web Chat, WhatsApp, Voice, and Email.
              </li>
              <li>
                <strong className="text-sahahly-navy">Human Commercial Control:</strong> Pricing, discounts, and custom terms always pause AI and escalate to human sales reps.
              </li>
              <li>
                <strong className="text-sahahly-navy">Verified Knowledge Only:</strong> AI answers strictly from approved Sahahly website content — never invents features or prices.
              </li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
}

function NumberField({
  label,
  value,
  onChange,
}: {
  label: string;
  value: number;
  onChange: (val: number) => void;
}) {
  return (
    <div>
      <label className="block text-xs font-bold text-sahahly-slate mb-1">{label}</label>
      <input
        type="number"
        min={0}
        max={95}
        value={value}
        onChange={(e) => onChange(Number(e.target.value) || 0)}
        className="w-full rounded-xl border border-sahahly-border bg-sahahly-bg/50 px-3 py-2 text-sm font-bold text-sahahly-navy focus:bg-white focus:border-sahahly-blue focus:outline-none"
      />
    </div>
  );
}

function StatusRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between gap-2 rounded-xl bg-sahahly-bg/60 border border-sahahly-border px-3 py-2">
      <span className="font-semibold text-sahahly-slate">{label}</span>
      <span className="font-bold text-sahahly-navy text-end">{value}</span>
    </div>
  );
}
