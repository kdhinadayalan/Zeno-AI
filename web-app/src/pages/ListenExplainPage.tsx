import React, { useEffect, useRef, useState } from 'react';
import {
  CheckSquare,
  Download,
  Edit3,
  FileAudio,
  FileVideo,
  Headphones,
  MessageCircle,
  Mic,
  Pause,
  Play,
  RefreshCw,
  Save,
  Search,
  ShieldAlert,
  Square,
  Trash2,
} from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { apiDownload, apiFetch, getTokens } from '../services/api';
import type {
  ActionItemOut,
  GeneratedDocOut,
  MeetingSummaryOut,
  RecordingItem,
  TranscriptOut,
} from '../types';

interface RecordingDetailResponse {
  recording: RecordingItem;
  transcript: TranscriptOut | null;
  summary: MeetingSummaryOut | null;
  action_items: ActionItemOut[];
  generated_documents: GeneratedDocOut[];
}

const EXPLAIN_MODES: Array<{ key: string; label: string }> = [
  { key: 'simple_english', label: 'Simple English' },
  { key: 'tamil', label: 'Tamil (தமிழ்)' },
  { key: 'bilingual', label: 'Tamil + English' },
  { key: 'beginner', label: 'Beginner' },
  { key: 'with_examples', label: 'With Examples' },
  { key: 'technical_terms', label: 'Technical Terms' },
  { key: 'topic_by_topic', label: 'Topic by Topic' },
];

const RESULT_TABS = [
  'Overview',
  'Full Transcript',
  'Simple Explanation',
  'Key Points',
  'Decisions',
  'Action Items',
  'Study Notes',
  'Ask ZENO',
  'Export Document',
] as const;

export function ListenExplainPage() {
  const { theme } = useAuth();
  const isDark = theme === 'dark';

  const [recordings, setRecordings] = useState<RecordingItem[]>([]);
  const [filterCat, setFilterCat] = useState<string>('');
  const [searchQuery, setSearchQuery] = useState('');
  const [view, setView] = useState<'dashboard' | 'record' | 'detail'>('dashboard');

  // Recording / Upload state
  const [title, setTitle] = useState('');
  const [category, setCategory] = useState('lecture');
  const [languageMode, setLanguageMode] = useState<'en' | 'ta' | 'ta-en' | 'auto'>('ta-en');
  const [consentConfirmed, setConsentConfirmed] = useState(false);

  const [isRecording, setIsRecording] = useState(false);
  const [isPaused, setIsPaused] = useState(false);
  const [elapsedSec, setElapsedSec] = useState(0);
  const [liveTranscript, setLiveTranscript] = useState('');
  const [recordedBlob, setRecordedBlob] = useState<Blob | null>(null);
  const [saving, setSaving] = useState(false);
  const [statusError, setStatusError] = useState('');

  // Detail state
  const [detail, setDetail] = useState<RecordingDetailResponse | null>(null);
  const [activeTab, setActiveTab] = useState<(typeof RESULT_TABS)[number]>('Overview');
  const [explainMode, setExplainMode] = useState('simple_english');
  const [transcriptSearch, setTranscriptSearch] = useState('');
  const [editingTranscript, setEditingTranscript] = useState(false);
  const [editedText, setEditedText] = useState('');
  const [askQuestion, setAskQuestion] = useState('');
  const [askResult, setAskResult] = useState<{
    answer: string;
    references: Array<{ timestamp: string; speaker: string; excerpt: string }>;
  } | null>(null);
  const [exportKind, setExportKind] = useState('classroom_lecture_notes');
  const [exportFmt, setExportFmt] = useState<'docx' | 'pdf' | 'txt'>('docx');
  const [exportPreview, setExportPreview] = useState('');
  const [exportedDoc, setExportedDoc] = useState<{ id: string; title: string; format: string } | null>(null);
  const [revealedMcqs, setRevealedMcqs] = useState<Record<number, boolean>>({});
  const [audioObjectUrl, setAudioObjectUrl] = useState<string | null>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const timerRef = useRef<number | null>(null);
  const srRef = useRef<any>(null);

  const loadRecordings = async () => {
    const params = new URLSearchParams();
    if (filterCat) params.set('category', filterCat);
    if (searchQuery) params.set('search', searchQuery);
    const qs = params.toString() ? `?${params.toString()}` : '';
    const list = await apiFetch<RecordingItem[]>(`/listen/recordings${qs}`);
    setRecordings(list);
  };

  useEffect(() => {
    loadRecordings().catch(() => {});
  }, [filterCat, searchQuery]);

  const openDetail = async (id: string) => {
    const d = await apiFetch<RecordingDetailResponse>(`/listen/recordings/${id}`);
    setDetail(d);
    setEditedText(d.transcript?.full_text || '');
    setEditingTranscript(false);
    setAskResult(null);
    setExportPreview('');
    setExportedDoc(null);
    setActiveTab('Overview');
    setView('detail');

    if (audioObjectUrl) URL.revokeObjectURL(audioObjectUrl);
    setAudioObjectUrl(null);
    if (d.recording.has_audio) {
      const apiBase = import.meta.env.VITE_API_BASE_URL || '/api';
      const { access } = getTokens();
      fetch(`${apiBase}/listen/recordings/${id}/audio`, {
        headers: access ? { Authorization: `Bearer ${access}` } : {},
      })
        .then((r) => (r.ok ? r.blob() : null))
        .then((blob) => {
          if (blob) setAudioObjectUrl(URL.createObjectURL(blob));
        })
        .catch(() => {});
    }
  };

  const seekAudioSeconds = (seconds: number) => {
    if (!audioRef.current) return;
    audioRef.current.currentTime = seconds;
    audioRef.current.play().catch(() => {});
  };

  const startLiveRecording = async () => {
    setStatusError('');
    if (!consentConfirmed) {
      setStatusError('Please confirm participant consent before starting recording.');
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mr = new MediaRecorder(stream);
      chunksRef.current = [];
      mr.ondataavailable = (ev) => {
        if (ev.data.size > 0) chunksRef.current.push(ev.data);
      };
      mr.onstop = () => {
        const blob = new Blob(chunksRef.current, { type: mr.mimeType || 'audio/webm' });
        setRecordedBlob(blob);
        stream.getTracks().forEach((t) => t.stop());
      };
      mr.start(1000);
      mediaRecorderRef.current = mr;
      setRecordedBlob(null);
      setElapsedSec(0);
      setIsRecording(true);
      setIsPaused(false);

      timerRef.current = window.setInterval(() => {
        setElapsedSec((prev) => prev + 1);
      }, 1000);

      const SR = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
      if (SR) {
        const sr = new SR();
        sr.lang = languageMode === 'ta' ? 'ta-IN' : 'en-IN';
        sr.continuous = true;
        sr.interimResults = true;
        sr.onresult = (event: any) => {
          const text = Array.from(event.results)
            .map((r: any) => r[0].transcript)
            .join(' ');
          setLiveTranscript(text);
        };
        sr.start();
        srRef.current = sr;
      }
    } catch {
      setStatusError('Microphone permission denied or unavailable. You can still paste a live transcript or upload an audio/video file.');
    }
  };

  const pauseOrResume = () => {
    const mr = mediaRecorderRef.current;
    if (!mr) return;
    if (isPaused) {
      mr.resume();
      timerRef.current = window.setInterval(() => setElapsedSec((p) => p + 1), 1000);
      setIsPaused(false);
    } else {
      mr.pause();
      if (timerRef.current) clearInterval(timerRef.current);
      setIsPaused(true);
    }
  };

  const stopLiveRecording = () => {
    if (timerRef.current) clearInterval(timerRef.current);
    if (srRef.current) {
      try {
        srRef.current.stop();
      } catch {
        // ignore
      }
    }
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      mediaRecorderRef.current.stop();
    }
    setIsRecording(false);
    setIsPaused(false);
  };

  const saveRecordedSession = async () => {
    setStatusError('');
    if (!consentConfirmed) {
      setStatusError('Please confirm participant recording consent.');
      return;
    }
    const recTitle = title.trim() || `${category.toUpperCase()} Recording`;
    setSaving(true);
    try {
      if (recordedBlob) {
        const form = new FormData();
        form.append('file', recordedBlob, 'live-recording.webm');
        form.append('title', recTitle);
        form.append('category', category);
        form.append('source_type', 'live_mic');
        form.append('language_mode', languageMode);
        form.append('consent_confirmed', 'true');
        form.append('duration_seconds', String(elapsedSec));
        if (liveTranscript.trim()) form.append('live_transcript', liveTranscript.trim());
        const created = await apiFetch<RecordingItem>('/listen/recordings', {
          method: 'POST',
          body: form,
        });
        await loadRecordings();
        await openDetail(created.id);
      } else if (liveTranscript.trim()) {
        const created = await apiFetch<RecordingItem>('/listen/recordings/live', {
          method: 'POST',
          body: JSON.stringify({
            title: recTitle,
            category,
            language_mode: languageMode,
            duration_seconds: elapsedSec,
            consent_confirmed: true,
            transcript_text: liveTranscript.trim(),
          }),
        });
        await loadRecordings();
        await openDetail(created.id);
      } else {
        setStatusError('Record audio or enter transcript text before saving.');
      }
    } catch (err) {
      setStatusError(err instanceof Error ? err.message : 'Failed to save recording');
    } finally {
      setSaving(false);
    }
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>, sourceType: 'audio_upload' | 'video_upload') => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (!consentConfirmed) {
      setStatusError('Please check the participant consent confirmation box before uploading.');
      e.target.value = '';
      return;
    }
    setSaving(true);
    setStatusError('');
    try {
      const form = new FormData();
      form.append('file', file);
      form.append('title', title.trim() || file.name.replace(/\.[^.]+$/, ''));
      form.append('category', category);
      form.append('source_type', sourceType);
      form.append('language_mode', languageMode);
      form.append('consent_confirmed', 'true');
      const created = await apiFetch<RecordingItem>('/listen/recordings', {
        method: 'POST',
        body: form,
      });
      await loadRecordings();
      await openDetail(created.id);
    } catch (err) {
      setStatusError(err instanceof Error ? err.message : 'Upload failed');
    } finally {
      setSaving(false);
      e.target.value = '';
    }
  };

  const handleDeleteRecording = async (id: string) => {
    await apiFetch(`/listen/recordings/${id}`, { method: 'DELETE' });
    setRecordings((prev) => prev.filter((r) => r.id !== id));
    if (detail?.recording.id === id) {
      setDetail(null);
      setView('dashboard');
    }
  };

  const saveTranscriptEdits = async () => {
    if (!detail) return;
    await apiFetch(`/listen/recordings/${detail.recording.id}/transcript`, {
      method: 'PUT',
      body: JSON.stringify({ full_text: editedText, reanalyze: true }),
    });
    await openDetail(detail.recording.id);
  };

  const askAboutRec = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!detail || !askQuestion.trim()) return;
    const res = await apiFetch<NonNullable<typeof askResult>>(
      `/listen/recordings/${detail.recording.id}/ask`,
      {
        method: 'POST',
        body: JSON.stringify({ question: askQuestion, language: languageMode }),
      }
    );
    setAskResult(res);
  };

  const generateExport = async (customMd?: string) => {
    if (!detail) return;
    const res = await apiFetch<{
      id: string;
      title: string;
      format: string;
      content_markdown: string;
    }>(`/listen/recordings/${detail.recording.id}/export`, {
      method: 'POST',
      body: JSON.stringify({
        doc_kind: exportKind,
        format: exportFmt,
        custom_markdown: customMd || null,
      }),
    });
    setExportPreview(res.content_markdown);
    setExportedDoc({ id: res.id, title: res.title, format: res.format });
  };

  const convertActionToTask = async (itemId: string) => {
    await apiFetch(`/listen/action-items/${itemId}/convert-task`, { method: 'POST' });
    if (detail) await openDetail(detail.recording.id);
  };

  const fmtTimer = (sec: number) => {
    const m = Math.floor(sec / 60).toString().padStart(2, '0');
    const s = Math.floor(sec % 60).toString().padStart(2, '0');
    return `${m}:${s}`;
  };

  const cardBg = isDark ? 'border-slate-800 bg-[#0F172A]' : 'border-slate-200 bg-white';

  return (
    <div className="mx-auto max-w-7xl space-y-5">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="rounded-xl bg-emerald-500/15 p-2.5 text-emerald-400">
            <Headphones className="h-5 w-5" />
          </div>
          <div>
            <h2 className="text-xl font-bold">ZENO Listen & Explain</h2>
            <p className="text-xs text-slate-400">
              AI Meeting, Seminar & Lecture Assistant — English, Tamil & Bilingual
            </p>
          </div>
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => setView('dashboard')}
            className={`rounded-xl border px-3.5 py-2 text-xs font-medium ${
              view === 'dashboard' ? 'border-cyan-500 bg-cyan-500/15 text-cyan-400' : 'border-slate-700'
            }`}
          >
            My Recordings
          </button>
          <button
            onClick={() => setView('record')}
            className="inline-flex items-center gap-1.5 rounded-xl bg-cyan-500 px-4 py-2 text-xs font-semibold text-slate-950 hover:bg-cyan-400"
          >
            <Mic className="h-4 w-4" />
            New Recording / Upload
          </button>
        </div>
      </div>

      {/* Privacy & Participant Consent Banner */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-amber-500/30 bg-amber-500/10 px-4 py-3 text-xs text-amber-200">
        <div className="flex items-center gap-2">
          <ShieldAlert className="h-4 w-4 shrink-0 text-amber-400" />
          <span>
            Privacy Notice: Recording only starts when you press Start. Always obtain participant permission and follow recording rules.
          </span>
        </div>
        <label className="flex items-center gap-2 font-semibold cursor-pointer">
          <input
            type="checkbox"
            checked={consentConfirmed}
            onChange={(e) => setConsentConfirmed(e.target.checked)}
            className="h-4 w-4 accent-amber-400"
          />
          Participant consent confirmed
        </label>
      </div>

      {statusError && (
        <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-2.5 text-xs text-rose-300">
          {statusError}
        </div>
      )}

      {/* VIEW 1: DASHBOARD */}
      {view === 'dashboard' && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap gap-2 text-xs">
              {['', 'meeting', 'lecture', 'seminar', 'workshop'].map((cat) => (
                <button
                  key={cat}
                  onClick={() => setFilterCat(cat)}
                  className={`rounded-xl border px-3 py-1.5 capitalize ${
                    filterCat === cat
                      ? 'border-cyan-500 bg-cyan-500/15 text-cyan-400'
                      : 'border-slate-700 text-slate-400'
                  }`}
                >
                  {cat || 'All'}
                </button>
              ))}
            </div>

            <div className="relative">
              <Search className="absolute left-3 top-2.5 h-3.5 w-3.5 text-slate-400" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search recordings..."
                className="rounded-xl border border-slate-700 bg-slate-900/50 pl-8 pr-3 py-1.5 text-xs outline-none focus:border-cyan-400"
              />
            </div>
          </div>

          {recordings.length === 0 ? (
            <div className={`rounded-2xl border p-10 text-center ${cardBg}`}>
              <Headphones className="mx-auto h-10 w-10 text-slate-500 mb-3" />
              <p className="text-sm font-semibold">No recordings yet</p>
              <p className="mt-1 text-xs text-slate-400">
                Click "New Recording / Upload" to capture a lecture, seminar, or meeting.
              </p>
            </div>
          ) : (
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {recordings.map((r) => (
                <div
                  key={r.id}
                  onClick={() => openDetail(r.id)}
                  className={`cursor-pointer rounded-2xl border p-4 transition hover:border-cyan-500/50 ${cardBg}`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <h3 className="font-semibold text-sm line-clamp-1">{r.title}</h3>
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        handleDeleteRecording(r.id);
                      }}
                      className="text-rose-400 hover:text-rose-300"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                  <div className="mt-2 flex flex-wrap gap-1.5 text-[11px]">
                    <span className="rounded-md bg-cyan-500/15 px-2 py-0.5 text-cyan-400 capitalize">
                      {r.category}
                    </span>
                    <span className="rounded-md bg-slate-800 px-2 py-0.5 text-slate-300 uppercase">
                      {r.language_mode}
                    </span>
                    <span className="rounded-md bg-emerald-500/15 px-2 py-0.5 text-emerald-400">
                      {fmtTimer(r.duration_seconds)}
                    </span>
                  </div>
                  <p className="mt-3 text-[11px] text-slate-400">
                    Status: {r.status} | {new Date(r.created_at).toLocaleDateString()}
                  </p>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* VIEW 2: LIVE RECORDING & UPLOAD */}
      {view === 'record' && (
        <div className={`rounded-2xl border p-6 space-y-6 ${cardBg}`}>
          <div className="grid gap-4 md:grid-cols-3">
            <div>
              <label className="mb-1 block text-xs text-slate-400">Session Title</label>
              <input
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g., Operating Systems Unit 2"
                className="w-full rounded-xl border border-slate-700 bg-slate-900/50 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs text-slate-400">Category</label>
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="w-full rounded-xl border border-slate-700 bg-slate-900/50 px-3 py-2 text-sm"
              >
                <option value="lecture">Classroom Lecture</option>
                <option value="meeting">Business Meeting</option>
                <option value="seminar">Seminar / Workshop</option>
                <option value="interview">Interview</option>
                <option value="discussion">Discussion</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs text-slate-400">Speech Language</label>
              <select
                value={languageMode}
                onChange={(e) => setLanguageMode(e.target.value as typeof languageMode)}
                className="w-full rounded-xl border border-slate-700 bg-slate-900/50 px-3 py-2 text-sm"
              >
                <option value="en">English</option>
                <option value="ta">Tamil (தமிழ்)</option>
                <option value="ta-en">Tamil + English Mixed</option>
                <option value="auto">Auto Detect</option>
              </select>
            </div>
          </div>

          <div className="flex flex-col items-center justify-center rounded-2xl border border-slate-800 bg-slate-900/40 p-8 text-center">
            <button
              type="button"
              onClick={isRecording ? stopLiveRecording : startLiveRecording}
              className={`flex h-24 w-24 items-center justify-center rounded-full shadow-xl transition ${
                isRecording
                  ? 'bg-rose-500 text-white animate-pulse shadow-rose-500/30'
                  : 'bg-gradient-to-br from-cyan-400 to-blue-600 text-white shadow-cyan-500/30 hover:scale-105'
              }`}
            >
              {isRecording ? <Square className="h-9 w-9" /> : <Mic className="h-9 w-9" />}
            </button>

            <p className="mt-4 text-2xl font-mono font-bold text-cyan-400">
              {fmtTimer(elapsedSec)}
            </p>
            <p className="mt-1 text-xs text-slate-400">
              {isRecording
                ? isPaused
                  ? 'Recording Paused'
                  : 'Listening & Recording Active...'
                : 'Press Microphone to Start Explicit Recording'}
            </p>

            {isRecording && (
              <div className="mt-4 flex gap-3">
                <button
                  type="button"
                  onClick={pauseOrResume}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 px-4 py-2 text-xs font-medium"
                >
                  {isPaused ? <Play className="h-4 w-4" /> : <Pause className="h-4 w-4" />}
                  {isPaused ? 'Resume' : 'Pause'}
                </button>
                <button
                  type="button"
                  onClick={stopLiveRecording}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-rose-500 px-4 py-2 text-xs font-semibold text-white"
                >
                  <Square className="h-4 w-4" />
                  Stop
                </button>
              </div>
            )}
          </div>

          <div>
            <label className="mb-1 block text-xs text-slate-400">
              Live Transcript Preview / Manual Speech Notes
            </label>
            <textarea
              rows={5}
              value={liveTranscript}
              onChange={(e) => setLiveTranscript(e.target.value)}
              placeholder="Live speech recognition text appears here automatically in supported browsers, or you can paste/type spoken notes to analyze immediately..."
              className="w-full rounded-xl border border-slate-700 bg-slate-900/50 p-3 text-sm outline-none focus:border-cyan-400"
            />
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap gap-2">
              <label className="inline-flex cursor-pointer items-center gap-2 rounded-xl border border-slate-700 px-4 py-2 text-xs font-medium hover:border-cyan-500/50">
                <FileAudio className="h-4 w-4 text-cyan-400" />
                Upload Audio
                <input
                  type="file"
                  accept="audio/*,.txt,.md"
                  onChange={(e) => handleFileUpload(e, 'audio_upload')}
                  className="hidden"
                />
              </label>

              <label className="inline-flex cursor-pointer items-center gap-2 rounded-xl border border-slate-700 px-4 py-2 text-xs font-medium hover:border-cyan-500/50">
                <FileVideo className="h-4 w-4 text-blue-400" />
                Upload Video
                <input
                  type="file"
                  accept="video/*"
                  onChange={(e) => handleFileUpload(e, 'video_upload')}
                  className="hidden"
                />
              </label>
            </div>

            <button
              type="button"
              onClick={saveRecordedSession}
              disabled={saving}
              className="inline-flex items-center gap-2 rounded-xl bg-emerald-500 px-5 py-2.5 text-xs font-semibold text-slate-950 hover:bg-emerald-400 disabled:opacity-50"
            >
              <Save className="h-4 w-4" />
              {saving ? 'Processing & Analyzing...' : 'Save & Analyze Recording'}
            </button>
          </div>
        </div>
      )}

      {/* VIEW 3: RESULTS SCREEN (9 TABS) */}
      {view === 'detail' && detail && (
        <div className={`rounded-2xl border p-5 space-y-5 ${cardBg}`}>
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 pb-4">
            <div>
              <h3 className="text-lg font-bold">{detail.recording.title}</h3>
              <p className="text-xs text-slate-400">
                Category: {detail.recording.category} | Language: {detail.recording.language_mode} | Duration:{' '}
                {fmtTimer(detail.recording.duration_seconds)} | Provider: {detail.transcript?.provider}
              </p>
            </div>
            <button
              onClick={async () => {
                await apiFetch(`/listen/recordings/${detail.recording.id}/reanalyze`, { method: 'POST' });
                await openDetail(detail.recording.id);
              }}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 px-3 py-1.5 text-xs hover:border-cyan-500"
            >
              <RefreshCw className="h-3.5 w-3.5" /> Re-analyze
            </button>
          </div>

          {audioObjectUrl && (
            <div className="rounded-xl border border-slate-800 bg-slate-900/40 p-3">
              <p className="mb-1.5 text-[11px] text-slate-400">
                Audio Playback (click any [MM:SS] timestamp in Transcript to jump)
              </p>
              <audio ref={audioRef} controls src={audioObjectUrl} className="w-full h-9" />
            </div>
          )}

          {/* 9 Tabs */}
          <div className="flex flex-wrap gap-1.5 border-b border-slate-800 pb-3">
            {RESULT_TABS.map((tab) => (
              <button
                key={tab}
                onClick={() => setActiveTab(tab)}
                className={`rounded-xl px-3 py-1.5 text-xs font-medium transition ${
                  activeTab === tab
                    ? 'bg-cyan-500 text-slate-950 font-semibold'
                    : 'bg-slate-800/40 text-slate-300 hover:text-white'
                }`}
              >
                {tab}
              </button>
            ))}
          </div>

          {/* TAB 1: Overview */}
          {activeTab === 'Overview' && detail.summary && (
            <div className="space-y-4 text-sm">
              <div className="rounded-xl border border-slate-800 bg-slate-900/40 p-4">
                <p className="text-xs font-semibold text-cyan-400 uppercase">Main Topic</p>
                <p className="mt-1 font-medium">{detail.summary.main_topic}</p>
              </div>
              <div className="rounded-xl border border-slate-800 bg-slate-900/40 p-4">
                <p className="text-xs font-semibold text-cyan-400 uppercase">Overview</p>
                <p className="mt-1 leading-relaxed">{detail.summary.overview}</p>
              </div>
              <div className="rounded-xl border border-slate-800 bg-slate-900/40 p-4">
                <p className="text-xs font-semibold text-cyan-400 uppercase">Conclusion</p>
                <p className="mt-1">{detail.summary.conclusion}</p>
              </div>
            </div>
          )}

          {/* TAB 2: Full Transcript */}
          {activeTab === 'Full Transcript' && detail.transcript && (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <input
                  type="text"
                  value={transcriptSearch}
                  onChange={(e) => setTranscriptSearch(e.target.value)}
                  placeholder="Search within transcript..."
                  className="rounded-xl border border-slate-700 bg-slate-900/50 px-3 py-1.5 text-xs"
                />
                <button
                  onClick={() => setEditingTranscript(!editingTranscript)}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 px-3 py-1.5 text-xs"
                >
                  <Edit3 className="h-3.5 w-3.5" />
                  {editingTranscript ? 'Cancel Edit' : 'Edit Transcript'}
                </button>
              </div>

              {editingTranscript ? (
                <div className="space-y-2">
                  <textarea
                    rows={8}
                    value={editedText}
                    onChange={(e) => setEditedText(e.target.value)}
                    className="w-full rounded-xl border border-slate-700 bg-slate-900/60 p-3 text-sm"
                  />
                  <button
                    onClick={saveTranscriptEdits}
                    className="rounded-xl bg-emerald-500 px-4 py-2 text-xs font-semibold text-slate-950"
                  >
                    Save Corrections & Re-analyze
                  </button>
                </div>
              ) : (
                <div className="space-y-2 max-h-96 overflow-y-auto">
                  {detail.transcript.segments
                    .filter((s) =>
                      !transcriptSearch.trim() ||
                      s.text.toLowerCase().includes(transcriptSearch.toLowerCase())
                    )
                    .map((s) => (
                      <div key={s.id} className="rounded-xl border border-slate-800/80 p-3 text-sm">
                        <div className="flex items-center gap-2 text-xs text-cyan-400 mb-1">
                          <button
                            type="button"
                            onClick={() => seekAudioSeconds(s.start_seconds)}
                            className="font-mono hover:underline"
                            title="Jump to timestamp"
                          >
                            [{fmtTimer(s.start_seconds)}]
                          </button>
                          <span className="font-semibold">{s.speaker_label}</span>
                          {s.is_uncertain && (
                            <span className="rounded bg-amber-500/20 px-1.5 py-0.5 text-[10px] text-amber-300">
                              Uncertain Audio
                            </span>
                          )}
                        </div>
                        <p>{s.text}</p>
                      </div>
                    ))}
                </div>
              )}
            </div>
          )}

          {/* TAB 3: Simple Explanation (7 Modes) */}
          {activeTab === 'Simple Explanation' && detail.summary && (
            <div className="space-y-4">
              <div className="flex flex-wrap gap-2">
                {EXPLAIN_MODES.map((m) => (
                  <button
                    key={m.key}
                    onClick={() => setExplainMode(m.key)}
                    className={`rounded-xl border px-3 py-1.5 text-xs font-medium ${
                      explainMode === m.key
                        ? 'border-emerald-500 bg-emerald-500/15 text-emerald-400'
                        : 'border-slate-700 text-slate-400'
                    }`}
                  >
                    {m.label}
                  </button>
                ))}
              </div>
              <div className="whitespace-pre-wrap rounded-xl border border-slate-800 bg-slate-900/50 p-4 text-sm leading-relaxed">
                {detail.summary.simple_explanations_json[explainMode] || 'No explanation generated for this mode.'}
              </div>
            </div>
          )}

          {/* TAB 4: Key Points */}
          {activeTab === 'Key Points' && detail.summary && (
            <div className="space-y-3 text-sm">
              <h4 className="font-semibold text-cyan-400">Discussion Points</h4>
              <ul className="list-disc pl-5 space-y-1.5">
                {detail.summary.discussion_points_json.map((p, i) => (
                  <li key={i}>{p}</li>
                ))}
              </ul>
              <h4 className="font-semibold text-cyan-400 pt-2">Key Explanations</h4>
              <ul className="list-disc pl-5 space-y-1.5">
                {detail.summary.key_explanations_json.map((p, i) => (
                  <li key={i}>{p}</li>
                ))}
              </ul>
            </div>
          )}

          {/* TAB 5: Decisions */}
          {activeTab === 'Decisions' && detail.summary && (
            <div className="space-y-2 text-sm">
              {detail.summary.decisions_json.length === 0 ? (
                <p className="text-slate-400">No explicit decisions were detected in this recording.</p>
              ) : (
                detail.summary.decisions_json.map((d, i) => (
                  <div key={i} className="rounded-xl border border-slate-800 p-3">
                    {d}
                  </div>
                ))
              )}
            </div>
          )}

          {/* TAB 6: Action Items */}
          {activeTab === 'Action Items' && (
            <div className="space-y-2 text-sm">
              {detail.action_items.length === 0 ? (
                <p className="text-slate-400">No explicit action items detected.</p>
              ) : (
                detail.action_items.map((a) => (
                  <div
                    key={a.id}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-800 p-3"
                  >
                    <div>
                      <p className="font-medium">{a.description}</p>
                      <p className="text-xs text-slate-400">
                        Assigned: {a.assigned_to || 'Not specified'} | Due: {a.due_date_text || 'Not mentioned'}
                      </p>
                    </div>
                    {a.linked_task_id ? (
                      <span className="inline-flex items-center gap-1 text-xs text-emerald-400">
                        <CheckSquare className="h-4 w-4" /> Added to Tasks
                      </span>
                    ) : (
                      <button
                        onClick={() => convertActionToTask(a.id)}
                        className="rounded-lg bg-cyan-500/15 px-3 py-1.5 text-xs font-semibold text-cyan-400 hover:bg-cyan-500/25"
                      >
                        Add to Tasks
                      </button>
                    )}
                  </div>
                ))
              )}
            </div>
          )}

          {/* TAB 7: Study Notes */}
          {activeTab === 'Study Notes' && detail.summary && (
            <div className="space-y-4 text-sm">
              {(() => {
                const sn = detail.summary.study_notes_json as any;
                const mcqs = (sn.mcqs || []) as Array<{ question: string; options: string[]; answer: string }>;
                const saq = (sn.short_answer_questions || []) as Array<{ question: string; answer: string }>;
                return (
                  <>
                    <div className="rounded-xl border border-slate-800 p-4">
                      <p className="text-xs font-semibold text-cyan-400 uppercase mb-1">Revision Summary</p>
                      <p>{sn.revision_summary}</p>
                    </div>
                    <div className="rounded-xl border border-slate-800 p-4">
                      <p className="text-xs font-semibold text-cyan-400 uppercase mb-2">Exam Key Points</p>
                      <ul className="list-disc pl-5 space-y-1">
                        {(sn.exam_key_points || []).map((pt: string, i: number) => (
                          <li key={i}>{pt}</li>
                        ))}
                      </ul>
                    </div>
                    <div className="rounded-xl border border-slate-800 p-4 space-y-2">
                      <p className="text-xs font-semibold text-cyan-400 uppercase">Short-Answer Questions</p>
                      {saq.map((q, i) => (
                        <div key={i} className="border-b border-slate-800/70 pb-2">
                          <p className="font-medium">Q: {q.question}</p>
                          <p className="text-xs text-slate-400 mt-0.5">A: {q.answer}</p>
                        </div>
                      ))}
                    </div>
                    <div className="rounded-xl border border-slate-800 p-4 space-y-3">
                      <p className="text-xs font-semibold text-cyan-400 uppercase">MCQs</p>
                      {mcqs.map((m, i) => (
                        <div key={i} className="space-y-1">
                          <p className="font-medium">{i + 1}. {m.question}</p>
                          <ul className="pl-4 text-xs text-slate-300 space-y-0.5">
                            {m.options.map((o, oi) => (
                              <li key={oi}>• {o}</li>
                            ))}
                          </ul>
                          <button
                            onClick={() => setRevealedMcqs((p) => ({ ...p, [i]: !p[i] }))}
                            className="text-xs text-cyan-400 underline"
                          >
                            {revealedMcqs[i] ? `Answer: ${m.answer}` : 'Show Answer'}
                          </button>
                        </div>
                      ))}
                    </div>
                  </>
                );
              })()}
            </div>
          )}

          {/* TAB 8: Ask ZENO */}
          {activeTab === 'Ask ZENO' && (
            <div className="space-y-4">
              <form onSubmit={askAboutRec} className="flex gap-2">
                <input
                  type="text"
                  value={askQuestion}
                  onChange={(e) => setAskQuestion(e.target.value)}
                  placeholder="Ask anything about this recording (e.g., Explain this lecture in Tamil)..."
                  className="flex-1 rounded-xl border border-slate-700 bg-slate-900/50 px-3.5 py-2 text-sm"
                />
                <button
                  type="submit"
                  className="inline-flex items-center gap-1.5 rounded-xl bg-cyan-500 px-4 py-2 text-xs font-semibold text-slate-950"
                >
                  <MessageCircle className="h-4 w-4" /> Ask ZENO
                </button>
              </form>

              {askResult && (
                <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4 space-y-3">
                  <div className="whitespace-pre-wrap text-sm">{askResult.answer}</div>
                  {askResult.references.length > 0 && (
                    <div className="border-t border-slate-800 pt-2 text-xs text-cyan-400 space-y-1">
                      <p className="font-semibold">Transcript References:</p>
                      {askResult.references.map((r, i) => (
                        <p key={i}>
                          [{r.timestamp}] {r.speaker}: {r.excerpt}
                        </p>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          {/* TAB 9: Export Document */}
          {activeTab === 'Export Document' && (
            <div className="space-y-4">
              <div className="grid gap-3 md:grid-cols-3">
                <select
                  value={exportKind}
                  onChange={(e) => setExportKind(e.target.value)}
                  className="rounded-xl border border-slate-700 bg-slate-900/50 px-3 py-2 text-sm"
                >
                  <option value="simple_summary">Simple Meeting Summary</option>
                  <option value="meeting_minutes">Detailed Meeting Minutes</option>
                  <option value="classroom_lecture_notes">Classroom Lecture Notes</option>
                  <option value="seminar_summary">Seminar Summary</option>
                  <option value="topic_study_notes">Topic-Wise Study Notes</option>
                  <option value="action_item_report">Action-Item Report</option>
                  <option value="executive_proposal">Executive Client Proposal</option>
                  <option value="followup_email_draft">Follow-Up Email Draft</option>
                  <option value="full_transcript">Full Transcript Document</option>
                </select>

                <select
                  value={exportFmt}
                  onChange={(e) => setExportFmt(e.target.value as typeof exportFmt)}
                  className="rounded-xl border border-slate-700 bg-slate-900/50 px-3 py-2 text-sm"
                >
                  <option value="docx">Word Document (.DOCX)</option>
                  <option value="pdf">PDF Document (.PDF)</option>
                  <option value="txt">Plain Text (.TXT)</option>
                </select>

                <button
                  onClick={() => generateExport()}
                  className="rounded-xl bg-cyan-500 px-4 py-2 text-xs font-semibold text-slate-950"
                >
                  Generate Preview
                </button>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-800/80 bg-slate-900/40 p-3 text-xs">
                <span className="text-slate-300">
                  Business Workflow: Draft a post-meeting follow-up email and send it to the Approval Queue before sending.
                </span>
                <button
                  onClick={async () => {
                    const res = await apiFetch<{ approval_id: string; draft_preview: string }>(
                      `/listen/recordings/${detail.recording.id}/propose-followup`,
                      { method: 'POST' }
                    );
                    setExportPreview(res.draft_preview);
                    setStatusError('');
                  }}
                  className="rounded-xl border border-emerald-500/40 bg-emerald-500/15 px-3 py-1.5 font-semibold text-emerald-400 hover:bg-emerald-500/25"
                >
                  Propose Follow-Up Email (Approvals)
                </button>
              </div>

              {exportPreview && (
                <div className="space-y-3">
                  <textarea
                    rows={10}
                    value={exportPreview}
                    onChange={(e) => setExportPreview(e.target.value)}
                    className="w-full rounded-xl border border-slate-700 bg-slate-900/50 p-3 font-mono text-xs"
                  />
                  <div className="flex flex-wrap gap-2">
                    <button
                      onClick={() => generateExport(exportPreview)}
                      className="rounded-xl border border-cyan-500/40 bg-cyan-500/10 px-4 py-2 text-xs font-semibold text-cyan-400"
                    >
                      Save Edits & Re-render File
                    </button>
                    {exportedDoc && (
                      <button
                        onClick={() =>
                          apiDownload(
                            `/listen/documents/${exportedDoc.id}/download`,
                            `${exportedDoc.title}.${exportedDoc.format}`
                          )
                        }
                        className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-500 px-4 py-2 text-xs font-semibold text-slate-950"
                      >
                        <Download className="h-4 w-4" />
                        Download .{exportedDoc.format.toUpperCase()}
                      </button>
                    )}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
