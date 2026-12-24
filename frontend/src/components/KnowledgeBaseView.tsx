"use client";

import React, { useState } from "react";
import {
  BookOpen,
  CheckCircle2,
  ExternalLink,
  Plus,
  Search,
  Sparkles,
  X,
} from "lucide-react";
import { api } from "@/lib/api";
import type { KnowledgeDoc, KnowledgeSearchResult, UILang } from "@/lib/types";
import { t } from "@/lib/i18n";

interface KnowledgeBaseViewProps {
  docs: KnowledgeDoc[];
  lang: UILang;
  onRefresh: () => Promise<void>;
}

export function KnowledgeBaseView({ docs, lang, onRefresh }: KnowledgeBaseViewProps) {
  const dict = t(lang);
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<KnowledgeSearchResult[]>([]);
  const [searching, setSearching] = useState(false);
  const [hasSearched, setHasSearched] = useState(false);

  const [showAdd, setShowAdd] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [form, setForm] = useState({
    title: "",
    category: "Services",
    source_url: "https://sahahly.com/",
    content: "",
    keywords: "",
  });

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;
    setSearching(true);
    setHasSearched(true);
    try {
      const res = await api.searchKnowledge(query.trim());
      setResults(res);
    } catch {
      setResults([]);
    } finally {
      setSearching(false);
    }
  };

  const handleCreateDoc = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await api.createKnowledge(form);
      await onRefresh();
      setShowAdd(false);
      setForm({
        title: "",
        category: "Services",
        source_url: "https://sahahly.com/",
        content: "",
        keywords: "",
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to add document");
    } finally {
      setSaving(false);
    }
  };

  const totalChunks = docs.reduce((acc, d) => acc + d.chunk_count, 0);

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-sahahly-navy">{dict.kbTitle}</h1>
          <p className="text-xs text-sahahly-slate mt-0.5">{dict.kbSub}</p>
        </div>

        <button
          type="button"
          onClick={() => setShowAdd(true)}
          className="sahahly-btn-primary inline-flex items-center gap-1.5 px-4 py-2.5 text-xs shrink-0"
        >
          <Plus className="h-4 w-4" />
          Add Verified Document
        </button>
      </div>

      {/* Live RAG Retrieval Tester */}
      <div className="sahahly-card p-5 space-y-3 bg-gradient-to-br from-white to-[#F5F9FF]">
        <div className="flex items-center justify-between flex-wrap gap-2">
          <div className="flex items-center gap-2 text-sm font-extrabold text-sahahly-navy">
            <Sparkles className="h-4 w-4 text-sahahly-blue" />
            Live Bilingual RAG Retrieval Tester
          </div>
          <span className="text-xs font-semibold text-sahahly-slate">
            {docs.length} verified documents · {totalChunks} indexed chunks
          </span>
        </div>

        <form onSubmit={handleSearch} className="flex flex-col sm:flex-row gap-2.5">
          <div className="relative flex-1">
            <Search className="h-4 w-4 text-sahahly-slate absolute top-1/2 -translate-y-1/2 start-3.5" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder='Try Arabic or English: "تصحيح past papers", "Google Classroom", "Managed Service vs Teacher Tools"'
              className="w-full rounded-xl border border-sahahly-border bg-white ps-10 pe-3 py-2.5 text-sm text-sahahly-navy focus:outline-none focus:border-sahahly-blue"
            />
          </div>
          <button
            type="submit"
            disabled={searching || !query.trim()}
            className="sahahly-btn-primary px-5 py-2.5 text-xs"
          >
            {searching ? "Retrieving..." : "Test RAG Retrieval"}
          </button>
        </form>

        {hasSearched && (
          <div className="pt-2 space-y-2">
            {results.length === 0 ? (
              <div className="rounded-xl bg-sahahly-warnBg px-4 py-3 text-xs font-medium text-sahahly-warnText">
                No verified Knowledge Base chunks matched this query — in live chat, the AI assistant will politely escalate to the human sales team rather than guessing.
              </div>
            ) : (
              results.map((r, i) => (
                <div
                  key={`${r.doc_id}-${i}`}
                  className="rounded-xl bg-white border border-[#C3DDFD] p-3.5 space-y-1"
                >
                  <div className="flex items-center justify-between gap-2 text-xs">
                    <span className="font-bold text-sahahly-blueStrong">{r.title}</span>
                    <span className="rounded-full bg-[#E8F2FF] px-2 py-0.5 text-[10px] font-bold text-sahahly-blueStrong">
                      Relevance: {Math.round(r.score * 100)}%
                    </span>
                  </div>
                  <p className="text-xs text-sahahly-navy leading-relaxed">{r.chunk_text}</p>
                </div>
              ))
            )}
          </div>
        )}
      </div>

      {/* Knowledge Documents Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {docs.map((doc) => (
          <div key={doc.id} className="sahahly-card p-5 flex flex-col justify-between gap-3">
            <div className="space-y-2">
              <div className="flex items-center justify-between gap-2">
                <span className="rounded-lg bg-sahahly-surface2 px-2.5 py-0.5 text-[11px] font-bold text-sahahly-blueStrong">
                  {doc.category}
                </span>
                <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-sahahly-okText">
                  <CheckCircle2 className="h-3.5 w-3.5" />
                  Verified · {doc.chunk_count} chunk{doc.chunk_count > 1 ? "s" : ""}
                </span>
              </div>

              <h3 className="text-sm font-extrabold text-sahahly-navy flex items-start gap-2">
                <BookOpen className="h-4 w-4 text-sahahly-blue shrink-0 mt-0.5" />
                {doc.title}
              </h3>

              <p className="text-xs text-sahahly-slate leading-relaxed">{doc.content}</p>
            </div>

            <div className="pt-2 border-t border-sahahly-border/60 flex items-center justify-between text-[11px]">
              <a
                href={doc.source_url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 font-semibold text-sahahly-blue hover:underline"
              >
                Source: {doc.source_url.replace("https://", "")}
                <ExternalLink className="h-3 w-3" />
              </a>
            </div>
          </div>
        ))}
      </div>

      {/* Add Document Modal */}
      {showAdd && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-sahahly-navy/40 p-4 backdrop-blur-[2px]">
          <div className="w-full max-w-lg rounded-2xl bg-white border border-sahahly-border shadow-2xl overflow-hidden">
            <div className="flex items-center justify-between border-b border-sahahly-border px-6 py-4">
              <h2 className="text-base font-extrabold text-sahahly-navy">
                Add Approved Knowledge Document
              </h2>
              <button
                type="button"
                onClick={() => setShowAdd(false)}
                className="rounded-lg p-1.5 text-sahahly-slate hover:bg-sahahly-surface2"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <form onSubmit={handleCreateDoc} className="p-6 space-y-3.5">
              {error && (
                <div className="rounded-xl bg-[#FEECEB] px-3 py-2 text-xs text-[#B42318]">
                  {error}
                </div>
              )}

              <div>
                <label className="block text-xs font-bold text-sahahly-slate mb-1">Title *</label>
                <input
                  required
                  value={form.title}
                  onChange={(e) => setForm({ ...form, title: e.target.value })}
                  placeholder="e.g., Onboarding Timeline for Education Centers"
                  className="w-full rounded-xl border border-sahahly-border px-3 py-2 text-sm text-sahahly-navy"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-bold text-sahahly-slate mb-1">Category *</label>
                  <input
                    required
                    value={form.category}
                    onChange={(e) => setForm({ ...form, category: e.target.value })}
                    className="w-full rounded-xl border border-sahahly-border px-3 py-2 text-sm text-sahahly-navy"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-sahahly-slate mb-1">Source URL</label>
                  <input
                    value={form.source_url}
                    onChange={(e) => setForm({ ...form, source_url: e.target.value })}
                    className="w-full rounded-xl border border-sahahly-border px-3 py-2 text-sm text-sahahly-navy"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-bold text-sahahly-slate mb-1">
                  Verified Content *
                </label>
                <textarea
                  required
                  rows={4}
                  value={form.content}
                  onChange={(e) => setForm({ ...form, content: e.target.value })}
                  placeholder="Enter only officially approved Sahahly facts (no unverified claims or prices)..."
                  className="w-full rounded-xl border border-sahahly-border px-3 py-2 text-sm text-sahahly-navy"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-sahahly-slate mb-1">
                  Retrieval Keywords (optional)
                </label>
                <input
                  value={form.keywords}
                  onChange={(e) => setForm({ ...form, keywords: e.target.value })}
                  placeholder="e.g., onboarding centers setup timeline"
                  className="w-full rounded-xl border border-sahahly-border px-3 py-2 text-sm text-sahahly-navy"
                />
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowAdd(false)}
                  className="sahahly-btn-secondary px-4 py-2 text-xs"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={saving}
                  className="sahahly-btn-primary px-5 py-2 text-xs"
                >
                  {saving ? "Saving..." : "Save to Knowledge Base"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
