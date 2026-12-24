"use client";

import React, { useCallback, useEffect, useState } from "react";
import { AlertCircle, RefreshCw, ShieldCheck } from "lucide-react";
import { api } from "@/lib/api";
import { t } from "@/lib/i18n";
import type {
  Conversation,
  DashboardOverview,
  HandoffItem,
  KnowledgeDoc,
  Lead,
  NavSection,
  ScoringConfig,
  UILang,
} from "@/lib/types";
import { AiChatView } from "@/components/AiChatView";
import { HandoffsView } from "@/components/HandoffsView";
import { KnowledgeBaseView } from "@/components/KnowledgeBaseView";
import { LeadDetailPanel } from "@/components/LeadDetailPanel";
import { LeadsView } from "@/components/LeadsView";
import { OverviewView } from "@/components/OverviewView";
import { SettingsView } from "@/components/SettingsView";
import { Sidebar } from "@/components/Sidebar";

export default function SahahlySalesPlatformPage() {
  const [lang, setLang] = useState<UILang>("en");
  const [section, setSection] = useState<NavSection>("overview");

  const [overview, setOverview] = useState<DashboardOverview | null>(null);
  const [leads, setLeads] = useState<Lead[]>([]);
  const [handoffs, setHandoffs] = useState<HandoffItem[]>([]);
  const [knowledgeDocs, setKnowledgeDocs] = useState<KnowledgeDoc[]>([]);
  const [scoringConfig, setScoringConfig] = useState<ScoringConfig | null>(null);

  const [selectedLead, setSelectedLead] = useState<Lead | null>(null);
  const [activeChatLead, setActiveChatLead] = useState<Lead | null>(null);
  const [activeConversation, setActiveConversation] = useState<Conversation | null>(null);
  const [suggestedSteps, setSuggestedSteps] = useState<string[]>([]);

  const [loading, setLoading] = useState(true);
  const [backendError, setBackendError] = useState<string | null>(null);

  const refreshAll = useCallback(async () => {
    try {
      const [ov, allLeads, allHandoffs, docs, cfg] = await Promise.all([
        api.getOverview(),
        api.listLeads(),
        api.listHandoffs(),
        api.listKnowledge(),
        api.getScoringConfig(),
      ]);
      setOverview(ov);
      setLeads(allLeads);
      setHandoffs(allHandoffs);
      setKnowledgeDocs(docs);
      setScoringConfig(cfg);
      setBackendError(null);

      // Keep selected lead drawer fresh if open
      setSelectedLead((prev) => (prev ? allLeads.find((l) => l.id === prev.id) || null : null));
    } catch (err) {
      setBackendError(
        err instanceof Error
          ? err.message
          : "Unable to reach the Sahahly FastAPI backend via /api proxy (ensure backend is running on port 8000)."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshAll();
  }, [refreshAll]);

  const handleOpenChatForLead = async (lead: Lead) => {
    try {
      const res = await api.startConversation({ lead_id: lead.id, channel: "WEB_CHAT" });
      setActiveConversation(res.conversation);
      setActiveChatLead(res.lead);
      setSuggestedSteps([]);
      setSelectedLead(null);
      setSection("chat");
      await refreshAll();
    } catch (err) {
      setBackendError(err instanceof Error ? err.message : "Failed to open chat");
    }
  };

  const handleLaunchAhmedDemo = async () => {
    try {
      const res = await api.launchAhmedDemo();
      setActiveConversation(res.conversation);
      setActiveChatLead(res.lead);
      setSuggestedSteps(res.suggested_steps);
      setSelectedLead(null);
      setSection("chat");
      await refreshAll();
    } catch (err) {
      setBackendError(err instanceof Error ? err.message : "Failed to launch Ahmed demo");
    }
  };

  const dict = t(lang);

  return (
    <div dir={lang === "ar" ? "rtl" : "ltr"} className="min-h-screen flex flex-col lg:flex-row bg-sahahly-bg">
      <Sidebar
        active={section}
        onNavigate={setSection}
        lang={lang}
        onToggleLang={() => setLang((prev) => (prev === "en" ? "ar" : "en"))}
        pendingHandoffs={overview?.pending_handoffs ?? 0}
        llmMode={overview?.llm_status?.active_mode}
      />

      <main className="flex-1 min-w-0 flex flex-col">
        {/* Top Demo & Guardrail Strip */}
        <header className="bg-white/90 backdrop-blur border-b border-sahahly-border px-6 py-2.5 flex flex-wrap items-center justify-between gap-2 text-xs">
          <div className="flex items-center gap-2 text-sahahly-slate font-medium">
            <ShieldCheck className="h-4 w-4 text-sahahly-teal shrink-0" />
            <span>{dict.demoBanner}</span>
          </div>
          <button
            type="button"
            onClick={() => refreshAll()}
            className="inline-flex items-center gap-1.5 rounded-lg border border-sahahly-border bg-sahahly-surface2 px-2.5 py-1 text-[11px] font-semibold text-sahahly-navy hover:bg-sahahly-stripe"
          >
            <RefreshCw className={`h-3 w-3 ${loading ? "animate-spin" : ""}`} />
            {lang === "ar" ? "تحديث" : "Refresh"}
          </button>
        </header>

        {/* Main Content Container */}
        <div className="p-5 lg:p-7 max-w-[1440px] w-full mx-auto flex-1">
          {backendError && (
            <div className="mb-5 rounded-2xl border border-[#F9C6C3] bg-[#FEECEB] px-5 py-4 text-xs text-[#B42318] flex items-start gap-2.5">
              <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
              <div>
                <div className="font-bold">Backend Connection Notice</div>
                <div className="mt-0.5">{backendError}</div>
              </div>
            </div>
          )}

          {section === "overview" && (
            <OverviewView
              overview={overview}
              lang={lang}
              onNavigate={setSection}
              onSelectLead={setSelectedLead}
              onLaunchAhmedDemo={handleLaunchAhmedDemo}
            />
          )}

          {section === "leads" && (
            <LeadsView
              leads={leads}
              lang={lang}
              onRefresh={refreshAll}
              onSelectLead={setSelectedLead}
              onOpenChatForLead={handleOpenChatForLead}
            />
          )}

          {section === "chat" && (
            <AiChatView
              leads={leads}
              activeLead={activeChatLead}
              activeConversation={activeConversation}
              suggestedSteps={suggestedSteps}
              lang={lang}
              onConversationChange={(conv, lead, steps) => {
                setActiveConversation(conv);
                setActiveChatLead(lead);
                if (steps !== undefined) setSuggestedSteps(steps);
              }}
              onRefreshAll={refreshAll}
              onGoToHandoffs={() => setSection("handoffs")}
            />
          )}

          {section === "handoffs" && (
            <HandoffsView handoffs={handoffs} lang={lang} onRefreshAll={refreshAll} />
          )}

          {section === "knowledge" && (
            <KnowledgeBaseView docs={knowledgeDocs} lang={lang} onRefresh={refreshAll} />
          )}

          {section === "settings" && (
            <SettingsView
              scoringConfig={scoringConfig}
              overview={overview}
              lang={lang}
              onUpdated={refreshAll}
            />
          )}
        </div>
      </main>

      {/* Slide-over Lead Details Drawer */}
      {selectedLead && (
        <LeadDetailPanel
          lead={selectedLead}
          lang={lang}
          onClose={() => setSelectedLead(null)}
          onUpdated={async (updated) => {
            setSelectedLead(updated);
            await refreshAll();
          }}
          onOpenChatForLead={handleOpenChatForLead}
          onOpenHandoffs={() => {
            setSelectedLead(null);
            setSection("handoffs");
          }}
        />
      )}
    </div>
  );
}
