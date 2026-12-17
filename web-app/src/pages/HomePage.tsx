import React, { useEffect, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Bell,
  BookOpen,
  Briefcase,
  CheckCircle2,
  ChevronRight,
  Cpu,
  FileText,
  FolderKanban,
  Globe,
  Headphones,
  Mic,
  MicOff,
  Presentation,
  Search,
  Send,
  Settings,
  Sparkles,
  TrendingUp,
  Volume2,
  Wifi,
  Zap,
} from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { apiFetch, getTokens } from '../services/api';
import { speakFemaleVoice, stopZenoSpeech } from '../services/voice';
import type {
  ApprovalItem,
  Conversation,
  DocumentItem,
  RecordingItem,
  TaskItem,
  UserSettings,
} from '../types';

interface BusinessDashboardDto {
  projects_count: number;
  total_tasks: number;
  completed_tasks: number;
  task_completion_rate: number;
  overdue_count: number;
  finance: {
    total_income: number;
    total_expense: number;
    net_cash_movement: number;
    runway_months: number | null;
  };
}

function ProgressRing({
  percent,
  label,
  sublabel,
  strokeColor,
  isDark,
}: {
  percent: number;
  label: string;
  sublabel: string;
  strokeColor: string;
  isDark: boolean;
}) {
  const clamped = Math.max(0, Math.min(100, Math.round(percent)));
  const radius = 26;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (clamped / 100) * circumference;

  return (
    <div className="flex flex-col items-center text-center">
      <div className="relative h-16 w-16">
        <svg className="h-16 w-16 -rotate-90" viewBox="0 0 64 64">
          <circle
            cx="32"
            cy="32"
            r={radius}
            fill="none"
            stroke={isDark ? 'rgba(51,65,85,0.65)' : 'rgba(203,213,225,0.8)'}
            strokeWidth="5"
          />
          <circle
            cx="32"
            cy="32"
            r={radius}
            fill="none"
            stroke={strokeColor}
            strokeWidth="5"
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            style={{ transition: 'stroke-dashoffset 0.7s ease' }}
          />
        </svg>
        <div className="absolute inset-0 flex items-center justify-center">
          <span className="text-xs font-bold">{clamped}%</span>
        </div>
      </div>
      <span className="mt-1.5 text-[11px] font-semibold">{label}</span>
      <span className="text-[10px] text-slate-400">{sublabel}</span>
    </div>
  );
}

const WAVE_BARS = [28, 52, 78, 96, 62, 40, 88, 66, 36, 82, 54, 92, 44, 70, 32, 60, 84, 48];

export function HomePage() {
  const { user, theme, refreshUser } = useAuth();
  const isDark = theme === 'dark';
  const navigate = useNavigate();

  const [now, setNow] = useState(new Date());
  const [tasks, setTasks] = useState<TaskItem[]>([]);
  const [docsCount, setDocsCount] = useState(0);
  const [recordings, setRecordings] = useState<RecordingItem[]>([]);
  const [approvalsCount, setApprovalsCount] = useState(0);
  const [biz, setBiz] = useState<BusinessDashboardDto | null>(null);
  const [health, setHealth] = useState<{ ai_provider: string; database_dialect: string } | null>(null);

  const [language, setLanguage] = useState<'en' | 'ta' | 'ta-en'>(
    (user?.settings?.preferred_language as 'en' | 'ta' | 'ta-en') || 'en'
  );
  const [listening, setListening] = useState(false);
  const [prompt, setPrompt] = useState('');
  const [busy, setBusy] = useState(false);
  const [hudReply, setHudReply] = useState<string | null>(null);
  const [hudAgents, setHudAgents] = useState<string[]>([]);
  const [avatarError, setAvatarError] = useState(false);
  const srRef = useRef<any>(null);

  useEffect(() => {
    const id = window.setInterval(() => setNow(new Date()), 30000);
    return () => clearInterval(id);
  }, []);

  useEffect(() => {
    Promise.allSettled([
      apiFetch<DocumentItem[]>('/documents'),
      apiFetch<TaskItem[]>('/tasks'),
      apiFetch<RecordingItem[]>('/listen/recordings'),
      apiFetch<ApprovalItem[]>('/approvals?status=pending'),
      apiFetch<BusinessDashboardDto>('/business/dashboard'),
      apiFetch<{ ai_provider: string; database_dialect: string }>('/health'),
    ]).then(([docsRes, tasksRes, recsRes, appRes, bizRes, hlthRes]) => {
      if (docsRes.status === 'fulfilled') setDocsCount(docsRes.value.length);
      if (tasksRes.status === 'fulfilled') setTasks(tasksRes.value);
      if (recsRes.status === 'fulfilled') setRecordings(recsRes.value);
      if (appRes.status === 'fulfilled') setApprovalsCount(appRes.value.length);
      if (bizRes.status === 'fulfilled') setBiz(bizRes.value);
      if (hlthRes.status === 'fulfilled') setHealth(hlthRes.value);
    });
  }, []);

  const switchLanguage = async (nextLang: 'en' | 'ta' | 'ta-en') => {
    setLanguage(nextLang);
    try {
      await apiFetch<UserSettings>('/settings', {
        method: 'PATCH',
        body: JSON.stringify({ preferred_language: nextLang }),
      });
      await refreshUser();
    } catch {
      // ignore offline toggle error
    }
  };

  const speakBriefing = async (text?: string) => {
    if (text) {
      await speakFemaleVoice(text, language, user?.settings?.tts_rate || 1.0);
      return;
    }
    try {
      const brief = await apiFetch<{ spoken_text: string }>('/business/briefing');
      setHudReply(brief.spoken_text);
      await speakFemaleVoice(brief.spoken_text, language, user?.settings?.tts_rate || 1.0);
    } catch {
      // ignore offline error
    }
  };

  const toggleVoiceInput = () => {
    stopZenoSpeech();
    const SR = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SR) {
      setHudReply('Browser Speech Recognition is unavailable here. Type your request below or open AI Assistant.');
      return;
    }
    if (listening && srRef.current) {
      srRef.current.stop();
      setListening(false);
      return;
    }
    const sr = new SR();
    sr.lang = language === 'ta' ? 'ta-IN' : 'en-IN';
    sr.interimResults = true;
    sr.continuous = false;
    sr.onresult = (e: any) => {
      const txt = Array.from(e.results)
        .map((r: any) => r[0].transcript)
        .join(' ');
      setPrompt(txt);
    };
    sr.onerror = () => setListening(false);
    sr.onend = () => setListening(false);
    srRef.current = sr;
    setListening(true);
    sr.start();
  };

  const askFromHud = async (overrideText?: string) => {
    const q = (overrideText ?? prompt).trim();
    if (!q || busy) return;
    setBusy(true);
    if (!overrideText) setPrompt('');
    setHudReply('Manager Agent routing request...');
    setHudAgents([]);

    try {
      const convs = await apiFetch<Conversation[]>('/conversations');
      const conv =
        convs[0] ||
        (await apiFetch<Conversation>('/conversations', {
          method: 'POST',
          body: JSON.stringify({ title: q.slice(0, 50), mode: 'assistant' }),
        }));

      const apiBase = import.meta.env.VITE_API_BASE_URL || '/api';
      const { access } = getTokens();
      const resp = await fetch(`${apiBase}/conversations/${conv.id}/messages/stream`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...(access ? { Authorization: `Bearer ${access}` } : {}),
        },
        body: JSON.stringify({ content: q, language }),
      });

      if (!resp.ok || !resp.body) throw new Error('Request failed');
      const reader = resp.body.getReader();
      const decoder = new TextDecoder();
      let buf = '';
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buf += decoder.decode(value, { stream: true });
        const parts = buf.split('\n\n');
        buf = parts.pop() || '';
        for (const chunk of parts) {
          const ln = chunk.trim();
          if (!ln.startsWith('data: ')) continue;
          const ev = JSON.parse(ln.slice(6));
          if (ev.type === 'agent_start') setHudReply(`Running ${ev.agent}...`);
          if (ev.type === 'complete') {
            setHudReply(ev.assistant_message?.content || 'Completed.');
            setHudAgents(ev.selected_agents || []);
          }
        }
      }
    } catch (err) {
      setHudReply(err instanceof Error ? err.message : 'Unable to reach ZENO backend');
    } finally {
      setBusy(false);
    }
  };

  const hour = now.getHours();
  const greeting = hour < 12 ? 'Good Morning' : hour < 17 ? 'Good Afternoon' : 'Good Evening';
  const pendingTasks = tasks.filter((t) => t.status !== 'done').slice(0, 3);
  const taskCompletion = biz?.task_completion_rate ?? 0;
  const runwayPct =
    biz?.finance.runway_months !== null && biz?.finance.runway_months !== undefined
      ? Math.min(100, Math.round((biz.finance.runway_months / 12) * 100))
      : biz && biz.finance.total_income > 0
        ? 100
        : 0;
  const goalPct =
    tasks.length + recordings.length + docsCount > 0
      ? Math.min(100, Math.round(((tasks.filter((t) => t.status === 'done').length + recordings.length + docsCount) / Math.max(1, tasks.length + recordings.length + docsCount)) * 100))
      : 0;

  const agentsGrid = [
    { label: 'Research Agent', icon: Search, to: '/research' },
    { label: 'Presentation Agent', icon: Presentation, to: '/presentations' },
    { label: 'Business Agent', icon: Briefcase, to: '/business' },
    { label: 'Finance Agent', icon: TrendingUp, to: '/business' },
    { label: 'Document Agent', icon: FileText, to: '/documents' },
    { label: 'Project Agent', icon: FolderKanban, to: '/tasks' },
    { label: 'Listen & Explain', icon: Headphones, to: '/listen' },
    { label: 'Education Agent', icon: BookOpen, to: '/assistant' },
  ];

  const quickActions = [
    { label: 'Create PPT', to: '/presentations', icon: Presentation },
    { label: 'Analyze Document', to: '/documents', icon: FileText },
    { label: 'Listen & Explain', to: '/listen', icon: Headphones },
    { label: 'Generate Report', to: '/research', icon: Globe },
    { label: 'Check Projects', to: '/tasks', icon: FolderKanban },
  ];

  const cardClass = isDark
    ? 'zeno-hud-card rounded-2xl'
    : 'rounded-2xl border border-cyan-200/80 bg-white/90 shadow-lg shadow-cyan-500/5';

  const dateText = now.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric', year: 'numeric' });
  const timeText = now.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' });

  return (
    <div
      className={`relative mx-auto max-w-7xl rounded-3xl border p-4 md:p-6 overflow-hidden ${
        isDark
          ? 'border-cyan-500/25 bg-[radial-gradient(circle_at_50%_35%,rgba(6,182,212,0.16),rgba(11,18,32,0.98)_65%)]'
          : 'border-cyan-200 bg-[radial-gradient(circle_at_50%_35%,rgba(6,182,212,0.10),rgba(248,250,252,1)_70%)]'
      }`}
    >
      {/* Top HUD Bar */}
      <div className="mb-5 flex flex-wrap items-center justify-between gap-3 border-b border-cyan-500/20 pb-3">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-cyan-400 to-blue-600 text-white zeno-hud-glow">
            <span className="text-base font-extrabold tracking-wider">Z</span>
          </div>
          <div>
            <h1 className="text-lg font-bold tracking-wide text-cyan-400">ZENO AI</h1>
            <p className={`text-[11px] ${isDark ? 'text-slate-300' : 'text-slate-600'}`}>
              Your Intelligent Personal &amp; Business Executive Assistant
            </p>
          </div>
        </div>

        <div className={`flex items-center gap-3 rounded-full border px-4 py-1.5 text-xs ${isDark ? 'border-cyan-500/30 bg-slate-900/70' : 'border-cyan-200 bg-white'}`}>
          <span className="font-medium">{dateText}</span>
          <span className="text-cyan-400 font-semibold">{timeText}</span>
          <Wifi className={`h-3.5 w-3.5 ${health ? 'text-emerald-400' : 'text-amber-400'}`} />
          <Link to="/activity" className="relative" title="Pending Approvals">
            <Bell className="h-3.5 w-3.5 text-cyan-400" />
            {approvalsCount > 0 && (
              <span className="absolute -right-1.5 -top-1.5 flex h-3.5 w-3.5 items-center justify-center rounded-full bg-amber-500 text-[9px] font-bold text-slate-950">
                {approvalsCount}
              </span>
            )}
          </Link>
          <Link to="/settings" title="Settings">
            <Settings className="h-3.5 w-3.5 text-slate-400 hover:text-cyan-400" />
          </Link>
        </div>
      </div>

      {/* Main 3-Column JARVIS HUD Grid */}
      <div className="grid gap-5 lg:grid-cols-12 items-stretch">
        {/* LEFT COLUMN: Voice Waveform, My Agents, System Status, Language */}
        <div className="lg:col-span-4 space-y-4 flex flex-col justify-between">
          {/* Listening / Waveform Card */}
          <div className={`${cardClass} p-4 text-center`}>
            <div className="flex items-center justify-center gap-1 h-11 mb-2">
              {WAVE_BARS.map((h, i) => (
                <span
                  key={i}
                  className={`w-1 rounded-full bg-gradient-to-t from-blue-500 to-cyan-300 ${
                    listening || busy ? 'zeno-wave-bar' : 'opacity-70'
                  }`}
                  style={{
                    height: `${Math.round((h / 100) * 38)}px`,
                    animationDelay: `${(i * 0.08).toFixed(2)}s`,
                  }}
                />
              ))}
            </div>
            <p className="text-sm font-semibold text-cyan-400">
              {listening ? 'Listening...' : busy ? 'Coordinating Agents...' : 'Voice Ready'}
            </p>
            <p className={`text-xs mt-0.5 ${isDark ? 'text-slate-300' : 'text-slate-600'}`}>
              How can I help you today?
            </p>
            <button
              type="button"
              onClick={toggleVoiceInput}
              className={`mt-3 inline-flex h-10 w-10 items-center justify-center rounded-full border transition ${
                listening
                  ? 'border-rose-400 bg-rose-500/20 text-rose-400 animate-pulse'
                  : 'border-cyan-400/50 bg-cyan-500/15 text-cyan-300 hover:bg-cyan-500/25'
              }`}
              title="Tap to Speak"
            >
              {listening ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
            </button>
          </div>

          {/* My Agents Grid */}
          <div className={`${cardClass} p-4`}>
            <div className="mb-3 flex items-center justify-between">
              <div className="flex items-center gap-2 text-xs font-semibold">
                <Cpu className="h-4 w-4 text-cyan-400" />
                <span>My Agents</span>
              </div>
              <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/15 px-2 py-0.5 text-[10px] font-semibold text-emerald-400">
                <span className="h-1.5 w-1.5 rounded-full bg-emerald-400 animate-pulse" />
                Live
              </span>
            </div>

            <div className="grid grid-cols-4 gap-2">
              {agentsGrid.map((ag) => {
                const Icon = ag.icon;
                return (
                  <Link
                    key={ag.label}
                    to={ag.to}
                    className={`flex flex-col items-center justify-center rounded-xl border p-2 text-center transition hover:border-cyan-400/60 hover:bg-cyan-500/10 ${
                      isDark ? 'border-slate-800 bg-slate-900/60' : 'border-slate-200 bg-slate-50'
                    }`}
                  >
                    <Icon className="h-4 w-4 text-cyan-400 mb-1" />
                    <span className="text-[10px] leading-tight font-medium">{ag.label}</span>
                  </Link>
                );
              })}
            </div>
          </div>

          {/* System Status + Language Toggle */}
          <div className="space-y-3">
            <div className={`${cardClass} px-4 py-3 flex items-center justify-between text-xs`}>
              <div className="flex items-center gap-2">
                <CheckCircle2 className="h-4 w-4 text-emerald-400" />
                <span className="font-medium">
                  {health ? `All Systems Operational (${health.ai_provider})` : 'Connecting to Backend...'}
                </span>
              </div>
              <span className="text-[10px] text-slate-400 uppercase">{health?.database_dialect || 'db'}</span>
            </div>

            <div className="grid grid-cols-3 gap-2">
              {[
                { code: 'en' as const, label: 'English' },
                { code: 'ta' as const, label: 'தமிழ்' },
                { code: 'ta-en' as const, label: 'Bilingual' },
              ].map((item) => (
                <button
                  key={item.code}
                  type="button"
                  onClick={() => switchLanguage(item.code)}
                  className={`flex items-center justify-center gap-1.5 rounded-full border py-1.5 text-xs font-medium transition ${
                    language === item.code
                      ? 'border-cyan-400 bg-cyan-500/20 text-cyan-300 zeno-hud-glow'
                      : isDark
                        ? 'border-slate-700 bg-slate-900/70 text-slate-300 hover:border-cyan-500/40'
                        : 'border-slate-300 bg-white text-slate-700'
                  }`}
                >
                  <Globe className="h-3 w-3" />
                  {item.label}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* CENTER COLUMN: Holographic ZENO Avatar + Speech Briefing + Pedestal Mic + Ask Bar */}
        <div className="order-first lg:order-none lg:col-span-5 flex flex-col justify-between items-center relative">
          <div className="relative flex w-full flex-1 flex-col items-center justify-center min-h-[360px]">
            {/* Floating Holographic Greeting / Reply Bubble */}
            <div className={`${cardClass} relative z-10 mb-3 w-full max-w-md p-4 text-xs`}>
              <div className="flex items-start justify-between gap-2">
                <p className="font-bold text-sm text-cyan-300">
                  {greeting}, {user?.name?.split(' ')[0] || 'Executive'}!
                </p>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => speakBriefing()}
                    className="rounded-full border border-cyan-500/40 bg-cyan-500/15 px-2.5 py-0.5 text-[10px] font-semibold text-cyan-300 hover:bg-cyan-500/25"
                  >
                    60s CEO Brief
                  </button>
                  <button
                    type="button"
                    onClick={() =>
                      speakBriefing(
                        hudReply ||
                          `${greeting} ${user?.name}. You have ${pendingTasks.length} active tasks, ${docsCount} indexed documents, and ${recordings.length} recordings.`
                      )
                    }
                    className="text-cyan-400 hover:text-cyan-300"
                    title="Read Briefing Aloud (Female Voice)"
                  >
                    <Volume2 className="h-4 w-4" />
                  </button>
                </div>
              </div>

              {hudReply ? (
                <div className="mt-2 space-y-2">
                  {hudAgents.length > 0 && (
                    <div className="flex flex-wrap gap-1">
                      {hudAgents.map((a) => (
                        <span key={a} className="rounded bg-cyan-500/15 px-1.5 py-0.5 text-[10px] text-cyan-300">
                          {a}
                        </span>
                      ))}
                    </div>
                  )}
                  <p className="max-h-32 overflow-y-auto whitespace-pre-wrap leading-relaxed">
                    {hudReply}
                  </p>
                  <button
                    type="button"
                    onClick={() => navigate('/assistant')}
                    className="text-[11px] font-semibold text-cyan-400 hover:underline"
                  >
                    Continue in AI Assistant →
                  </button>
                </div>
              ) : (
                <div className="mt-2 space-y-1">
                  <p className="text-slate-300">Here&apos;s your live briefing:</p>
                  {pendingTasks.length > 0 ? (
                    pendingTasks.map((t) => (
                      <div key={t.id} className="flex items-center gap-1.5">
                        <span className="text-emerald-400">✓</span>
                        <span className="truncate">{t.title}</span>
                      </div>
                    ))
                  ) : (
                    <p className="text-slate-400">
                      ✓ {docsCount} Documents | {recordings.length} Listen &amp; Explain Sessions | {approvalsCount} Pending Approvals
                    </p>
                  )}
                  <p className="pt-1 text-cyan-400 font-medium">Shall I brief you or run an agent?</p>
                </div>
              )}
            </div>

            {/* Hologram Avatar & Glowing Pedestal */}
            <div className="relative flex flex-col items-center justify-center">
              {!avatarError ? (
                <img
                  src="/zeno-avatar.jpg"
                  alt="ZENO AI Hologram"
                  onError={() => setAvatarError(true)}
                  className="h-64 w-64 object-cover rounded-full border border-cyan-400/30 shadow-[0_0_55px_rgba(6,182,212,0.35)]"
                  style={{
                    maskImage: 'radial-gradient(circle, black 62%, transparent 98%)',
                    WebkitMaskImage: 'radial-gradient(circle, black 62%, transparent 98%)',
                  }}
                />
              ) : (
                <div className="flex h-48 w-48 items-center justify-center rounded-full border-2 border-cyan-400/40 bg-gradient-to-b from-cyan-500/20 to-blue-900/30 zeno-hud-glow">
                  <Sparkles className="h-16 w-16 text-cyan-400" />
                </div>
              )}

              {/* Glowing Pedestal Base */}
              <div className="relative -mt-3 h-5 w-52 rounded-full border border-cyan-400/60 bg-cyan-500/15 blur-[1px] zeno-hud-glow" />
              <button
                type="button"
                onClick={toggleVoiceInput}
                className={`-mt-7 z-10 flex h-14 w-14 items-center justify-center rounded-full border-2 transition ${
                  listening
                    ? 'border-rose-400 bg-rose-500 text-white animate-pulse'
                    : 'border-cyan-300 bg-gradient-to-br from-cyan-400 to-blue-600 text-white zeno-hud-glow hover:scale-105'
                }`}
                title="Tap to Speak"
              >
                <Mic className="h-6 w-6" />
              </button>
              <span className="mt-1.5 text-[11px] font-medium text-cyan-300">
                {listening ? 'Listening... Tap to Stop' : 'Tap to Speak'}
              </span>
            </div>
          </div>

          {/* Bottom Inline "Ask me anything..." HUD Bar */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              askFromHud();
            }}
            className="mt-3 flex w-full items-center gap-2 rounded-full border border-cyan-500/40 bg-slate-950/75 px-4 py-2 zeno-hud-glow"
          >
            <Sparkles className="h-4 w-4 shrink-0 text-cyan-400" />
            <input
              type="text"
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              placeholder="Ask ZENO anything in English or Tamil..."
              className="flex-1 bg-transparent text-xs text-slate-100 placeholder:text-slate-400 outline-none"
            />
            <button
              type="submit"
              disabled={busy || !prompt.trim()}
              className="rounded-full bg-cyan-500 p-1.5 text-slate-950 hover:bg-cyan-400 disabled:opacity-40"
              title="Send"
            >
              <Send className="h-3.5 w-3.5" />
            </button>
          </form>

          <div className="mt-2 flex flex-wrap justify-center gap-1.5">
            {['Summarize my tasks', 'Check my financial runway', 'Help me study'].map((chip) => (
              <button
                key={chip}
                type="button"
                onClick={() => askFromHud(chip)}
                className="rounded-full border border-cyan-500/25 bg-cyan-500/10 px-2.5 py-1 text-[10px] font-medium text-cyan-300 hover:bg-cyan-500/20"
              >
                {chip}
              </button>
            ))}
          </div>
        </div>

        {/* RIGHT COLUMN: Quick Actions + Dashboard Progress Rings + Tagline */}
        <div className="lg:col-span-3 space-y-4 flex flex-col justify-between">
          {/* Quick Actions */}
          <div className={`${cardClass} p-4`}>
            <div className="mb-3 flex items-center gap-2 text-xs font-semibold">
              <Zap className="h-4 w-4 text-amber-400" />
              <span>Quick Actions</span>
            </div>
            <div className="space-y-2">
              {quickActions.map((qa) => {
                const Icon = qa.icon;
                return (
                  <Link
                    key={qa.label}
                    to={qa.to}
                    className={`flex items-center justify-between rounded-xl border px-3 py-2 text-xs font-medium transition hover:border-cyan-400/60 hover:bg-cyan-500/10 ${
                      isDark ? 'border-slate-800 bg-slate-900/60' : 'border-slate-200 bg-slate-50'
                    }`}
                  >
                    <span className="flex items-center gap-2">
                      <Icon className="h-3.5 w-3.5 text-cyan-400" />
                      {qa.label}
                    </span>
                    <ChevronRight className="h-3.5 w-3.5 text-slate-400" />
                  </Link>
                );
              })}
            </div>
          </div>

          {/* Dashboard Progress Rings */}
          <div className={`${cardClass} p-4`}>
            <div className="mb-3 flex items-center justify-between text-xs">
              <span className="font-semibold flex items-center gap-1.5">
                <TrendingUp className="h-4 w-4 text-cyan-400" /> Dashboard
              </span>
              <Link to="/business" className="text-[11px] text-cyan-400 hover:underline">
                View More →
              </Link>
            </div>
            <div className="grid grid-cols-3 gap-2">
              <ProgressRing
                percent={taskCompletion}
                label="Tasks"
                sublabel={`${biz?.completed_tasks ?? 0}/${biz?.total_tasks ?? 0}`}
                strokeColor="#10B981"
                isDark={isDark}
              />
              <ProgressRing
                percent={runwayPct}
                label="Runway"
                sublabel={
                  biz?.finance.runway_months !== null && biz?.finance.runway_months !== undefined
                    ? `${biz.finance.runway_months}m`
                    : 'Ledger'
                }
                strokeColor="#06B6D4"
                isDark={isDark}
              />
              <ProgressRing
                percent={goalPct}
                label="Progress"
                sublabel={`${recordings.length} Recs`}
                strokeColor="#F59E0B"
                isDark={isDark}
              />
            </div>
          </div>

          {/* Signature Tagline */}
          <div className="text-center py-1">
            <p className="text-sm font-bold tracking-widest text-cyan-400">ZENO AI</p>
            <p className="text-[11px] tracking-wider text-slate-400">Think · Plan · Execute</p>
          </div>
        </div>
      </div>
    </div>
  );
}
