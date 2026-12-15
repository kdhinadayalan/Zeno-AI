import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  Bot,
  Briefcase,
  CheckSquare,
  FileText,
  Globe,
  Headphones,
  Presentation,
  ShieldAlert,
} from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { apiFetch } from '../services/api';
import type { ApprovalItem, DocumentItem, RecordingItem, TaskItem } from '../types';

export function HomePage() {
  const { user, theme } = useAuth();
  const isDark = theme === 'dark';
  const [counts, setCounts] = useState({ docs: 0, tasks: 0, recordings: 0, approvals: 0 });
  const [health, setHealth] = useState<{ ai_provider: string; database_dialect: string } | null>(null);

  useEffect(() => {
    Promise.allSettled([
      apiFetch<DocumentItem[]>('/documents'),
      apiFetch<TaskItem[]>('/tasks'),
      apiFetch<RecordingItem[]>('/listen/recordings'),
      apiFetch<ApprovalItem[]>('/approvals?status=pending'),
      apiFetch<{ ai_provider: string; database_dialect: string }>('/health'),
    ]).then(([docs, tasks, recs, apps, hlth]) => {
      setCounts({
        docs: docs.status === 'fulfilled' ? docs.value.length : 0,
        tasks: tasks.status === 'fulfilled' ? tasks.value.length : 0,
        recordings: recs.status === 'fulfilled' ? recs.value.length : 0,
        approvals: apps.status === 'fulfilled' ? apps.value.length : 0,
      });
      if (hlth.status === 'fulfilled') setHealth(hlth.value);
    });
  }, []);

  const cardBg = isDark
    ? 'border-slate-800 bg-[#0F172A]'
    : 'border-slate-200 bg-white shadow-sm';

  const quickActions = [
    { to: '/assistant', title: 'Ask ZENO Assistant', desc: 'Chat or speak in English & Tamil', icon: Bot, color: 'text-cyan-400' },
    { to: '/listen', title: 'Listen & Explain', desc: 'Record lectures/meetings & export notes', icon: Headphones, color: 'text-emerald-400' },
    { to: '/documents', title: 'Analyze Documents', desc: 'Upload PDF, DOCX, PPTX, XLSX for RAG', icon: FileText, color: 'text-blue-400' },
    { to: '/research', title: 'Research Studio', desc: 'Cited web & academic synthesis', icon: Globe, color: 'text-indigo-400' },
    { to: '/presentations', title: 'Presentation Studio', desc: 'Slide explanations, viva & PPTX export', icon: Presentation, color: 'text-amber-400' },
    { to: '/business', title: 'Business & Finance', desc: 'KPIs, cash runway & org briefings', icon: Briefcase, color: 'text-purple-400' },
  ];

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className={`rounded-2xl border p-6 ${cardBg}`}>
        <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
          <div>
            <h2 className="text-2xl font-bold tracking-tight">
              Welcome back, {user?.name}
            </h2>
            <p className={`mt-1 text-sm ${isDark ? 'text-slate-400' : 'text-slate-600'}`}>
              ZENO AI coordinates 11 specialist agents across your Web and Android workspace.
            </p>
          </div>
          {health && (
            <div className="flex flex-wrap gap-2 text-xs">
              <span className="rounded-lg border border-cyan-500/30 bg-cyan-500/10 px-3 py-1.5 text-cyan-400">
                AI Mode: {health.ai_provider}
              </span>
              <span className="rounded-lg border border-slate-700 bg-slate-800/40 px-3 py-1.5">
                DB: {health.database_dialect}
              </span>
            </div>
          )}
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        <div className={`rounded-2xl border p-4 ${cardBg}`}>
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Listen & Explain</span>
            <Headphones className="h-4 w-4 text-emerald-400" />
          </div>
          <p className="mt-2 text-2xl font-bold">{counts.recordings}</p>
          <p className="text-xs text-slate-400">Saved recordings</p>
        </div>

        <div className={`rounded-2xl border p-4 ${cardBg}`}>
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Documents</span>
            <FileText className="h-4 w-4 text-blue-400" />
          </div>
          <p className="mt-2 text-2xl font-bold">{counts.docs}</p>
          <p className="text-xs text-slate-400">Indexed files</p>
        </div>

        <div className={`rounded-2xl border p-4 ${cardBg}`}>
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Tasks</span>
            <CheckSquare className="h-4 w-4 text-cyan-400" />
          </div>
          <p className="mt-2 text-2xl font-bold">{counts.tasks}</p>
          <p className="text-xs text-slate-400">Tracked items</p>
        </div>

        <div className={`rounded-2xl border p-4 ${cardBg}`}>
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Pending Approvals</span>
            <ShieldAlert className="h-4 w-4 text-amber-400" />
          </div>
          <p className="mt-2 text-2xl font-bold">{counts.approvals}</p>
          <p className="text-xs text-slate-400">Awaiting review</p>
        </div>
      </div>

      <div>
        <h3 className="mb-3 text-sm font-semibold uppercase tracking-wider text-slate-400">
          Quick Actions
        </h3>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {quickActions.map((qa) => {
            const Icon = qa.icon;
            return (
              <Link
                key={qa.to}
                to={qa.to}
                className={`group rounded-2xl border p-5 transition hover:border-cyan-500/50 ${cardBg}`}
              >
                <Icon className={`h-6 w-6 ${qa.color} mb-3`} />
                <h4 className="font-semibold group-hover:text-cyan-400 transition-colors">
                  {qa.title}
                </h4>
                <p className={`mt-1 text-xs ${isDark ? 'text-slate-400' : 'text-slate-600'}`}>
                  {qa.desc}
                </p>
              </Link>
            );
          })}
        </div>
      </div>

      <div className={`rounded-2xl border p-5 ${cardBg} flex items-center justify-between`}>
        <div className="flex items-center gap-3">
          <Activity className="h-5 w-5 text-cyan-400" />
          <div>
            <p className="text-sm font-semibold">Multi-Agent Transparency</p>
            <p className="text-xs text-slate-400">
              Inspect every Manager Agent routing decision, specialist execution time, and approval request.
            </p>
          </div>
        </div>
        <Link
          to="/activity"
          className="rounded-xl border border-cyan-500/40 bg-cyan-500/10 px-4 py-2 text-xs font-semibold text-cyan-400 hover:bg-cyan-500/20"
        >
          View Agent Monitor
        </Link>
      </div>
    </div>
  );
}
