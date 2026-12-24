"use client";

import React from "react";
import {
  BookOpen,
  Globe,
  LayoutDashboard,
  MessageSquareText,
  PhoneCall,
  Settings,
  UserCheck,
  Users,
} from "lucide-react";
import type { NavSection, UILang } from "@/lib/types";
import { t } from "@/lib/i18n";

interface SidebarProps {
  active: NavSection;
  onNavigate: (section: NavSection) => void;
  lang: UILang;
  onToggleLang: () => void;
  pendingHandoffs: number;
  llmMode?: string;
}

export function Sidebar({
  active,
  onNavigate,
  lang,
  onToggleLang,
  pendingHandoffs,
  llmMode,
}: SidebarProps) {
  const dict = t(lang);

  const items: { id: NavSection; label: string; icon: React.ReactNode; badge?: number }[] = [
    { id: "overview", label: dict.nav.overview, icon: <LayoutDashboard className="h-4 w-4" /> },
    { id: "leads", label: dict.nav.leads, icon: <Users className="h-4 w-4" /> },
    { id: "chat", label: dict.nav.chat, icon: <MessageSquareText className="h-4 w-4" /> },
    {
      id: "handoffs",
      label: dict.nav.handoffs,
      icon: <UserCheck className="h-4 w-4" />,
      badge: pendingHandoffs,
    },
    { id: "knowledge", label: dict.nav.knowledge, icon: <BookOpen className="h-4 w-4" /> },
    { id: "settings", label: dict.nav.settings, icon: <Settings className="h-4 w-4" /> },
  ];

  return (
    <aside className="w-full lg:w-64 shrink-0 bg-white border-b lg:border-b-0 lg:border-e border-sahahly-border flex flex-col justify-between">
      <div>
        {/* Brand Header */}
        <div className="px-5 py-5 border-b border-sahahly-border flex items-center justify-between gap-2">
          <div className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-xl bg-sahahly-blue text-white flex items-center justify-center font-extrabold text-lg shadow-btn">
              S
            </div>
            <div>
              <div className="text-base font-extrabold tracking-tight text-sahahly-navy leading-tight">
                Sahahly
              </div>
              <div className="text-[11px] font-medium text-sahahly-slate">{dict.brandSub}</div>
            </div>
          </div>

          <button
            type="button"
            onClick={onToggleLang}
            title="Switch interface language (EN / AR)"
            className="inline-flex items-center gap-1.5 rounded-lg border border-sahahly-border bg-sahahly-surface2 px-2.5 py-1.5 text-xs font-semibold text-sahahly-navy hover:bg-sahahly-stripe transition-colors"
          >
            <Globe className="h-3.5 w-3.5 text-sahahly-blue" />
            {lang === "en" ? "عربي" : "EN"}
          </button>
        </div>

        {/* Navigation */}
        <nav className="p-3 flex lg:flex-col gap-1 overflow-x-auto">
          {items.map((item) => {
            const isActive = active === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => onNavigate(item.id)}
                className={`flex items-center justify-between gap-2.5 rounded-xl px-3.5 py-2.5 text-sm font-semibold whitespace-nowrap transition-all ${
                  isActive
                    ? "bg-[#E8F2FF] text-sahahly-blueStrong shadow-sm"
                    : "text-sahahly-slate hover:bg-sahahly-surface2 hover:text-sahahly-navy"
                }`}
              >
                <span className="flex items-center gap-2.5">
                  <span className={isActive ? "text-sahahly-blue" : "text-sahahly-slate"}>
                    {item.icon}
                  </span>
                  {item.label}
                </span>
                {typeof item.badge === "number" && item.badge > 0 && (
                  <span className="inline-flex h-5 min-w-5 items-center justify-center rounded-full bg-[#D97706] px-1.5 text-[11px] font-bold text-white">
                    {item.badge}
                  </span>
                )}
              </button>
            );
          })}
        </nav>
      </div>

      {/* Footer Capability Status */}
      <div className="hidden lg:block p-4 border-t border-sahahly-border space-y-2.5">
        <div className="rounded-xl bg-sahahly-surface2 p-3 border border-sahahly-border/70">
          <div className="flex items-center justify-between text-xs font-semibold text-sahahly-navy">
            <span className="flex items-center gap-1.5">
              <PhoneCall className="h-3.5 w-3.5 text-sahahly-slate" />
              {lang === "ar" ? "قناة الصوت (Voice)" : "Voice Channel"}
            </span>
            <span className="rounded-md bg-white px-1.5 py-0.5 text-[10px] font-bold text-sahahly-slate border border-sahahly-border">
              {lang === "ar" ? "مستقبلاً" : "Future"}
            </span>
          </div>
          <p className="mt-1 text-[11px] leading-relaxed text-sahahly-slate">
            {lang === "ar"
              ? "المحرك جاهز لتعدد القنوات. الدردشة Web Chat مفعّلة في هذا الإصدار."
              : "Channel-independent backend ready. Web Chat is active in this MVP."}
          </p>
        </div>

        <div className="flex items-center justify-between px-1 text-[11px] text-sahahly-slate">
          <span>{lang === "ar" ? "وضع المحرك:" : "AI Mode:"}</span>
          <span
            className={`font-semibold ${
              llmMode === "ollama" || llmMode === "openai_compatible"
                ? "text-sahahly-tealText"
                : "text-sahahly-warnText"
            }`}
          >
            {llmMode === "ollama"
              ? "Ollama (Local LLM)"
              : llmMode === "openai_compatible"
              ? "External LLM"
              : lang === "ar"
              ? "وضع بديل (RAG فقط)"
              : "Fallback (RAG Only)"}
          </span>
        </div>
      </div>
    </aside>
  );
}
