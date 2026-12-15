import React, { useEffect, useState } from 'react';
import { Activity, BarChart3, CheckCircle2, Play, ShieldAlert, XCircle } from 'lucide-react';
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

interface EvalMetrics {
  routing_accuracy: number;
  task_completion_rate: number;
  groundedness_score: number;
  avg_latency_ms: number;
  total_tokens: number;
}

interface EvalBenchmarkResult {
  dataset: string;
  total_cases: number;
  single_agent_baseline: EvalMetrics;
  zeno_multi_agent: EvalMetrics;
}

export function AgentActivityPage() {
  const { theme } = useAuth();
  const isDark = theme === 'dark';
  const [executions, setExecutions] = useState<ExecutionRow[]>([]);
  const [approvals, setApprovals] = useState<ApprovalItem[]>([]);
  const [evalResult, setEvalResult] = useState<EvalBenchmarkResult | null>(null);
  const [evalRunning, setEvalRunning] = useState(false);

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

  const runEval = async () => {
    setEvalRunning(true);
    try {
      const res = await apiFetch<EvalBenchmarkResult>('/eval/run', { method: 'POST' });
      setEvalResult(res);
      await load();
    } finally {
      setEvalRunning(false);
    }
  };

  const cardBg = isDark ? 'border-slate-800 bg-[#0F172A]' : 'border-slate-200 bg-white';

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <Activity className="h-5 w-5 text-cyan-400" />
          <h2 className="text-xl font-bold">Agent Activity, Approvals & Evaluation</h2>
        </div>

        <button
          onClick={runEval}
          disabled={evalRunning}
          className="inline-flex items-center gap-2 rounded-xl bg-cyan-500 px-4 py-2 text-xs font-semibold text-slate-950 hover:bg-cyan-400 disabled:opacity-50"
        >
          <Play className="h-3.5 w-3.5" />
          {evalRunning ? 'Running 25-Case Benchmark...' : 'Run MCA Eval Benchmark'}
        </button>
      </div>

      {/* MCA Single-Agent vs Multi-Agent Evaluation Results */}
      {evalResult && (
        <div className={`rounded-2xl border p-5 space-y-3 ${cardBg}`}>
          <div className="flex items-center gap-2">
            <BarChart3 className="h-4 w-4 text-emerald-400" />
            <h3 className="text-sm font-semibold">
              Benchmark Comparison ({evalResult.total_cases} Bilingual Cases — {evalResult.dataset})
            </h3>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-800 text-slate-400">
                <tr>
                  <th className="py-2 pr-4">System Mode</th>
                  <th className="py-2 pr-4">Routing Accuracy</th>
                  <th className="py-2 pr-4">Task Completion</th>
                  <th className="py-2 pr-4">Groundedness</th>
                  <th className="py-2 pr-4">Avg Latency (ms)</th>
                  <th className="py-2">Total Tokens</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                <tr>
                  <td className="py-2.5 pr-4 font-medium">Single-Agent Baseline</td>
                  <td className="py-2.5 pr-4">{evalResult.single_agent_baseline.routing_accuracy}%</td>
                  <td className="py-2.5 pr-4">{evalResult.single_agent_baseline.task_completion_rate}%</td>
                  <td className="py-2.5 pr-4">{evalResult.single_agent_baseline.groundedness_score}%</td>
                  <td className="py-2.5 pr-4">{evalResult.single_agent_baseline.avg_latency_ms} ms</td>
                  <td className="py-2.5">{evalResult.single_agent_baseline.total_tokens}</td>
                </tr>
                <tr className="text-cyan-400 font-semibold">
                  <td className="py-2.5 pr-4">ZENO Selective Multi-Agent</td>
                  <td className="py-2.5 pr-4">{evalResult.zeno_multi_agent.routing_accuracy}%</td>
                  <td className="py-2.5 pr-4">{evalResult.zeno_multi_agent.task_completion_rate}%</td>
                  <td className="py-2.5 pr-4">{evalResult.zeno_multi_agent.groundedness_score}%</td>
                  <td className="py-2.5 pr-4">{evalResult.zeno_multi_agent.avg_latency_ms} ms</td>
                  <td className="py-2.5">{evalResult.zeno_multi_agent.total_tokens}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      )}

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
