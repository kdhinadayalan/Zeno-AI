import React, { useEffect, useRef, useState } from 'react';
import {
  Bot,
  CheckCircle2,
  FileText,
  Headphones,
  Mic,
  MicOff,
  Plus,
  Send,
  ShieldAlert,
  Trash2,
  Volume2,
  XCircle,
} from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { apiFetch, getTokens } from '../services/api';
import type {
  Conversation,
  DocumentItem,
  Message,
  RecordingItem,
} from '../types';

const QUICK_ACTIONS = [
  'Summarize my tasks and overdue items',
  'Check my expense runway and financial summary',
  'Research multi-agent AI architectures with sources',
  'Create an exam study plan with viva questions',
  'Create task to prepare project viva presentation',
];

export function AssistantPage() {
  const { user, theme } = useAuth();
  const isDark = theme === 'dark';

  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [activeConv, setActiveConv] = useState<Conversation | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [docs, setDocs] = useState<DocumentItem[]>([]);
  const [recordings, setRecordings] = useState<RecordingItem[]>([]);

  const [input, setInput] = useState('');
  const [language, setLanguage] = useState<'en' | 'ta' | 'ta-en' | 'auto'>(
    user?.settings?.preferred_language || 'en'
  );
  const [attachedDocId, setAttachedDocId] = useState<string>('');
  const [attachedRecId, setAttachedRecId] = useState<string>('');
  const [sending, setSending] = useState(false);
  const [liveProgress, setLiveProgress] = useState<string>('');
  const [listening, setListening] = useState(false);
  const [statusNote, setStatusNote] = useState('');

  const bottomRef = useRef<HTMLDivElement>(null);
  const recognitionRef = useRef<any>(null);

  const loadInitial = async () => {
    const [convs, docList, recList] = await Promise.all([
      apiFetch<Conversation[]>('/conversations'),
      apiFetch<DocumentItem[]>('/documents'),
      apiFetch<RecordingItem[]>('/listen/recordings'),
    ]);
    setConversations(convs);
    setDocs(docList);
    setRecordings(recList);
    if (convs.length > 0 && !activeConv) {
      setActiveConv(convs[0]);
    }
  };

  useEffect(() => {
    loadInitial().catch(() => {});
  }, []);

  useEffect(() => {
    if (!activeConv) {
      setMessages([]);
      return;
    }
    apiFetch<Message[]>(`/conversations/${activeConv.id}/messages`)
      .then(setMessages)
      .catch(() => setMessages([]));
  }, [activeConv?.id]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, sending]);

  const createNewChat = async (): Promise<Conversation> => {
    const conv = await apiFetch<Conversation>('/conversations', {
      method: 'POST',
      body: JSON.stringify({ title: 'New Conversation', mode: 'assistant' }),
    });
    setConversations((prev) => [conv, ...prev]);
    setActiveConv(conv);
    setMessages([]);
    return conv;
  };

  const deleteConv = async (id: string) => {
    await apiFetch(`/conversations/${id}`, { method: 'DELETE' });
    setConversations((prev) => prev.filter((c) => c.id !== id));
    if (activeConv?.id === id) setActiveConv(null);
  };

  const handleSend = async (overrideText?: string) => {
    const text = (overrideText ?? input).trim();
    if (!text || sending) return;
    setSending(true);
    setLiveProgress('Manager Agent planning...');
    setStatusNote('');

    try {
      const conv = activeConv || (await createNewChat());
      if (!overrideText) setInput('');

      const apiBase = import.meta.env.VITE_API_BASE_URL || '/api';
      const { access } = getTokens();
      const resp = await fetch(`${apiBase}/conversations/${conv.id}/messages/stream`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...(access ? { Authorization: `Bearer ${access}` } : {}),
        },
        body: JSON.stringify({
          content: text,
          language,
          document_id: attachedDocId || null,
          recording_id: attachedRecId || null,
        }),
      });

      if (!resp.ok || !resp.body) {
        throw new Error(`Stream request failed (${resp.status})`);
      }

      const reader = resp.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n\n');
        buffer = lines.pop() || '';
        for (const chunk of lines) {
          const line = chunk.trim();
          if (!line.startsWith('data: ')) continue;
          const ev = JSON.parse(line.slice(6));
          if (ev.type === 'planning' || ev.type === 'critic') {
            setLiveProgress(ev.message);
          } else if (ev.type === 'agent_start') {
            setLiveProgress(`Running ${ev.agent}...`);
          } else if (ev.type === 'agent_done') {
            setLiveProgress(`Completed ${ev.agent} (${ev.duration_ms ?? 0} ms)`);
          } else if (ev.type === 'complete') {
            setMessages((prev) => [...prev, ev.user_message, ev.assistant_message]);
          }
        }
      }

      const updatedConvs = await apiFetch<Conversation[]>('/conversations');
      setConversations(updatedConvs);
    } catch (err) {
      setStatusNote(err instanceof Error ? err.message : 'Failed to send message');
    } finally {
      setSending(false);
      setLiveProgress('');
    }
  };

  const toggleMic = () => {
    // Voice barge-in: immediately stop TTS playback when user activates microphone
    if ('speechSynthesis' in window) window.speechSynthesis.cancel();
    const SR = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SR) {
      setStatusNote('Browser speech recognition is unavailable here. Please type your prompt.');
      return;
    }
    if (listening && recognitionRef.current) {
      recognitionRef.current.stop();
      setListening(false);
      return;
    }
    const rec = new SR();
    rec.lang = language === 'ta' ? 'ta-IN' : 'en-IN';
    rec.interimResults = true;
    rec.continuous = false;
    rec.onresult = (e: any) => {
      const transcript = Array.from(e.results)
        .map((r: any) => r[0].transcript)
        .join(' ');
      setInput(transcript);
    };
    rec.onerror = () => setListening(false);
    rec.onend = () => setListening(false);
    recognitionRef.current = rec;
    setListening(true);
    rec.start();
  };

  const speakText = (text: string) => {
    if (!('speechSynthesis' in window)) return;
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(text.slice(0, 1200));
    utter.lang = language === 'ta' ? 'ta-IN' : 'en-US';
    utter.rate = user?.settings?.tts_rate || 1.0;
    window.speechSynthesis.speak(utter);
  };

  const handleApproval = async (approvalId: string, decision: 'approve' | 'reject') => {
    const res = await apiFetch<{ status: string; result_message: string }>(
      `/approvals/${approvalId}/decision`,
      {
        method: 'POST',
        body: JSON.stringify({ decision }),
      }
    );
    setStatusNote(`Action ${res.status}: ${res.result_message}`);
  };

  const cardBg = isDark ? 'border-slate-800 bg-[#0F172A]' : 'border-slate-200 bg-white';

  return (
    <div className="mx-auto flex h-[calc(100vh-7rem)] max-w-7xl gap-4">
      {/* Left Conversation History */}
      <div className={`hidden w-64 shrink-0 flex-col rounded-2xl border p-3 lg:flex ${cardBg}`}>
        <button
          onClick={() => createNewChat()}
          className="mb-3 flex items-center justify-center gap-2 rounded-xl bg-cyan-500 px-3 py-2 text-xs font-semibold text-slate-950 hover:bg-cyan-400"
        >
          <Plus className="h-4 w-4" />
          New Conversation
        </button>

        <div className="flex-1 space-y-1 overflow-y-auto">
          {conversations.length === 0 && (
            <p className="p-2 text-xs text-slate-400">No conversations yet.</p>
          )}
          {conversations.map((c) => (
            <div
              key={c.id}
              className={`group flex items-center justify-between rounded-xl px-3 py-2 text-xs cursor-pointer ${
                activeConv?.id === c.id
                  ? 'bg-cyan-500/15 text-cyan-400 border border-cyan-500/30'
                  : 'hover:bg-slate-800/40'
              }`}
              onClick={() => setActiveConv(c)}
            >
              <span className="truncate">{c.title}</span>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  deleteConv(c.id);
                }}
                className="opacity-0 group-hover:opacity-100 text-rose-400 hover:text-rose-300"
                title="Delete"
              >
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            </div>
          ))}
        </div>
      </div>

      {/* Main Chat Panel */}
      <div className={`flex flex-1 flex-col rounded-2xl border ${cardBg}`}>
        {/* Top Controls */}
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800/70 px-4 py-3">
          <div className="flex items-center gap-2">
            <Bot className="h-5 w-5 text-cyan-400" />
            <span className="text-sm font-semibold">
              {activeConv ? activeConv.title : 'ZENO AI Central Assistant'}
            </span>
          </div>

          <div className="flex flex-wrap items-center gap-2 text-xs">
            <select
              value={language}
              onChange={(e) => setLanguage(e.target.value as typeof language)}
              className="rounded-lg border border-slate-700 bg-slate-900/60 px-2.5 py-1.5"
            >
              <option value="en">English</option>
              <option value="ta">Tamil (தமிழ்)</option>
              <option value="ta-en">Bilingual (TA+EN)</option>
              <option value="auto">Auto</option>
            </select>

            <select
              value={attachedDocId}
              onChange={(e) => setAttachedDocId(e.target.value)}
              className="max-w-[160px] rounded-lg border border-slate-700 bg-slate-900/60 px-2 py-1.5"
            >
              <option value="">No Document Attached</option>
              {docs.map((d) => (
                <option key={d.id} value={d.id}>
                  Doc: {d.filename}
                </option>
              ))}
            </select>

            <select
              value={attachedRecId}
              onChange={(e) => setAttachedRecId(e.target.value)}
              className="max-w-[160px] rounded-lg border border-slate-700 bg-slate-900/60 px-2 py-1.5"
            >
              <option value="">No Recording Attached</option>
              {recordings.map((r) => (
                <option key={r.id} value={r.id}>
                  Rec: {r.title}
                </option>
              ))}
            </select>
          </div>
        </div>

        {/* Messages Feed */}
        <div className="flex-1 space-y-4 overflow-y-auto p-4">
          {messages.length === 0 && (
            <div className="flex h-full flex-col items-center justify-center text-center">
              <div className="mb-3 rounded-2xl bg-cyan-500/10 p-4 text-cyan-400">
                <Bot className="h-8 w-8" />
              </div>
              <h3 className="text-lg font-semibold">Good day, {user?.name}. How can ZENO help?</h3>
              <p className="mt-1 max-w-md text-xs text-slate-400">
                The Manager Agent selects only the specialist agents required for your request.
              </p>
              <div className="mt-5 flex max-w-2xl flex-wrap justify-center gap-2">
                {QUICK_ACTIONS.map((qa) => (
                  <button
                    key={qa}
                    onClick={() => handleSend(qa)}
                    className="rounded-xl border border-slate-700/80 bg-slate-800/40 px-3 py-1.5 text-xs hover:border-cyan-500/50 hover:text-cyan-400"
                  >
                    {qa}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((m) => {
            const isUser = m.role === 'user';
            const meta = m.metadata_json || {};
            return (
              <div key={m.id} className={`flex ${isUser ? 'justify-end' : 'justify-start'}`}>
                <div
                  className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm ${
                    isUser
                      ? 'bg-gradient-to-r from-cyan-500 to-blue-600 text-white'
                      : isDark
                        ? 'border border-slate-800 bg-slate-900/90 text-slate-100'
                        : 'border border-slate-200 bg-slate-100 text-slate-900'
                  }`}
                >
                  {!isUser && meta.selected_agents && meta.selected_agents.length > 0 && (
                    <div className="mb-2 flex flex-wrap gap-1.5">
                      {meta.selected_agents.map((ag) => (
                        <span
                          key={ag}
                          className="rounded-md bg-cyan-500/15 px-2 py-0.5 text-[10px] font-medium text-cyan-400"
                        >
                          {ag}
                        </span>
                      ))}
                    </div>
                  )}

                  <div className="whitespace-pre-wrap leading-relaxed">{m.content}</div>

                  {!isUser && meta.citations && meta.citations.length > 0 && (
                    <div className="mt-3 border-t border-slate-700/60 pt-2 text-[11px] text-slate-400">
                      <p className="font-semibold mb-1">Sources:</p>
                      <div className="flex flex-wrap gap-1.5">
                        {meta.citations.map((c, idx) => (
                          <span
                            key={idx}
                            className="inline-flex items-center gap-1 rounded-md border border-slate-700 px-2 py-0.5"
                          >
                            {c.source_type === 'document' ? (
                              <FileText className="h-3 w-3 text-blue-400" />
                            ) : (
                              <Headphones className="h-3 w-3 text-emerald-400" />
                            )}
                            {c.url ? (
                              <a href={c.url} target="_blank" rel="noreferrer" className="text-cyan-400 underline">
                                {c.title}
                              </a>
                            ) : (
                              <span>{c.reference || c.title}</span>
                            )}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}

                  {!isUser && meta.approval_id && (
                    <div className="mt-3 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-amber-500/30 bg-amber-500/10 p-2.5 text-xs">
                      <span className="flex items-center gap-1.5 text-amber-300">
                        <ShieldAlert className="h-4 w-4" />
                        Approval Required
                      </span>
                      <div className="flex gap-2">
                        <button
                          onClick={() => handleApproval(meta.approval_id!, 'approve')}
                          className="inline-flex items-center gap-1 rounded-lg bg-emerald-500 px-2.5 py-1 font-semibold text-slate-950"
                        >
                          <CheckCircle2 className="h-3.5 w-3.5" /> Approve
                        </button>
                        <button
                          onClick={() => handleApproval(meta.approval_id!, 'reject')}
                          className="inline-flex items-center gap-1 rounded-lg bg-rose-500/20 px-2.5 py-1 text-rose-300"
                        >
                          <XCircle className="h-3.5 w-3.5" /> Reject
                        </button>
                      </div>
                    </div>
                  )}

                  {!isUser && (
                    <div className="mt-2 flex items-center justify-end gap-2">
                      <button
                        onClick={() => speakText(m.content)}
                        className="inline-flex items-center gap-1 text-[11px] text-slate-400 hover:text-cyan-400"
                      >
                        <Volume2 className="h-3.5 w-3.5" /> Speak
                      </button>
                    </div>
                  )}
                </div>
              </div>
            );
          })}

          {sending && (
            <div className="flex items-center gap-2 text-xs text-cyan-400">
              <Bot className="h-4 w-4 animate-pulse" />
              {liveProgress || 'Manager Agent is planning & coordinating specialist agents...'}
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        {/* Input Bar */}
        <div className="border-t border-slate-800/70 p-3">
          {statusNote && (
            <p className="mb-2 text-xs text-amber-400">{statusNote}</p>
          )}
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={toggleMic}
              className={`rounded-xl border p-2.5 transition ${
                listening
                  ? 'border-rose-500 bg-rose-500/20 text-rose-400 animate-pulse'
                  : 'border-slate-700 hover:border-cyan-500/50 text-slate-300'
              }`}
              title="Push-to-talk voice input"
            >
              {listening ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
            </button>

            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault();
                  handleSend();
                }
              }}
              placeholder="Ask ZENO anything in English or Tamil..."
              className="flex-1 rounded-xl border border-slate-700 bg-slate-900/50 px-4 py-2.5 text-sm outline-none focus:border-cyan-400"
            />

            <button
              type="button"
              onClick={() => handleSend()}
              disabled={sending || !input.trim()}
              className="inline-flex items-center gap-1.5 rounded-xl bg-cyan-500 px-4 py-2.5 text-sm font-semibold text-slate-950 hover:bg-cyan-400 disabled:opacity-50"
            >
              <Send className="h-4 w-4" />
              Send
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
