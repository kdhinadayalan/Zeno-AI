import React, { createContext, useContext, useEffect, useState } from 'react';
import { apiFetch, clearTokens, getTokens, setTokens } from '../services/api';
import type { User, UserSettings } from '../types';

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  theme: 'dark' | 'light';
  toggleTheme: () => Promise<void>;
  login: (email: string, password: string) => Promise<void>;
  register: (name: string, email: string, password: string) => Promise<void>;
  logout: () => void;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [theme, setTheme] = useState<'dark' | 'light'>('dark');

  const applyTheme = (mode: 'dark' | 'light') => {
    setTheme(mode);
    const root = document.documentElement;
    if (mode === 'dark') {
      root.classList.add('dark');
    } else {
      root.classList.remove('dark');
    }
  };

  const refreshUser = async () => {
    const { access } = getTokens();
    if (!access) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const me = await apiFetch<User>('/me');
      setUser(me);
      if (me.settings?.theme === 'light' || me.settings?.theme === 'dark') {
        applyTheme(me.settings.theme);
      }
    } catch {
      clearTokens();
      setUser(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    refreshUser();
  }, []);

  const login = async (email: string, password: string) => {
    const tokens = await apiFetch<{ access_token: string; refresh_token: string }>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    });
    setTokens(tokens.access_token, tokens.refresh_token);
    await refreshUser();
  };

  const register = async (name: string, email: string, password: string) => {
    const tokens = await apiFetch<{ access_token: string; refresh_token: string }>('/auth/register', {
      method: 'POST',
      body: JSON.stringify({ name, email, password }),
    });
    setTokens(tokens.access_token, tokens.refresh_token);
    await refreshUser();
  };

  const logout = () => {
    const { refresh } = getTokens();
    if (refresh) {
      apiFetch('/auth/logout', {
        method: 'POST',
        body: JSON.stringify({ refresh_token: refresh }),
      }).catch(() => {});
    }
    clearTokens();
    setUser(null);
  };

  const toggleTheme = async () => {
    const next = theme === 'dark' ? 'light' : 'dark';
    applyTheme(next);
    if (user) {
      try {
        await apiFetch<UserSettings>('/settings', {
          method: 'PATCH',
          body: JSON.stringify({ theme: next }),
        });
      } catch {
        // local toggle already applied
      }
    }
  };

  return (
    <AuthContext.Provider
      value={{ user, loading, theme, toggleTheme, login, register, logout, refreshUser }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
