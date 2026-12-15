import React, { useEffect, useState } from 'react';
import { FileText, MessageSquare, Trash2, Upload } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { apiFetch } from '../services/api';
import type { DocumentItem } from '../types';

export function DocumentsPage() {
  const { theme } = useAuth();
  const isDark = theme === 'dark';
  const [docs, setDocs] = useState<DocumentItem[]>([]);
  const [selectedDoc, setSelectedDoc] = useState<DocumentItem | null>(null);
  const [question, setQuestion] = useState('');
  const [answer, setAnswer] = useState<{
    answer: string;
    citations: Array<{ title: string; reference: string }>;
  } | null>(null);
  const [uploading, setUploading] = useState(false);
  const [asking, setAsking] = useState(false);
  const [error, setError] = useState('');

  const loadDocs = async () => {
    const list = await apiFetch<DocumentItem[]>('/documents');
    setDocs(list);
    if (list.length > 0 && !selectedDoc) setSelectedDoc(list[0]);
  };

  useEffect(() => {
    loadDocs().catch(() => {});
  }, []);

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setError('');
    try {
      const form = new FormData();
      form.append('file', file);
      const uploaded = await apiFetch<DocumentItem>('/documents', {
        method: 'POST',
        body: form,
      });
      setDocs((prev) => [uploaded, ...prev]);
      setSelectedDoc(uploaded);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed');
    } finally {
      setUploading(false);
      e.target.value = '';
    }
  };

  const handleDelete = async (id: string) => {
    await apiFetch(`/documents/${id}`, { method: 'DELETE' });
    setDocs((prev) => prev.filter((d) => d.id !== id));
    if (selectedDoc?.id === id) {
      setSelectedDoc(null);
      setAnswer(null);
    }
  };

  const handleAsk = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedDoc || !question.trim()) return;
    setAsking(true);
    setError('');
    try {
      const res = await apiFetch<{
        answer: string;
        citations: Array<{ title: string; reference: string }>;
      }>(`/documents/${selectedDoc.id}/ask`, {
        method: 'POST',
        body: JSON.stringify({ question, language: 'en' }),
      });
      setAnswer(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Q&A failed');
    } finally {
      setAsking(false);
    }
  };

  const cardBg = isDark ? 'border-slate-800 bg-[#0F172A]' : 'border-slate-200 bg-white';

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold">Document Studio (RAG)</h2>
          <p className="text-xs text-slate-400">
            Upload PDF, DOCX, PPTX, XLSX, or TXT files for semantic indexing and page-cited Q&A.
          </p>
        </div>

        <label className="inline-flex cursor-pointer items-center gap-2 rounded-xl bg-cyan-500 px-4 py-2 text-xs font-semibold text-slate-950 hover:bg-cyan-400">
          <Upload className="h-4 w-4" />
          {uploading ? 'Indexing...' : 'Upload Document'}
          <input
            type="file"
            accept=".pdf,.docx,.pptx,.xlsx,.xlsm,.txt,.md,.csv"
            onChange={handleUpload}
            className="hidden"
          />
        </label>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-2 text-xs text-rose-300">
          {error}
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        <div className={`rounded-2xl border p-4 space-y-2 ${cardBg}`}>
          <h3 className="text-sm font-semibold mb-2">My Indexed Files ({docs.length})</h3>
          {docs.length === 0 && (
            <p className="text-xs text-slate-400">No documents uploaded yet.</p>
          )}
          {docs.map((d) => (
            <div
              key={d.id}
              onClick={() => {
                setSelectedDoc(d);
                setAnswer(null);
              }}
              className={`flex items-center justify-between rounded-xl border p-3 cursor-pointer ${
                selectedDoc?.id === d.id
                  ? 'border-cyan-500/50 bg-cyan-500/10'
                  : 'border-slate-800/70 hover:border-slate-700'
              }`}
            >
              <div className="min-w-0">
                <p className="truncate text-sm font-medium">{d.filename}</p>
                <p className="text-[11px] text-slate-400">
                  {d.page_count} pages/slides | {d.status}
                </p>
              </div>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  handleDelete(d.id);
                }}
                className="p-1 text-rose-400 hover:text-rose-300"
              >
                <Trash2 className="h-4 w-4" />
              </button>
            </div>
          ))}
        </div>

        <div className={`lg:col-span-2 rounded-2xl border p-5 space-y-4 ${cardBg}`}>
          {!selectedDoc ? (
            <div className="flex h-64 flex-col items-center justify-center text-slate-400">
              <FileText className="h-8 w-8 mb-2" />
              <p className="text-sm">Select or upload a document to inspect and ask questions.</p>
            </div>
          ) : (
            <>
              <div>
                <h3 className="text-base font-semibold">{selectedDoc.filename}</h3>
                <p className="mt-1 text-xs text-slate-400">
                  Extracted Preview: {selectedDoc.summary_text || 'No preview available.'}
                </p>
              </div>

              <form onSubmit={handleAsk} className="flex gap-2">
                <input
                  type="text"
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                  placeholder="Ask a question grounded in this document..."
                  className="flex-1 rounded-xl border border-slate-700 bg-slate-900/50 px-3.5 py-2 text-sm outline-none focus:border-cyan-400"
                />
                <button
                  type="submit"
                  disabled={asking}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-cyan-500 px-4 py-2 text-xs font-semibold text-slate-950"
                >
                  <MessageSquare className="h-4 w-4" />
                  {asking ? 'Searching...' : 'Ask'}
                </button>
              </form>

              {answer && (
                <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 space-y-3">
                  <div className="whitespace-pre-wrap text-sm leading-relaxed">{answer.answer}</div>
                  {answer.citations.length > 0 && (
                    <div className="border-t border-slate-800 pt-2 text-xs text-cyan-400">
                      Citations: {answer.citations.map((c) => c.reference).join(' | ')}
                    </div>
                  )}
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
