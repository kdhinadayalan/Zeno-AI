import React, { useEffect, useState } from 'react';
import { Activity, CheckCircle2, ShieldAlert, XCircle } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { apiFetch } from '../services/api';
import type { ApprovalItem } from '../types';

interface ExecutionRow {
  id: string;
  user_prompt: string;
  intent: string;
  selected_agents: string[];
  status: string;
  total_duration_ms: number;
  created_at: string;
  tasks: Array<{
    id: string;
    agent_name: string;
    task_type: string;
    status: string;
    duration_ms: number;
  }>;
}

export function AgentActivityPage() {
  const { theme } = useAuth();
  const isDark = theme === 'dark';
  const [executions, setExecutions] = useState<ExecutionRow[]>([]);
  const [approvals, setApprovals] = useState<ApprovalItem[]>([]);

  const load = async () => {
    const [ex, ap] = await Promise.all([
      apiFetch<ExecutionRow[]>('/executions'),
      apiFetch<ApprovalItem[]>('/approvals'),
    ]);
    setExecutions(ex);
    setApprovals(ap);
  };

  useEffect(() => {
    load().catch(() => {});
  }, []);

  const decide = async (id: string, decision: 'approve' | 'reject') => {
    await apiFetch(`/approvals/${id}/decision`, {
      method: 'POST',
      body: JSON.stringify({ decision }),
    });
    await load();
  };

  const cardBg = isDark ? 'border-slate-800 bg-[#0F172A]' : 'border-slate-200 bg-white';

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex items-center gap-2">
        <Activity className="h-5 w-5 text-cyan-400" />
        <h2 className="text-xl font-bold">Agent Activity & Human-in-the-Loop Approvals</h2>
      </div>

      {/* Approvals */}
      <div className={`rounded-2xl border p-5 space-y-3 ${cardBg}`}>
        <h3 className="text-sm font-semibold flex items-center gap-2">
          <ShieldAlert className="h-4 w-4 text-amber-400" /> Action Approvals Queue
        </h3>
        {approvals.length === 0 && <p className="text-xs text-slate-400">No proposed actions yet.</p>}
        <div className="space-y-2">
          {approvals.map((a) => (
            <div key={a.id} className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-800 p-3 text-xs">
              <div>
                <p className="font-semibold">{a.summary}</p>
                <p className="text-slate-400">
                  Action: {a.action_type} | Status: <span className="text-cyan-400">{a.status}</span>
                  {a.result_message ? ` — ${a.result_message}` : ''}
                </p>
              </div>
              {a.status === 'pending' && (
                <div className="flex gap-2">
                  <button
                    onClick={() => decide(a.id, 'approve')}
                    className="inline-flex items-center gap-1 rounded-lg bg-emerald-500 px-3 py-1.5 font-semibold text-slate-950"
                  >
                    <CheckCircle2 className="h-3.5 w-3.5" /> Approve
                  </button>
                  <button
                    onClick={() => decide(a.id, 'reject')}
                    className="inline-flex items-center gap-1 rounded-lg bg-rose-500/20 px-3 py-1.5 text-rose-300"
                  >
                    <XCircle className="h-3.5 w-3.5" /> Reject
                  </button>
                </div>
              )}
            </div>
          ))}
        </div>
      </div>

      {/* Executions */}
      <div className={`rounded-2xl border p-5 space-y-3 ${cardBg}`}>
        <h3 className="text-sm font-semibold">Manager Agent Execution Traces</h3>
        {executions.length === 0 && <p className="text-xs text-slate-400">No agent executions yet.</p>}
        <div className="space-y-3">
          {executions.map((ex) => (
            <div key={ex.id} className="rounded-xl border border-slate-800 p-4 text-xs space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="font-semibold text-sm">{ex.user_prompt}</p>
                <span className="text-slate-400">{ex.total_duration_ms} ms</span>
              </div>
              <div className="flex flex-wrap gap-1.5">
                <span className="rounded bg-slate-800 px-2 py-0.5 text-slate-300">Intent: {ex.intent}</span>
                {ex.selected_agents.map((ag) => (
                  <span key={ag} className="rounded bg-cyan-500/15 px-2 py-0.5 text-cyan-400">
                    {ag}
                  </span>
                ))}
              </div>
              {ex.tasks.length > 0 && (
                <div className="border-t border-slate-800/70 pt-2 space-y-1">
                  {ex.tasks.map((t) => (
                    <div key={t.id} className="flex justify-between text-slate-400">
                      <span>{t.agent_name} ({t.task_type})</span>
                      <span>{t.status} | {t.duration_ms} ms</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
