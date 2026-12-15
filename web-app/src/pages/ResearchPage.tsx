import React, { useEffect, useState } from 'react';
import { ExternalLink, Globe, Search } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { apiFetch } from '../services/api';

interface ResearchResult {
  query: string;
  summary: string;
  sources: Array<{ title: string; reference: string; url?: string }>;
  warnings: string[];
}

export function ResearchPage() {
  const { theme } = useAuth();
  const isDark = theme === 'dark';
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<ResearchResult | null>(null);
  const [history, setHistory] = useState<Array<{ id: string; query: string; title: string; url: string; publisher: string }>>([]);

  useEffect(() => {
    apiFetch<typeof history>('/research/history').then(setHistory).catch(() => {});
  }, []);

  const runSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;
    setLoading(true);
    try {
      const res = await apiFetch<ResearchResult>('/research', {
        method: 'POST',
        body: JSON.stringify({ query, language: 'en' }),
      });
      setResult(res);
      apiFetch<typeof history>('/research/history').then(setHistory).catch(() => {});
    } finally {
      setLoading(false);
    }
  };

  const cardBg = isDark ? 'border-slate-800 bg-[#0F172A]' : 'border-slate-200 bg-white';

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <div>
        <h2 className="text-xl font-bold">Research Studio</h2>
        <p className="text-xs text-slate-400">
          Retrieves live free-tier sources (Wikipedia & DuckDuckGo) and synthesizes cited findings.
        </p>
      </div>

      <form onSubmit={runSearch} className={`rounded-2xl border p-4 flex gap-2 ${cardBg}`}>
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Enter a research topic (e.g., Retrieval Augmented Generation in Multi-Agent AI)..."
          className="flex-1 rounded-xl border border-slate-700 bg-slate-900/50 px-3.5 py-2.5 text-sm outline-none focus:border-cyan-400"
        />
        <button
          type="submit"
          disabled={loading}
          className="inline-flex items-center gap-2 rounded-xl bg-cyan-500 px-5 py-2.5 text-xs font-semibold text-slate-950"
        >
          <Search className="h-4 w-4" />
          {loading ? 'Researching...' : 'Research'}
        </button>
      </form>

      {result && (
        <div className={`rounded-2xl border p-6 space-y-4 ${cardBg}`}>
          <h3 className="font-semibold text-base flex items-center gap-2">
            <Globe className="h-4 w-4 text-cyan-400" />
            Findings for "{result.query}"
          </h3>
          <div className="whitespace-pre-wrap text-sm leading-relaxed">{result.summary}</div>

          {result.sources.length > 0 && (
            <div className="border-t border-slate-800 pt-3">
              <p className="text-xs font-semibold text-slate-400 mb-2">Verified Sources:</p>
              <div className="space-y-1.5">
                {result.sources.map((s, i) => (
                  <a
                    key={i}
                    href={s.url}
                    target="_blank"
                    rel="noreferrer"
                    className="flex items-center gap-2 text-xs text-cyan-400 hover:underline"
                  >
                    <ExternalLink className="h-3.5 w-3.5" />
                    {s.title} — {s.reference}
                  </a>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      <div className={`rounded-2xl border p-5 ${cardBg}`}>
        <h3 className="text-sm font-semibold mb-3">Recent Source Archive</h3>
        <div className="space-y-2 max-h-64 overflow-y-auto text-xs">
          {history.length === 0 && <p className="text-slate-400">No research sources saved yet.</p>}
          {history.map((h) => (
            <div key={h.id} className="flex items-center justify-between rounded-xl border border-slate-800/70 p-2.5">
              <div className="min-w-0 pr-3">
                <p className="font-medium truncate">{h.title}</p>
                <p className="text-slate-400 truncate">Query: {h.query}</p>
              </div>
              <a href={h.url} target="_blank" rel="noreferrer" className="text-cyan-400 shrink-0">
                Open
              </a>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
