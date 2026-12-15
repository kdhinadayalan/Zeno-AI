import React, { useEffect, useState } from 'react';
import { Briefcase, DollarSign, Plus, Users } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { apiFetch } from '../services/api';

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

export function BusinessPage() {
  const { theme } = useAuth();
  const isDark = theme === 'dark';
  const [dash, setDash] = useState<DashboardData | null>(null);
  const [records, setRecords] = useState<Array<{ id: string; record_type: string; category: string; amount: number; currency: string; description?: string }>>([]);
  const [orgs, setOrgs] = useState<Array<{ id: string; name: string; my_role: string }>>([]);

  const [recType, setRecType] = useState<'income' | 'expense' | 'cash_balance'>('expense');
  const [category, setCategory] = useState('');
  const [amount, setAmount] = useState('');
  const [orgName, setOrgName] = useState('');

  const load = async () => {
    const [d, f, o] = await Promise.all([
      apiFetch<DashboardData>('/business/dashboard'),
      apiFetch<typeof records>('/finance/records'),
      apiFetch<typeof orgs>('/organizations'),
    ]);
    setDash(d);
    setRecords(f);
    setOrgs(o);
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

  const cardBg = isDark ? 'border-slate-800 bg-[#0F172A]' : 'border-slate-200 bg-white';

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex items-center gap-2">
        <Briefcase className="h-5 w-5 text-cyan-400" />
        <h2 className="text-xl font-bold">Business & Deterministic Finance</h2>
      </div>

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
          <h3 className="text-sm font-semibold flex items-center gap-2">
            <DollarSign className="h-4 w-4 text-emerald-400" /> Add Financial Ledger Entry
          </h3>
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
            <Users className="h-4 w-4 text-cyan-400" /> Organizations & Role-Based Access
          </h3>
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

          <div className="space-y-2 text-xs">
            {orgs.length === 0 && <p className="text-slate-400">No organizations created yet.</p>}
            {orgs.map((o) => (
              <div key={o.id} className="flex items-center justify-between rounded-xl border border-slate-800 p-3">
                <span className="font-medium">{o.name}</span>
                <span className="rounded-md bg-cyan-500/15 px-2 py-0.5 text-cyan-400">{o.my_role}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
