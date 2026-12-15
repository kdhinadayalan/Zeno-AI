import React, { useEffect, useState } from 'react';
import { Bell, CheckSquare, Plus, Trash2 } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { apiFetch } from '../services/api';
import type { TaskItem } from '../types';

const COLUMNS: Array<{ key: TaskItem['status']; label: string }> = [
  { key: 'todo', label: 'To Do' },
  { key: 'in_progress', label: 'In Progress' },
  { key: 'review', label: 'Review' },
  { key: 'done', label: 'Done' },
];

export function TasksPage() {
  const { theme } = useAuth();
  const isDark = theme === 'dark';
  const [tasks, setTasks] = useState<TaskItem[]>([]);
  const [title, setTitle] = useState('');
  const [priority, setPriority] = useState<TaskItem['priority']>('medium');
  const [dueDate, setDueDate] = useState('');
  const [reminders, setReminders] = useState<Array<{ id: string; title: string; remind_at: string }>>([]);

  const load = async () => {
    const [t, r] = await Promise.all([
      apiFetch<TaskItem[]>('/tasks'),
      apiFetch<typeof reminders>('/reminders'),
    ]);
    setTasks(t);
    setReminders(r);
  };

  useEffect(() => {
    load().catch(() => {});
  }, []);

  const addTask = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim()) return;
    await apiFetch<TaskItem>('/tasks', {
      method: 'POST',
      body: JSON.stringify({
        title,
        priority,
        due_date: dueDate ? new Date(dueDate).toISOString() : null,
      }),
    });
    setTitle('');
    setDueDate('');
    await load();
  };

  const moveTask = async (id: string, status: TaskItem['status']) => {
    await apiFetch(`/tasks/${id}`, {
      method: 'PATCH',
      body: JSON.stringify({ status }),
    });
    setTasks((prev) => prev.map((t) => (t.id === id ? { ...t, status } : t)));
  };

  const deleteTask = async (id: string) => {
    await apiFetch(`/tasks/${id}`, { method: 'DELETE' });
    setTasks((prev) => prev.filter((t) => t.id !== id));
  };

  const cardBg = isDark ? 'border-slate-800 bg-[#0F172A]' : 'border-slate-200 bg-white';

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <div className="flex items-center gap-2">
        <CheckSquare className="h-5 w-5 text-cyan-400" />
        <h2 className="text-xl font-bold">Tasks & Kanban Board</h2>
      </div>

      <form onSubmit={addTask} className={`rounded-2xl border p-4 flex flex-wrap gap-2 ${cardBg}`}>
        <input
          type="text"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="Add a new task..."
          className="flex-1 min-w-[200px] rounded-xl border border-slate-700 bg-slate-900/50 px-3.5 py-2 text-sm"
        />
        <select
          value={priority}
          onChange={(e) => setPriority(e.target.value as TaskItem['priority'])}
          className="rounded-xl border border-slate-700 bg-slate-900/50 px-3 py-2 text-xs"
        >
          <option value="low">Low</option>
          <option value="medium">Medium</option>
          <option value="high">High</option>
          <option value="urgent">Urgent</option>
        </select>
        <input
          type="date"
          value={dueDate}
          onChange={(e) => setDueDate(e.target.value)}
          className="rounded-xl border border-slate-700 bg-slate-900/50 px-3 py-2 text-xs"
        />
        <button
          type="submit"
          className="inline-flex items-center gap-1.5 rounded-xl bg-cyan-500 px-4 py-2 text-xs font-semibold text-slate-950"
        >
          <Plus className="h-4 w-4" /> Add Task
        </button>
      </form>

      <div className="grid gap-4 md:grid-cols-4">
        {COLUMNS.map((col) => {
          const colTasks = tasks.filter((t) => t.status === col.key);
          return (
            <div key={col.key} className={`rounded-2xl border p-4 space-y-3 ${cardBg}`}>
              <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wider text-slate-400">
                <span>{col.label}</span>
                <span className="rounded-full bg-slate-800 px-2 py-0.5 text-slate-300">
                  {colTasks.length}
                </span>
              </div>

              {colTasks.length === 0 && (
                <p className="text-xs text-slate-500 py-4 text-center">No tasks</p>
              )}

              {colTasks.map((t) => (
                <div key={t.id} className="rounded-xl border border-slate-800 bg-slate-900/50 p-3 space-y-2">
                  <div className="flex items-start justify-between gap-2">
                    <p className="text-sm font-medium">{t.title}</p>
                    <button onClick={() => deleteTask(t.id)} className="text-rose-400">
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                  <div className="flex items-center justify-between text-[11px] text-slate-400">
                    <span className="uppercase">{t.priority}</span>
                    {t.due_date && <span>Due: {new Date(t.due_date).toLocaleDateString()}</span>}
                  </div>
                  <select
                    value={t.status}
                    onChange={(e) => moveTask(t.id, e.target.value as TaskItem['status'])}
                    className="w-full rounded-lg border border-slate-700 bg-slate-950 px-2 py-1 text-[11px]"
                  >
                    {COLUMNS.map((c) => (
                      <option key={c.key} value={c.key}>
                        Move to: {c.label}
                      </option>
                    ))}
                  </select>
                </div>
              ))}
            </div>
          );
        })}
      </div>

      {reminders.length > 0 && (
        <div className={`rounded-2xl border p-4 ${cardBg}`}>
          <h3 className="text-sm font-semibold flex items-center gap-2 mb-2">
            <Bell className="h-4 w-4 text-amber-400" /> Scheduled Reminders
          </h3>
          <div className="space-y-1 text-xs">
            {reminders.map((r) => (
              <div key={r.id} className="flex justify-between rounded-lg border border-slate-800 p-2">
                <span>{r.title}</span>
                <span className="text-slate-400">{new Date(r.remind_at).toLocaleString()}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
