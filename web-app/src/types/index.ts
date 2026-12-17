export interface UserSettings {
  preferred_language: 'en' | 'ta' | 'ta-en' | 'auto';
  theme: 'dark' | 'light';
  voice_enabled: boolean;
  tts_rate: number;
  default_explain_mode: string;
  confidential_mode?: boolean;
  monthly_token_limit?: number;
  monthly_tts_char_limit?: number;
  alert_threshold_pct?: number;
}

export interface User {
  id: string;
  name: string;
  email: string;
  is_active: boolean;
  created_at: string;
  settings?: UserSettings | null;
}

export interface Conversation {
  id: string;
  title: string;
  mode: string;
  organization_id?: string | null;
  created_at: string;
  updated_at: string;
}

export interface MessageCitation {
  source_type: string;
  title: string;
  reference?: string;
  url?: string;
}

export interface AgentTraceStep {
  agent_name: string;
  task_type: string;
  status: string;
  duration_ms: number;
  summary?: string;
}

export interface Message {
  id: string;
  conversation_id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  metadata_json?: {
    execution_id?: string;
    intent?: string;
    selected_agents?: string[];
    citations?: MessageCitation[];
    approval_id?: string;
    provider?: string;
    model?: string;
    used_fallback?: boolean;
  } | null;
  created_at: string;
}

export interface DocumentItem {
  id: string;
  filename: string;
  mime_type: string;
  size_bytes: number;
  status: string;
  page_count: number;
  summary_text?: string | null;
  created_at: string;
}

export interface TaskItem {
  id: string;
  project_id?: string | null;
  title: string;
  description?: string | null;
  status: 'todo' | 'in_progress' | 'review' | 'done';
  priority: 'low' | 'medium' | 'high' | 'urgent';
  due_date?: string | null;
  created_at: string;
}

export interface ProjectItem {
  id: string;
  name: string;
  description?: string | null;
  status: string;
  deadline?: string | null;
  created_at: string;
}

export interface RecordingItem {
  id: string;
  title: string;
  category: string;
  source_type: string;
  language_mode: string;
  duration_seconds: number;
  status: string;
  consent_confirmed: boolean;
  has_audio?: boolean;
  recorded_at: string;
  created_at: string;
}

export interface TranscriptSegment {
  id: string;
  segment_index: number;
  start_seconds: number;
  end_seconds: number;
  speaker_label: string;
  text: string;
  confidence: number;
  is_uncertain: boolean;
}

export interface TranscriptOut {
  id: string;
  recording_id: string;
  full_text: string;
  language_detected: string;
  provider: string;
  word_count: number;
  has_uncertain_segments: boolean;
  segments: TranscriptSegment[];
}

export interface MeetingSummaryOut {
  id: string;
  recording_id: string;
  title: string;
  main_topic: string;
  overview: string;
  discussion_points_json: string[];
  key_explanations_json: string[];
  decisions_json: string[];
  qa_pairs_json: Array<{ question: string; answer: string }>;
  conclusion: string;
  simple_explanations_json: Record<string, string>;
  study_notes_json: Record<string, unknown>;
  meeting_intel_json: Record<string, unknown>;
}

export interface ActionItemOut {
  id: string;
  recording_id: string;
  description: string;
  assigned_to?: string | null;
  due_date_text?: string | null;
  status: string;
  linked_task_id?: string | null;
}

export interface GeneratedDocOut {
  id: string;
  recording_id?: string | null;
  doc_kind: string;
  title: string;
  format: string;
  content_markdown: string;
  created_at: string;
}

export interface ApprovalItem {
  id: string;
  action_type: string;
  summary: string;
  payload_json: Record<string, unknown>;
  status: 'pending' | 'approved' | 'rejected' | 'executed';
  result_message?: string | null;
  created_at: string;
}

export interface AuditLogItem {
  id: string;
  action: string;
  target_type: string;
  target_id?: string | null;
  details_json?: Record<string, unknown> | null;
  created_at: string;
}

export interface ApiUsageItem {
  id: string;
  provider: string;
  model: string;
  input_tokens: number;
  output_tokens: number;
  estimated_cost_usd: number;
  created_at: string;
}
