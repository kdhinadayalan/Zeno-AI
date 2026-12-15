import React, { useState } from 'react';
import { NavLink, Outlet } from 'react-router-dom';
import {
  Activity,
  Bot,
  Briefcase,
  CheckSquare,
  FileText,
  Globe,
  Headphones,
  Home,
  LogOut,
  Menu,
  Moon,
  Presentation,
  Settings,
  Sun,
  X,
} from 'lucide-react';
import { useAuth } from '../../hooks/useAuth';

const NAV_ITEMS = [
  { to: '/', label: 'Home', icon: Home, end: true },
  { to: '/assistant', label: 'AI Assistant', icon: Bot },
  { to: '/listen', label: 'Listen & Explain', icon: Headphones },
  { to: '/research', label: 'Research', icon: Globe },
  { to: '/documents', label: 'Documents', icon: FileText },
  { to: '/presentations', label: 'Presentations', icon: Presentation },
  { to: '/tasks', label: 'Tasks', icon: CheckSquare },
  { to: '/business', label: 'Business', icon: Briefcase },
  { to: '/activity', label: 'Agent Activity', icon: Activity },
  { to: '/settings', label: 'Settings', icon: Settings },
];

export function AppShell() {
  const { user, theme, toggleTheme, logout } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);

  const isDark = theme === 'dark';

  const navContent = (
    <div className="flex h-full flex-col justify-between p-4">
      <div>
        <div className="mb-6 flex items-center gap-3 px-2">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-cyan-400 to-blue-600 text-white shadow-md shadow-cyan-500/20">
            <span className="text-sm font-bold tracking-wider">Z</span>
          </div>
          <div>
            <h1 className="text-base font-bold tracking-tight">ZENO AI</h1>
            <p className={`text-[11px] ${isDark ? 'text-slate-400' : 'text-slate-500'}`}>
              Multi-Agent Executive
            </p>
          </div>
        </div>

        <nav className="space-y-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                onClick={() => setMobileOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-cyan-500/15 text-cyan-400 border border-cyan-500/30'
                      : isDark
                        ? 'text-slate-300 hover:bg-slate-800/70 hover:text-white'
                        : 'text-slate-600 hover:bg-slate-200/70 hover:text-slate-900'
                  }`
                }
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>
      </div>

      <div className={`border-t pt-4 ${isDark ? 'border-slate-800' : 'border-slate-200'}`}>
        <div className="mb-3 px-2">
          <p className="truncate text-sm font-medium">{user?.name}</p>
          <p className={`truncate text-xs ${isDark ? 'text-slate-400' : 'text-slate-500'}`}>
            {user?.email}
          </p>
        </div>
        <button
          onClick={logout}
          className={`flex w-full items-center gap-2 rounded-xl px-3 py-2 text-sm font-medium transition-colors ${
            isDark
              ? 'text-rose-400 hover:bg-rose-500/10'
              : 'text-rose-600 hover:bg-rose-50'
          }`}
        >
          <LogOut className="h-4 w-4" />
          Sign out
        </button>
      </div>
    </div>
  );

  return (
    <div
      className={`min-h-screen flex ${
        isDark ? 'bg-[#0B1220] text-slate-100' : 'bg-slate-50 text-slate-900'
      }`}
    >
      {/* Desktop Sidebar */}
      <aside
        className={`hidden w-64 shrink-0 border-r md:block ${
          isDark ? 'border-slate-800/80 bg-[#0F172A]' : 'border-slate-200 bg-white'
        }`}
      >
        {navContent}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex md:hidden">
          <div className="fixed inset-0 bg-black/60" onClick={() => setMobileOpen(false)} />
          <aside
            className={`relative z-10 w-64 ${
              isDark ? 'bg-[#0F172A] text-slate-100' : 'bg-white text-slate-900'
            }`}
          >
            <button
              onClick={() => setMobileOpen(false)}
              className="absolute right-3 top-4 rounded-lg p-1.5 text-slate-400 hover:text-white"
            >
              <X className="h-5 w-5" />
            </button>
            {navContent}
          </aside>
        </div>
      )}

      {/* Main Content */}
      <div className="flex flex-1 flex-col min-w-0">
        <header
          className={`flex h-14 items-center justify-between border-b px-4 md:px-6 ${
            isDark
              ? 'border-slate-800/80 bg-[#0F172A]/80 backdrop-blur'
              : 'border-slate-200 bg-white/90 backdrop-blur'
          }`}
        >
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              className="rounded-lg p-1.5 md:hidden hover:bg-slate-800/40"
              aria-label="Open navigation"
            >
              <Menu className="h-5 w-5" />
            </button>
            <span className={`text-xs font-medium px-2.5 py-1 rounded-full ${isDark ? 'bg-cyan-500/10 text-cyan-400 border border-cyan-500/20' : 'bg-cyan-50 text-cyan-700 border border-cyan-200'}`}>
              EN / தமிழ் Ready
            </span>
          </div>

          <button
            onClick={toggleTheme}
            className={`flex items-center gap-2 rounded-xl border px-3 py-1.5 text-xs font-medium transition ${
              isDark
                ? 'border-slate-700 bg-slate-800/70 text-slate-200 hover:border-cyan-500/50'
                : 'border-slate-200 bg-slate-100 text-slate-700 hover:border-cyan-500'
            }`}
          >
            {isDark ? <Sun className="h-3.5 w-3.5 text-amber-400" /> : <Moon className="h-3.5 w-3.5 text-slate-700" />}
            {isDark ? 'Light Mode' : 'Dark Navy'}
          </button>
        </header>

        <main className="flex-1 overflow-y-auto p-4 md:p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
