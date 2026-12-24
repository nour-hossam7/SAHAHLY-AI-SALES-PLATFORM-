"use client";

import React, { useRef, useState } from "react";
import {
  Download,
  MessageSquareText,
  Plus,
  Search,
  ShieldAlert,
  Upload,
  X,
} from "lucide-react";
import { api } from "@/lib/api";
import type { CSVImportResult, Lead, UILang } from "@/lib/types";
import { t } from "@/lib/i18n";
import { ScoreBar, ServiceBadge, StatusBadge, TemperatureBadge } from "./Badges";

interface LeadsViewProps {
  leads: Lead[];
  lang: UILang;
  onRefresh: () => Promise<void>;
  onSelectLead: (lead: Lead) => void;
  onOpenChatForLead: (lead: Lead) => void;
}

const SAMPLE_CSV = `full_name,phone_number,email,curriculum,subject,student_count,current_lms,main_challenges,preferred_language,recommended_service,is_demo
Hossam El-Din (Demo CSV),+20 109 555 0201,hossam.math@example.com,IGCSE,Mathematics,180,Google Classroom,Marking weekly past papers and mock exams takes all weekend,ar,Managed Service,true
Laila Mansour (Demo CSV),+20 109 555 0202,laila.chem@example.com,American,Chemistry,95,Google Classroom,Need faster homework grading and parent progress reports,en,Teacher Tools,true
Tarek Soliman (Demo CSV),+20 109 555 0203,tarek.bio@example.com,IB,Biology,210,Moodle,Overwhelmed with mock paper correction and student follow-up,ar,Managed Service,true
Mariam Farouk (Demo CSV),+20 109 555 0204,mariam.eng@example.com,National,English,60,WhatsApp / Manual,Parents constantly ask for monthly feedback updates,ar,Undecided,true
`;

export function LeadsView({
  leads,
  lang,
  onRefresh,
  onSelectLead,
  onOpenChatForLead,
}: LeadsViewProps) {
  const dict = t(lang);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("All");
  const [tempFilter, setTempFilter] = useState("All");
  const [serviceFilter, setServiceFilter] = useState("All");

  const [showAddModal, setShowAddModal] = useState(false);
  const [showCsvModal, setShowCsvModal] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [csvResult, setCsvResult] = useState<CSVImportResult | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const [newLead, setNewLead] = useState({
    full_name: "",
    phone_number: "",
    email: "",
    curriculum: "IGCSE",
    subject: "",
    student_count: "",
    current_lms: "Google Classroom",
    main_challenges: "",
    preferred_language: "ar",
    recommended_service: "Undecided",
  });

  const filteredLeads = leads.filter((lead) => {
    const q = search.trim().toLowerCase();
    const matchesSearch =
      !q ||
      lead.full_name.toLowerCase().includes(q) ||
      lead.phone_number.toLowerCase().includes(q) ||
      (lead.email || "").toLowerCase().includes(q) ||
      (lead.curriculum || "").toLowerCase().includes(q) ||
      (lead.subject || "").toLowerCase().includes(q) ||
      (lead.main_challenges || "").toLowerCase().includes(q);
    const matchesStatus = statusFilter === "All" || lead.lead_status === statusFilter;
    const matchesTemp = tempFilter === "All" || lead.lead_temperature === tempFilter;
    const matchesService = serviceFilter === "All" || lead.recommended_service === serviceFilter;
    return matchesSearch && matchesStatus && matchesTemp && matchesService;
  });

  const handleCreateLead = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      await api.createLead({
        full_name: newLead.full_name,
        phone_number: newLead.phone_number,
        email: newLead.email || null,
        curriculum: newLead.curriculum || null,
        subject: newLead.subject || null,
        student_count: newLead.student_count ? parseInt(newLead.student_count, 10) : null,
        current_lms: newLead.current_lms || null,
        main_challenges: newLead.main_challenges || null,
        preferred_language: newLead.preferred_language,
        recommended_service: newLead.recommended_service,
        is_demo: false,
      });
      await onRefresh();
      setShowAddModal(false);
      setNewLead({
        full_name: "",
        phone_number: "",
        email: "",
        curriculum: "IGCSE",
        subject: "",
        student_count: "",
        current_lms: "Google Classroom",
        main_challenges: "",
        preferred_language: "ar",
        recommended_service: "Undecided",
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create lead");
    } finally {
      setSubmitting(false);
    }
  };

  const handleCsvUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    const file = fileInputRef.current?.files?.[0];
    if (!file) {
      setError("Please select a .csv file to import.");
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      const res = await api.importLeadsCSV(file);
      setCsvResult(res);
      await onRefresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "CSV import failed");
    } finally {
      setSubmitting(false);
    }
  };

  const downloadSampleCsv = () => {
    const blob = new Blob([SAMPLE_CSV], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "sahahly_demo_teachers.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-5">
      {/* Header & Action Buttons */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-sahahly-navy">
            {lang === "ar" ? "إدارة المدرسين (Leads)" : "Teacher Leads Management"}
          </h1>
          <p className="text-xs text-sahahly-slate mt-0.5">
            {lang === "ar"
              ? "نظّم قائمة الانتظار، استورد ملفات CSV بأمان بدون إرسال تلقائي، وافتح ملف أي مدرس."
              : "Organize waitlist teachers, import CSV safely with zero automatic outreach, and inspect deterministic scores."}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <button
            type="button"
            onClick={() => {
              setCsvResult(null);
              setError(null);
              setShowCsvModal(true);
            }}
            className="sahahly-btn-secondary inline-flex items-center gap-2 px-3.5 py-2.5 text-xs"
          >
            <Upload className="h-4 w-4 text-sahahly-blue" />
            {dict.importCsv}
          </button>
          <button
            type="button"
            onClick={() => {
              setError(null);
              setShowAddModal(true);
            }}
            className="sahahly-btn-primary inline-flex items-center gap-2 px-4 py-2.5 text-xs"
          >
            <Plus className="h-4 w-4" />
            {dict.addLead}
          </button>
        </div>
      </div>

      {/* Filters Bar */}
      <div className="sahahly-card p-4 flex flex-col lg:flex-row gap-3 items-stretch lg:items-center">
        <div className="relative flex-1">
          <Search className="h-4 w-4 text-sahahly-slate absolute top-1/2 -translate-y-1/2 start-3.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder={dict.searchPlaceholder}
            className="w-full rounded-xl border border-sahahly-border bg-sahahly-bg/60 ps-10 pe-3 py-2 text-sm text-sahahly-navy placeholder:text-sahahly-slate/70 focus:outline-none focus:border-sahahly-blue focus:bg-white"
          />
        </div>

        <div className="flex flex-wrap gap-2">
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-xl border border-sahahly-border bg-white px-3 py-2 text-xs font-semibold text-sahahly-navy"
          >
            <option value="All">{dict.allStatuses}</option>
            <option value="New">New</option>
            <option value="Contacted">Contacted</option>
            <option value="Engaged">Engaged</option>
            <option value="Qualified">Qualified</option>
            <option value="Human Handoff">Human Handoff</option>
            <option value="Demo Scheduled">Demo Scheduled</option>
          </select>

          <select
            value={tempFilter}
            onChange={(e) => setTempFilter(e.target.value)}
            className="rounded-xl border border-sahahly-border bg-white px-3 py-2 text-xs font-semibold text-sahahly-navy"
          >
            <option value="All">{dict.allTemps}</option>
            <option value="Hot">Hot (70–100)</option>
            <option value="Warm">Warm (40–69)</option>
            <option value="Cold">Cold (0–39)</option>
          </select>

          <select
            value={serviceFilter}
            onChange={(e) => setServiceFilter(e.target.value)}
            className="rounded-xl border border-sahahly-border bg-white px-3 py-2 text-xs font-semibold text-sahahly-navy"
          >
            <option value="All">{dict.allServices}</option>
            <option value="Managed Service">Managed Service</option>
            <option value="Teacher Tools">Teacher Tools</option>
            <option value="Both">Both</option>
            <option value="Undecided">Undecided</option>
          </select>
        </div>
      </div>

      {/* Leads Table */}
      <div className="sahahly-card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-start border-collapse">
            <thead>
              <tr className="bg-sahahly-surface2/80 border-b border-sahahly-border text-[11px] font-bold uppercase tracking-wider text-sahahly-slate">
                <th className="px-4 py-3 text-start">{dict.table.teacher}</th>
                <th className="px-4 py-3 text-start">{dict.table.curriculum}</th>
                <th className="px-4 py-3 text-start">{dict.table.subject}</th>
                <th className="px-4 py-3 text-start">{dict.table.students}</th>
                <th className="px-4 py-3 text-start">{dict.table.score}</th>
                <th className="px-4 py-3 text-start">{dict.table.status}</th>
                <th className="px-4 py-3 text-start">{dict.table.service}</th>
                <th className="px-4 py-3 text-end">{dict.table.actions}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-sahahly-border/60 text-sm">
              {filteredLeads.length === 0 ? (
                <tr>
                  <td colSpan={8} className="px-6 py-10 text-center text-sm text-sahahly-slate">
                    No matching teacher leads found.
                  </td>
                </tr>
              ) : (
                filteredLeads.map((lead) => (
                  <tr
                    key={lead.id}
                    onClick={() => onSelectLead(lead)}
                    className="cursor-pointer hover:bg-sahahly-surface2/60 transition-colors"
                  >
                    <td className="px-4 py-3.5">
                      <div className="font-bold text-sahahly-navy flex items-center gap-1.5">
                        {lead.full_name}
                        {lead.is_demo && (
                          <span className="rounded bg-sahahly-surface2 px-1.5 py-0.5 text-[10px] font-bold text-sahahly-slate">
                            DEMO
                          </span>
                        )}
                      </div>
                      <div className="text-xs text-sahahly-slate">{lead.phone_number}</div>
                    </td>
                    <td className="px-4 py-3.5 text-xs font-semibold text-sahahly-navy">
                      {lead.curriculum || "—"}
                    </td>
                    <td className="px-4 py-3.5 text-xs text-sahahly-navy">
                      {lead.subject || "—"}
                    </td>
                    <td className="px-4 py-3.5 text-xs font-bold tabular-nums text-sahahly-navy">
                      {lead.student_count ?? "—"}
                    </td>
                    <td className="px-4 py-3.5">
                      <div className="flex items-center gap-2">
                        <TemperatureBadge temp={lead.lead_temperature} />
                        <ScoreBar score={lead.lead_score} temp={lead.lead_temperature} />
                      </div>
                    </td>
                    <td className="px-4 py-3.5">
                      <StatusBadge status={lead.lead_status} />
                    </td>
                    <td className="px-4 py-3.5">
                      <ServiceBadge service={lead.recommended_service} />
                    </td>
                    <td className="px-4 py-3.5 text-end" onClick={(e) => e.stopPropagation()}>
                      <button
                        type="button"
                        onClick={() => onOpenChatForLead(lead)}
                        className="inline-flex items-center gap-1 rounded-lg border border-sahahly-border bg-white px-2.5 py-1.5 text-xs font-semibold text-sahahly-blueStrong hover:bg-[#E8F2FF] transition-colors"
                      >
                        <MessageSquareText className="h-3.5 w-3.5" />
                        Chat
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Add Lead Modal */}
      {showAddModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-sahahly-navy/40 p-4 backdrop-blur-[2px]">
          <div className="w-full max-w-lg rounded-2xl bg-white border border-sahahly-border shadow-2xl overflow-hidden">
            <div className="flex items-center justify-between border-b border-sahahly-border px-6 py-4">
              <h2 className="text-base font-extrabold text-sahahly-navy">
                {lang === "ar" ? "إضافة مدرس جديد" : "Add Teacher Lead"}
              </h2>
              <button
                type="button"
                onClick={() => setShowAddModal(false)}
                className="rounded-lg p-1.5 text-sahahly-slate hover:bg-sahahly-surface2"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <form onSubmit={handleCreateLead} className="p-6 space-y-3.5">
              {error && (
                <div className="rounded-xl bg-[#FEECEB] px-3 py-2 text-xs text-[#B42318]">
                  {error}
                </div>
              )}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-bold text-sahahly-slate mb-1">Full Name *</label>
                  <input
                    required
                    value={newLead.full_name}
                    onChange={(e) => setNewLead({ ...newLead, full_name: e.target.value })}
                    placeholder="e.g., Dr. Hany Samir"
                    className="w-full rounded-xl border border-sahahly-border px-3 py-2 text-sm text-sahahly-navy"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-sahahly-slate mb-1">Phone Number *</label>
                  <input
                    required
                    value={newLead.phone_number}
                    onChange={(e) => setNewLead({ ...newLead, phone_number: e.target.value })}
                    placeholder="+20 100 000 0000"
                    className="w-full rounded-xl border border-sahahly-border px-3 py-2 text-sm text-sahahly-navy"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-sahahly-slate mb-1">Email (Optional)</label>
                  <input
                    type="email"
                    value={newLead.email}
                    onChange={(e) => setNewLead({ ...newLead, email: e.target.value })}
                    placeholder="teacher@example.com"
                    className="w-full rounded-xl border border-sahahly-border px-3 py-2 text-sm text-sahahly-navy"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-sahahly-slate mb-1">Curriculum</label>
                  <select
                    value={newLead.curriculum}
                    onChange={(e) => setNewLead({ ...newLead, curriculum: e.target.value })}
                    className="w-full rounded-xl border border-sahahly-border px-3 py-2 text-sm text-sahahly-navy bg-white"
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
                  <label className="block text-xs font-bold text-sahahly-slate mb-1">Subject</label>
                  <input
                    value={newLead.subject}
                    onChange={(e) => setNewLead({ ...newLead, subject: e.target.value })}
                    placeholder="Physics, Maths, Biology..."
                    className="w-full rounded-xl border border-sahahly-border px-3 py-2 text-sm text-sahahly-navy"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-sahahly-slate mb-1">Students</label>
                  <input
                    type="number"
                    min={0}
                    value={newLead.student_count}
                    onChange={(e) => setNewLead({ ...newLead, student_count: e.target.value })}
                    placeholder="e.g., 150"
                    className="w-full rounded-xl border border-sahahly-border px-3 py-2 text-sm text-sahahly-navy"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-sahahly-slate mb-1">Current LMS</label>
                  <input
                    value={newLead.current_lms}
                    onChange={(e) => setNewLead({ ...newLead, current_lms: e.target.value })}
                    placeholder="Google Classroom"
                    className="w-full rounded-xl border border-sahahly-border px-3 py-2 text-sm text-sahahly-navy"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-sahahly-slate mb-1">Preferred Language</label>
                  <select
                    value={newLead.preferred_language}
                    onChange={(e) => setNewLead({ ...newLead, preferred_language: e.target.value })}
                    className="w-full rounded-xl border border-sahahly-border px-3 py-2 text-sm text-sahahly-navy bg-white"
                  >
                    <option value="ar">Arabic</option>
                    <option value="en">English</option>
                  </select>
                </div>
              </div>
              <div>
                <label className="block text-xs font-bold text-sahahly-slate mb-1">Main Challenges</label>
                <textarea
                  rows={2}
                  value={newLead.main_challenges}
                  onChange={(e) => setNewLead({ ...newLead, main_challenges: e.target.value })}
                  placeholder="e.g., Marking weekly past papers takes too much time"
                  className="w-full rounded-xl border border-sahahly-border px-3 py-2 text-sm text-sahahly-navy"
                />
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowAddModal(false)}
                  className="sahahly-btn-secondary px-4 py-2 text-xs"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="sahahly-btn-primary px-5 py-2 text-xs"
                >
                  {submitting ? "Creating..." : "Create Lead"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* CSV Import Modal */}
      {showCsvModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-sahahly-navy/40 p-4 backdrop-blur-[2px]">
          <div className="w-full max-w-lg rounded-2xl bg-white border border-sahahly-border shadow-2xl overflow-hidden">
            <div className="flex items-center justify-between border-b border-sahahly-border px-6 py-4">
              <h2 className="text-base font-extrabold text-sahahly-navy">
                {lang === "ar" ? "استيراد المدرسين من ملف CSV" : "Import Teacher Leads from CSV"}
              </h2>
              <button
                type="button"
                onClick={() => setShowCsvModal(false)}
                className="rounded-lg p-1.5 text-sahahly-slate hover:bg-sahahly-surface2"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <form onSubmit={handleCsvUpload} className="p-6 space-y-4">
              <div className="rounded-xl bg-[#EEF6FF] border border-[#C3DDFD] p-3.5 flex items-start gap-2.5 text-xs text-sahahly-navy">
                <ShieldAlert className="h-4 w-4 text-sahahly-blue shrink-0 mt-0.5" />
                <div>
                  <strong>Safety Guardrail Active:</strong> Imported leads are saved in{" "}
                  <span className="font-bold">New</span> status only. No automatic WhatsApp,
                  voice, or email outreach is triggered.
                </div>
              </div>

              <div className="flex items-center justify-between rounded-xl border border-dashed border-sahahly-border bg-sahahly-bg/60 p-4">
                <div className="text-xs text-sahahly-slate">
                  Need a ready demo CSV with synthetic teachers?
                </div>
                <button
                  type="button"
                  onClick={downloadSampleCsv}
                  className="sahahly-btn-secondary inline-flex items-center gap-1.5 px-3 py-1.5 text-xs"
                >
                  <Download className="h-3.5 w-3.5 text-sahahly-blue" />
                  Download Sample CSV
                </button>
              </div>

              <div>
                <label className="block text-xs font-bold text-sahahly-slate mb-1.5">
                  Select CSV File (.csv)
                </label>
                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".csv,text/csv"
                  className="block w-full text-xs text-sahahly-navy file:me-3 file:rounded-lg file:border-0 file:bg-sahahly-surface2 file:px-3.5 file:py-2 file:text-xs file:font-bold file:text-sahahly-blueStrong hover:file:bg-sahahly-stripe"
                />
              </div>

              {error && (
                <div className="rounded-xl bg-[#FEECEB] px-3 py-2 text-xs text-[#B42318]">
                  {error}
                </div>
              )}

              {csvResult && (
                <div className="rounded-xl bg-sahahly-okBg border border-[#B5E4CA] p-3.5 text-xs text-sahahly-okText space-y-1">
                  <div className="font-bold">
                    Imported {csvResult.imported_count} teacher lead(s) (skipped {csvResult.skipped_count}).
                  </div>
                  <div>{csvResult.notice}</div>
                </div>
              )}

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowCsvModal(false)}
                  className="sahahly-btn-secondary px-4 py-2 text-xs"
                >
                  Close
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="sahahly-btn-primary inline-flex items-center gap-1.5 px-5 py-2 text-xs"
                >
                  <Upload className="h-3.5 w-3.5" />
                  {submitting ? "Importing..." : "Import CSV Safely"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
