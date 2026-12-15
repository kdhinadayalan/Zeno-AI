import React, { useEffect, useState } from 'react';
import { Save, Shield, Cpu } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { apiFetch } from '../services/api';
import type { ApiUsageItem, AuditLogItem, UserSettings } from '../types';

export function SettingsPage() {
  const { user, theme, refreshUser } = useAuth();
  const isDark = theme === 'dark';
  const [lang, setLang] = useState(user?.settings?.preferred_language || 'en');
  const [voiceEnabled, setVoiceEnabled] = useState(user?.settings?.voice_enabled ?? true);
  const [ttsRate, setTtsRate] = useState(user?.settings?.tts_rate ?? 1.0);
  const [explainMode, setExplainMode] = useState(user?.settings?.default_explain_mode || 'simple_english');
  const [savedMsg, setSavedMsg] = useState('');
  const [auditLogs, setAuditLogs] = useState<AuditLogItem[]>([]);
  const [usage, setUsage] = useState<ApiUsageItem[]>([]);

  useEffect(() => {
    apiFetch<AuditLogItem[]>('/audit-logs?limit=25').then(setAuditLogs).catch(() => {});
    apiFetch<ApiUsageItem[]>('/usage?limit=25').then(setUsage).catch(() => {});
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
      }),
    });
    await refreshUser();
    setSavedMsg('Preferences saved across Web & Android.');
    setTimeout(() => setSavedMsg(''), 3000);
  };

  const cardBg = isDark ? 'border-slate-800 bg-[#0F172A]' : 'border-slate-200 bg-white shadow-sm';

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <h2 className="text-xl font-bold">Settings, Privacy & Usage</h2>

      <form onSubmit={saveSettings} className={`rounded-2xl border p-6 space-y-4 ${cardBg}`}>
        <h3 className="font-semibold">Assistant & Voice Preferences</h3>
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
            <label className="mb-1 block text-xs font-medium text-slate-400">Default Listen & Explain Mode</label>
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
            <span className="text-sm">Enable Voice TTS Readback</span>
            <input
              type="checkbox"
              checked={voiceEnabled}
              onChange={(e) => setVoiceEnabled(e.target.checked)}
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
            <h3 className="font-semibold text-sm">AI Provider & Token Usage</h3>
          </div>
          <div className="max-h-72 space-y-2 overflow-y-auto text-xs">
            {usage.length === 0 && <p className="text-slate-400">No model calls recorded yet.</p>}
            {usage.map((u) => (
              <div key={u.id} className="rounded-xl border border-slate-800/70 p-2.5">
                <div className="flex justify-between font-medium">
                  <span>{u.provider} / {u.model}</span>
                  <span className="text-emerald-400">
                    {u.input_tokens + u.output_tokens} tokens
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
