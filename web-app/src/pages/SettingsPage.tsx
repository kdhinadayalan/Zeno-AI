import React, { useEffect, useState } from 'react';
import { AlertTriangle, Cpu, Lock, Save, Shield } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { apiFetch } from '../services/api';
import type { ApiUsageItem, AuditLogItem, UserSettings } from '../types';

interface UsageSummary {
  llm_tokens_used: number;
  monthly_token_limit: number;
  token_pct: number;
  tts_chars_used: number;
  monthly_tts_char_limit: number;
  tts_pct: number;
  estimated_cost_usd: number;
  alert_threshold_pct: number;
  warning_reached: boolean;
  limit_reached: boolean;
  confidential_mode: boolean;
}

export function SettingsPage() {
  const { user, theme, refreshUser } = useAuth();
  const isDark = theme === 'dark';
  const [lang, setLang] = useState(user?.settings?.preferred_language || 'en');
  const [voiceEnabled, setVoiceEnabled] = useState(user?.settings?.voice_enabled ?? true);
  const [ttsRate, setTtsRate] = useState(user?.settings?.tts_rate ?? 1.0);
  const [explainMode, setExplainMode] = useState(user?.settings?.default_explain_mode || 'simple_english');
  const [confidentialMode, setConfidentialMode] = useState(user?.settings?.confidential_mode ?? false);
  const [tokenLimit, setTokenLimit] = useState(user?.settings?.monthly_token_limit ?? 500000);
  const [ttsLimit, setTtsLimit] = useState(user?.settings?.monthly_tts_char_limit ?? 200000);
  const [alertPct, setAlertPct] = useState(user?.settings?.alert_threshold_pct ?? 80);

  const [savedMsg, setSavedMsg] = useState('');
  const [auditLogs, setAuditLogs] = useState<AuditLogItem[]>([]);
  const [usage, setUsage] = useState<ApiUsageItem[]>([]);
  const [summary, setSummary] = useState<UsageSummary | null>(null);

  useEffect(() => {
    apiFetch<AuditLogItem[]>('/audit-logs?limit=25').then(setAuditLogs).catch(() => {});
    apiFetch<ApiUsageItem[]>('/usage?limit=25').then(setUsage).catch(() => {});
    apiFetch<UsageSummary>('/usage/summary').then(setSummary).catch(() => {});
  }, []);

  const saveSettings = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiFetch<UserSettings>('/settings', {
      method: 'PATCH',
      body: JSON.stringify({
        preferred_language: lang,
        voice_enabled: voiceEnabled,
        tts_rate: ttsRate,
        default_explain_mode: explainMode,
        confidential_mode: confidentialMode,
        monthly_token_limit: tokenLimit,
        monthly_tts_char_limit: ttsLimit,
        alert_threshold_pct: alertPct,
      }),
    });
    await refreshUser();
    apiFetch<UsageSummary>('/usage/summary').then(setSummary).catch(() => {});
    setSavedMsg('Preferences, privacy mode & budget guardrails saved.');
    setTimeout(() => setSavedMsg(''), 3000);
  };

  const cardBg = isDark ? 'border-slate-800 bg-[#0F172A]' : 'border-slate-200 bg-white shadow-sm';

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <h2 className="text-xl font-bold">Settings, Privacy &amp; Budget Guardrails</h2>

      {summary && (
        <div className={`rounded-2xl border p-5 space-y-3 ${cardBg}`}>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="font-semibold text-sm">Monthly Quota &amp; Cost Monitor</h3>
            {summary.warning_reached && (
              <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-500/15 px-3 py-1 text-xs font-semibold text-amber-400">
                <AlertTriangle className="h-3.5 w-3.5" />
                {summary.limit_reached ? 'Monthly Budget Reached (Offline Fallback Active)' : `Approaching Budget (>= ${summary.alert_threshold_pct}%)`}
              </span>
            )}
          </div>
          <div className="grid gap-4 md:grid-cols-2 text-xs">
            <div>
              <div className="flex justify-between mb-1">
                <span>AI Tokens Used</span>
                <span>{summary.llm_tokens_used.toLocaleString()} / {summary.monthly_token_limit.toLocaleString()} ({summary.token_pct}%)</span>
              </div>
              <div className="h-2 rounded-full bg-slate-800 overflow-hidden">
                <div className="h-full bg-cyan-400" style={{ width: `${Math.min(100, summary.token_pct)}%` }} />
              </div>
            </div>
            <div>
              <div className="flex justify-between mb-1">
                <span>Female TTS Characters</span>
                <span>{summary.tts_chars_used.toLocaleString()} / {summary.monthly_tts_char_limit.toLocaleString()} ({summary.tts_pct}%)</span>
              </div>
              <div className="h-2 rounded-full bg-slate-800 overflow-hidden">
                <div className="h-full bg-emerald-400" style={{ width: `${Math.min(100, summary.tts_pct)}%` }} />
              </div>
            </div>
          </div>
        </div>
      )}

      <form onSubmit={saveSettings} className={`rounded-2xl border p-6 space-y-4 ${cardBg}`}>
        <h3 className="font-semibold">Assistant, Female Voice &amp; Confidentiality</h3>
        <div className="grid gap-4 md:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-400">Preferred Language</label>
            <select
              value={lang}
              onChange={(e) => setLang(e.target.value as typeof lang)}
              className="w-full rounded-xl border border-slate-700 bg-slate-900/60 px-3 py-2 text-sm"
            >
              <option value="en">English</option>
              <option value="ta">Tamil (தமிழ்)</option>
              <option value="ta-en">Tamil + English Bilingual</option>
              <option value="auto">Auto Detect</option>
            </select>
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-slate-400">Default Listen &amp; Explain Mode</label>
            <select
              value={explainMode}
              onChange={(e) => setExplainMode(e.target.value)}
              className="w-full rounded-xl border border-slate-700 bg-slate-900/60 px-3 py-2 text-sm"
            >
              <option value="simple_english">Simple English</option>
              <option value="tamil">Tamil (தமிழ்)</option>
              <option value="bilingual">Tamil + English Bilingual</option>
              <option value="beginner">Beginner Friendly</option>
              <option value="with_examples">With Examples</option>
              <option value="technical_terms">Explain Technical Terms</option>
              <option value="topic_by_topic">Topic by Topic</option>
            </select>
          </div>

          <div className="flex items-center justify-between rounded-xl border border-slate-800 p-3">
            <span className="text-sm">Enable Female Voice TTS Readback</span>
            <input
              type="checkbox"
              checked={voiceEnabled}
              onChange={(e) => setVoiceEnabled(e.target.checked)}
              className="h-4 w-4 accent-cyan-500"
            />
          </div>

          <div className="flex items-center justify-between rounded-xl border border-cyan-500/30 bg-cyan-500/5 p-3">
            <div className="pr-3">
              <span className="text-sm font-medium flex items-center gap-1.5">
                <Lock className="h-3.5 w-3.5 text-cyan-400" />
                Business Confidential Mode
              </span>
              <p className="text-[11px] text-slate-400">Force local Ollama / offline engine; never send data to external free-tier APIs.</p>
            </div>
            <input
              type="checkbox"
              checked={confidentialMode}
              onChange={(e) => setConfidentialMode(e.target.checked)}
              className="h-4 w-4 accent-cyan-500"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-slate-400">
              Speech Rate ({ttsRate.toFixed(1)}x)
            </label>
            <input
              type="range"
              min="0.6"
              max="1.6"
              step="0.1"
              value={ttsRate}
              onChange={(e) => setTtsRate(parseFloat(e.target.value))}
              className="w-full accent-cyan-500"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-slate-400">Budget Alert Threshold (%)</label>
            <input
              type="number"
              min={10}
              max={100}
              value={alertPct}
              onChange={(e) => setAlertPct(Number(e.target.value))}
              className="w-full rounded-xl border border-slate-700 bg-slate-900/60 px-3 py-2 text-sm"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-slate-400">Monthly AI Token Cap</label>
            <input
              type="number"
              min={1000}
              value={tokenLimit}
              onChange={(e) => setTokenLimit(Number(e.target.value))}
              className="w-full rounded-xl border border-slate-700 bg-slate-900/60 px-3 py-2 text-sm"
            />
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-slate-400">Monthly TTS Character Cap</label>
            <input
              type="number"
              min={1000}
              value={ttsLimit}
              onChange={(e) => setTtsLimit(Number(e.target.value))}
              className="w-full rounded-xl border border-slate-700 bg-slate-900/60 px-3 py-2 text-sm"
            />
          </div>
        </div>

        <div className="flex items-center gap-3">
          <button
            type="submit"
            className="inline-flex items-center gap-2 rounded-xl bg-cyan-500 px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-cyan-400"
          >
            <Save className="h-4 w-4" />
            Save Settings
          </button>
          {savedMsg && <span className="text-xs text-emerald-400">{savedMsg}</span>}
        </div>
      </form>

      <div className="grid gap-6 md:grid-cols-2">
        <div className={`rounded-2xl border p-5 ${cardBg}`}>
          <div className="mb-3 flex items-center gap-2">
            <Shield className="h-4 w-4 text-cyan-400" />
            <h3 className="font-semibold text-sm">Recent Security Audit Trail</h3>
          </div>
          <div className="max-h-72 space-y-2 overflow-y-auto text-xs">
            {auditLogs.length === 0 && <p className="text-slate-400">No audit entries yet.</p>}
            {auditLogs.map((log) => (
              <div key={log.id} className="rounded-xl border border-slate-800/70 p-2.5">
                <div className="flex justify-between font-medium">
                  <span className="text-cyan-400">{log.action}</span>
                  <span className="text-slate-400">{new Date(log.created_at).toLocaleString()}</span>
                </div>
                <p className="text-slate-400 mt-0.5">Target: {log.target_type}</p>
              </div>
            ))}
          </div>
        </div>

        <div className={`rounded-2xl border p-5 ${cardBg}`}>
          <div className="mb-3 flex items-center gap-2">
            <Cpu className="h-4 w-4 text-emerald-400" />
            <h3 className="font-semibold text-sm">AI Provider &amp; Voice Usage</h3>
          </div>
          <div className="max-h-72 space-y-2 overflow-y-auto text-xs">
            {usage.length === 0 && <p className="text-slate-400">No model or voice calls recorded yet.</p>}
            {usage.map((u) => (
              <div key={u.id} className="rounded-xl border border-slate-800/70 p-2.5">
                <div className="flex justify-between font-medium">
                  <span>{u.provider} / {u.model}</span>
                  <span className="text-emerald-400">
                    {u.input_tokens + u.output_tokens} units
                  </span>
                </div>
                <p className="text-slate-400 mt-0.5">
                  In: {u.input_tokens} | Out: {u.output_tokens} | Cost: ${u.estimated_cost_usd.toFixed(4)}
                </p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
