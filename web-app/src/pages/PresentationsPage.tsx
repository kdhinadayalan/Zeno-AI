import React, { useEffect, useState } from 'react';
import { Download, Presentation } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { apiDownload, apiFetch } from '../services/api';
import type { DocumentItem } from '../types';

interface SlideItem {
  title: string;
  bullets: string[];
  speaker_notes?: string;
}

export function PresentationsPage() {
  const { theme } = useAuth();
  const isDark = theme === 'dark';
  const [topic, setTopic] = useState('');
  const [slideCount, setSlideCount] = useState(6);
  const [docId, setDocId] = useState('');
  const [docs, setDocs] = useState<DocumentItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [generated, setGenerated] = useState<{
    generated_id: string;
    title: string;
    slides: SlideItem[];
  } | null>(null);
  const [history, setHistory] = useState<Array<{ id: string; title: string; created_at: string }>>([]);

  useEffect(() => {
    apiFetch<DocumentItem[]>('/documents').then(setDocs).catch(() => {});
    apiFetch<typeof history>('/presentations').then(setHistory).catch(() => {});
  }, []);

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!topic.trim()) return;
    setLoading(true);
    try {
      const res = await apiFetch<NonNullable<typeof generated>>('/presentations/generate', {
        method: 'POST',
        body: JSON.stringify({
          topic,
          slide_count: slideCount,
          document_id: docId || null,
          language: 'en',
        }),
      });
      setGenerated(res);
      apiFetch<typeof history>('/presentations').then(setHistory).catch(() => {});
    } finally {
      setLoading(false);
    }
  };

  const cardBg = isDark ? 'border-slate-800 bg-[#0F172A]' : 'border-slate-200 bg-white';

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <div>
        <h2 className="text-xl font-bold">Presentation Studio</h2>
        <p className="text-xs text-slate-400">
          Generate structured slide outlines, speaker notes, and downloadable PowerPoint (.pptx) decks.
        </p>
      </div>

      <form onSubmit={handleGenerate} className={`rounded-2xl border p-5 space-y-4 ${cardBg}`}>
        <div className="grid gap-3 md:grid-cols-3">
          <input
            type="text"
            value={topic}
            onChange={(e) => setTopic(e.target.value)}
            placeholder="Presentation topic..."
            className="md:col-span-2 rounded-xl border border-slate-700 bg-slate-900/50 px-3.5 py-2.5 text-sm outline-none focus:border-cyan-400"
          />
          <select
            value={slideCount}
            onChange={(e) => setSlideCount(Number(e.target.value))}
            className="rounded-xl border border-slate-700 bg-slate-900/50 px-3 py-2.5 text-sm"
          >
            {[4, 5, 6, 8, 10].map((n) => (
              <option key={n} value={n}>
                {n} Slides
              </option>
            ))}
          </select>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3">
          <select
            value={docId}
            onChange={(e) => setDocId(e.target.value)}
            className="rounded-xl border border-slate-700 bg-slate-900/50 px-3 py-2 text-xs"
          >
            <option value="">Optional: Ground in an uploaded document</option>
            {docs.map((d) => (
              <option key={d.id} value={d.id}>
                {d.filename}
              </option>
            ))}
          </select>

          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-xl bg-cyan-500 px-5 py-2.5 text-xs font-semibold text-slate-950"
          >
            <Presentation className="h-4 w-4" />
            {loading ? 'Building Deck...' : 'Generate PPTX'}
          </button>
        </div>
      </form>

      {generated && (
        <div className={`rounded-2xl border p-5 space-y-4 ${cardBg}`}>
          <div className="flex items-center justify-between">
            <h3 className="font-semibold">{generated.title}</h3>
            <button
              onClick={() => apiDownload(`/presentations/download/${generated.generated_id}`, `${generated.title}.pptx`)}
              className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-500 px-3.5 py-2 text-xs font-semibold text-slate-950"
            >
              <Download className="h-4 w-4" />
              Download .PPTX
            </button>
          </div>

          <div className="grid gap-3 md:grid-cols-2">
            {generated.slides.map((s, idx) => (
              <div key={idx} className="rounded-xl border border-slate-800 bg-slate-900/50 p-4">
                <p className="text-xs font-semibold text-cyan-400">Slide {idx + 1}: {s.title}</p>
                <ul className="mt-2 list-disc pl-4 text-xs space-y-1">
                  {s.bullets.map((b, bi) => (
                    <li key={bi}>{b}</li>
                  ))}
                </ul>
                {s.speaker_notes && (
                  <p className="mt-2 border-t border-slate-800 pt-2 text-[11px] text-slate-400">
                    Notes: {s.speaker_notes}
                  </p>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      <div className={`rounded-2xl border p-5 ${cardBg}`}>
        <h3 className="text-sm font-semibold mb-3">Saved Presentations</h3>
        <div className="space-y-2 text-xs">
          {history.length === 0 && <p className="text-slate-400">No decks generated yet.</p>}
          {history.map((h) => (
            <div key={h.id} className="flex items-center justify-between rounded-xl border border-slate-800/70 p-3">
              <span className="font-medium">{h.title}</span>
              <button
                onClick={() => apiDownload(`/presentations/download/${h.id}`, `${h.title}.pptx`)}
                className="text-cyan-400 hover:underline"
              >
                Download PPTX
              </button>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
