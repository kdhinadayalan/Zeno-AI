import React, { useEffect, useState } from 'react';
import { Briefcase, DollarSign, Plus, Upload, Users, Volume2 } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { apiFetch } from '../services/api';
import { speakFemaleVoice } from '../services/voice';

interface DashboardData {
  projects_count: number;
  total_tasks: number;
  completed_tasks: number;
  task_completion_rate: number;
  overdue_count: number;
  finance: {
    total_income: number;
    total_expense: number;
    net_cash_movement: number;
    available_cash: number | null;
    avg_monthly_burn: number;
    runway_months: number | null;
  };
  disclaimer: string;
}

interface HRRecordItem {
  id: string;
  employee_name: string;
  department: string;
  record_type: string;
  status: string;
  notes?: string | null;
}

export function BusinessPage() {
  const { user, theme } = useAuth();
  const isDark = theme === 'dark';
  const [dash, setDash] = useState<DashboardData | null>(null);
  const [records, setRecords] = useState<Array<{ id: string; record_type: string; category: string; amount: number; currency: string; description?: string }>>([]);
  const [orgs, setOrgs] = useState<Array<{ id: string; name: string; my_role: string }>>([]);
  const [hrRecords, setHrRecords] = useState<HRRecordItem[]>([]);
  const [briefingText, setBriefingText] = useState('');

  const [recType, setRecType] = useState<'income' | 'expense' | 'cash_balance'>('expense');
  const [category, setCategory] = useState('');
  const [amount, setAmount] = useState('');
  const [importMsg, setImportMsg] = useState('');
  const [orgName, setOrgName] = useState('');

  const [empName, setEmpName] = useState('');
  const [dept, setDept] = useState('Engineering');
  const [hrType, setHrType] = useState<'onboarding' | 'leave' | 'review' | 'attendance'>('onboarding');

  const load = async () => {
    const [d, f, o, hr] = await Promise.all([
      apiFetch<DashboardData>('/business/dashboard'),
      apiFetch<typeof records>('/finance/records'),
      apiFetch<typeof orgs>('/organizations'),
      apiFetch<HRRecordItem[]>('/hr/records'),
    ]);
    setDash(d);
    setRecords(f);
    setOrgs(o);
    setHrRecords(hr);
  };

  useEffect(() => {
    load().catch(() => {});
  }, []);

  const addFinance = async (e: React.FormEvent) => {
    e.preventDefault();
    const num = parseFloat(amount);
    if (!category.trim() || isNaN(num) || num <= 0) return;
    await apiFetch('/finance/records', {
      method: 'POST',
      body: JSON.stringify({ record_type: recType, category, amount: num, currency: 'INR' }),
    });
    setCategory('');
    setAmount('');
    await load();
  };

  const handleImportSheet = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const form = new FormData();
    form.append('file', file);
    try {
      const res = await apiFetch<{ imported_rows: number }>('/finance/import', {
        method: 'POST',
        body: form,
      });
      setImportMsg(`Imported ${res.imported_rows} financial entries.`);
      await load();
    } catch (err) {
      setImportMsg(err instanceof Error ? err.message : 'Import failed');
    } finally {
      e.target.value = '';
    }
  };

  const addHrRecord = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!empName.trim()) return;
    await apiFetch('/hr/records', {
      method: 'POST',
      body: JSON.stringify({ employee_name: empName, department: dept, record_type: hrType, status: 'active' }),
    });
    setEmpName('');
    await load();
  };

  const createOrg = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!orgName.trim()) return;
    await apiFetch('/organizations', {
      method: 'POST',
      body: JSON.stringify({ name: orgName }),
    });
    setOrgName('');
    await load();
  };

  const playBriefing = async () => {
    const res = await apiFetch<{ spoken_text: string }>('/business/briefing');
    setBriefingText(res.spoken_text);
    await speakFemaleVoice(res.spoken_text, user?.settings?.preferred_language || 'en', user?.settings?.tts_rate || 1.0);
  };

  const cardBg = isDark ? 'border-slate-800 bg-[#0F172A]' : 'border-slate-200 bg-white';

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <Briefcase className="h-5 w-5 text-cyan-400" />
          <h2 className="text-xl font-bold">Executive Business, HR &amp; Finance</h2>
        </div>

        <button
          onClick={playBriefing}
          className="inline-flex items-center gap-2 rounded-xl bg-cyan-500 px-4 py-2 text-xs font-semibold text-slate-950 hover:bg-cyan-400"
        >
          <Volume2 className="h-4 w-4" />
          Play 60s Female CEO Briefing
        </button>
      </div>

      {briefingText && (
        <div className={`rounded-2xl border border-cyan-500/30 p-4 text-xs ${cardBg}`}>
          <p className="font-semibold text-cyan-400 mb-1">Spoken Executive Briefing:</p>
          <p>{briefingText}</p>
        </div>
      )}

      {dash && (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className={`rounded-2xl border p-4 ${cardBg}`}>
              <p className="text-xs text-slate-400">Task Completion</p>
              <p className="mt-1 text-2xl font-bold text-cyan-400">{dash.task_completion_rate}%</p>
              <p className="text-[11px] text-slate-400">
                {dash.completed_tasks}/{dash.total_tasks} completed | {dash.overdue_count} overdue
              </p>
            </div>
            <div className={`rounded-2xl border p-4 ${cardBg}`}>
              <p className="text-xs text-slate-400">Total Income</p>
              <p className="mt-1 text-2xl font-bold text-emerald-400">₹{dash.finance.total_income.toLocaleString()}</p>
            </div>
            <div className={`rounded-2xl border p-4 ${cardBg}`}>
              <p className="text-xs text-slate-400">Total Expense</p>
              <p className="mt-1 text-2xl font-bold text-rose-400">₹{dash.finance.total_expense.toLocaleString()}</p>
            </div>
            <div className={`rounded-2xl border p-4 ${cardBg}`}>
              <p className="text-xs text-slate-400">Estimated Runway</p>
              <p className="mt-1 text-2xl font-bold">
                {dash.finance.runway_months !== null ? `${dash.finance.runway_months} mo` : 'N/A'}
              </p>
              <p className="text-[11px] text-slate-400">
                Net Cash: ₹{dash.finance.net_cash_movement.toLocaleString()}
              </p>
            </div>
          </div>
          <p className="text-[11px] text-slate-400">{dash.disclaimer}</p>
        </>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        <div className={`rounded-2xl border p-5 space-y-4 ${cardBg}`}>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-sm font-semibold flex items-center gap-2">
              <DollarSign className="h-4 w-4 text-emerald-400" /> Financial Ledger &amp; Excel Import
            </h3>
            <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-slate-700 px-3 py-1 text-[11px] hover:border-cyan-400">
              <Upload className="h-3.5 w-3.5 text-cyan-400" />
              Import .XLSX / .CSV
              <input type="file" accept=".xlsx,.xlsm,.csv" onChange={handleImportSheet} className="hidden" />
            </label>
          </div>
          {importMsg && <p className="text-xs text-emerald-400">{importMsg}</p>}

          <form onSubmit={addFinance} className="grid gap-2 sm:grid-cols-3">
            <select
              value={recType}
              onChange={(e) => setRecType(e.target.value as typeof recType)}
              className="rounded-xl border border-slate-700 bg-slate-900/50 px-3 py-2 text-xs"
            >
              <option value="income">Income</option>
              <option value="expense">Expense</option>
              <option value="cash_balance">Cash Balance</option>
            </select>
            <input
              type="text"
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              placeholder="Category (e.g. Cloud)"
              className="rounded-xl border border-slate-700 bg-slate-900/50 px-3 py-2 text-xs"
            />
            <input
              type="number"
              step="0.01"
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
              placeholder="Amount"
              className="rounded-xl border border-slate-700 bg-slate-900/50 px-3 py-2 text-xs"
            />
            <button
              type="submit"
              className="sm:col-span-3 inline-flex items-center justify-center gap-1.5 rounded-xl bg-cyan-500 py-2 text-xs font-semibold text-slate-950"
            >
              <Plus className="h-4 w-4" /> Record Entry
            </button>
          </form>

          <div className="max-h-56 space-y-1.5 overflow-y-auto text-xs">
            {records.map((r) => (
              <div key={r.id} className="flex justify-between rounded-xl border border-slate-800 p-2.5">
                <span className="capitalize">
                  [{r.record_type}] {r.category}
                </span>
                <span className="font-semibold">
                  {r.currency} {r.amount.toLocaleString()}
                </span>
              </div>
            ))}
          </div>
        </div>

        <div className={`rounded-2xl border p-5 space-y-4 ${cardBg}`}>
          <h3 className="text-sm font-semibold flex items-center gap-2">
            <Users className="h-4 w-4 text-cyan-400" /> HR &amp; Team Operations
          </h3>
          <form onSubmit={addHrRecord} className="grid gap-2 sm:grid-cols-3">
            <input
              type="text"
              value={empName}
              onChange={(e) => setEmpName(e.target.value)}
              placeholder="Employee name..."
              className="rounded-xl border border-slate-700 bg-slate-900/50 px-3 py-2 text-xs"
            />
            <input
              type="text"
              value={dept}
              onChange={(e) => setDept(e.target.value)}
              placeholder="Department"
              className="rounded-xl border border-slate-700 bg-slate-900/50 px-3 py-2 text-xs"
            />
            <select
              value={hrType}
              onChange={(e) => setHrType(e.target.value as typeof hrType)}
              className="rounded-xl border border-slate-700 bg-slate-900/50 px-3 py-2 text-xs"
            >
              <option value="onboarding">Onboarding</option>
              <option value="leave">Leave</option>
              <option value="review">Review</option>
              <option value="attendance">Attendance</option>
            </select>
            <button
              type="submit"
              className="sm:col-span-3 inline-flex items-center justify-center gap-1.5 rounded-xl bg-cyan-500 py-2 text-xs font-semibold text-slate-950"
            >
              <Plus className="h-4 w-4" /> Add HR Record
            </button>
          </form>

          <div className="max-h-36 space-y-1.5 overflow-y-auto text-xs">
            {hrRecords.length === 0 && <p className="text-slate-400">No HR records yet.</p>}
            {hrRecords.map((h) => (
              <div key={h.id} className="flex justify-between rounded-xl border border-slate-800 p-2.5">
                <span>{h.employee_name} ({h.department})</span>
                <span className="text-cyan-400 uppercase">{h.record_type}: {h.status}</span>
              </div>
            ))}
          </div>

          <div className="border-t border-slate-800 pt-3 space-y-2">
            <h4 className="text-xs font-semibold text-slate-400">Organizations &amp; RBAC</h4>
            <form onSubmit={createOrg} className="flex gap-2">
              <input
                type="text"
                value={orgName}
                onChange={(e) => setOrgName(e.target.value)}
                placeholder="Create organization workspace..."
                className="flex-1 rounded-xl border border-slate-700 bg-slate-900/50 px-3 py-2 text-xs"
              />
              <button
                type="submit"
                className="rounded-xl bg-cyan-500 px-4 py-2 text-xs font-semibold text-slate-950"
              >
                Create
              </button>
            </form>
            <div className="space-y-1.5 text-xs">
              {orgs.map((o) => (
                <div key={o.id} className="flex items-center justify-between rounded-xl border border-slate-800 p-2.5">
                  <span className="font-medium">{o.name}</span>
                  <span className="rounded-md bg-cyan-500/15 px-2 py-0.5 text-cyan-400">{o.my_role}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
