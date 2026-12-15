import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AppShell } from './components/layout/AppShell';
import { AuthProvider, useAuth } from './hooks/useAuth';
import { AgentActivityPage } from './pages/AgentActivityPage';
import { AssistantPage } from './pages/AssistantPage';
import { BusinessPage } from './pages/BusinessPage';
import { DocumentsPage } from './pages/DocumentsPage';
import { HomePage } from './pages/HomePage';
import { ListenExplainPage } from './pages/ListenExplainPage';
import { LoginPage } from './pages/LoginPage';
import { PresentationsPage } from './pages/PresentationsPage';
import { ResearchPage } from './pages/ResearchPage';
import { SettingsPage } from './pages/SettingsPage';
import { TasksPage } from './pages/TasksPage';

function AppRoutes() {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#0B1220] text-cyan-400 text-sm">
        Initializing ZENO AI Workspace...
      </div>
    );
  }

  if (!user) {
    return <LoginPage />;
  }

  return (
    <Routes>
      <Route element={<AppShell />}>
        <Route path="/" element={<HomePage />} />
        <Route path="/assistant" element={<AssistantPage />} />
        <Route path="/listen" element={<ListenExplainPage />} />
        <Route path="/research" element={<ResearchPage />} />
        <Route path="/documents" element={<DocumentsPage />} />
        <Route path="/presentations" element={<PresentationsPage />} />
        <Route path="/tasks" element={<TasksPage />} />
        <Route path="/business" element={<BusinessPage />} />
        <Route path="/activity" element={<AgentActivityPage />} />
        <Route path="/settings" element={<SettingsPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}

export function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;
