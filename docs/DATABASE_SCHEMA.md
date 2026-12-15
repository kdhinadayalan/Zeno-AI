# ZENO AI — Database Schema Specification

PostgreSQL (with `pgvector`) is the primary production database; SQLite is supported via SQLAlchemy's dialect abstraction for zero-setup local execution on limited hardware. All primary keys use UUIDs (`CHAR(36)` / PostgreSQL `UUID`), with `created_at` and `updated_at` timestamps and ownership indexes.

## Entity List (24 Core Tables)

| # | Table | Key Columns | Purpose |
|---|---|---|---|
| 1 | `users` | `id (PK)`, `name`, `email (UQ)`, `password_hash`, `is_active`, `created_at`, `updated_at` | User accounts |
| 2 | `user_settings` | `id (PK)`, `user_id (FK, UQ)`, `preferred_language`, `theme`, `voice_enabled`, `tts_rate`, `default_explain_mode` | User preferences (EN/TA/theme/voice) |
| 3 | `organizations` | `id (PK)`, `name`, `slug (UQ)`, `owner_user_id (FK)`, `created_at` | Business/team workspaces |
| 4 | `memberships` | `id (PK)`, `user_id (FK)`, `organization_id (FK)`, `role (OWNER/ADMIN/MANAGER/EMPLOYEE/VIEWER)` | Organization RBAC |
| 5 | `conversations` | `id (PK)`, `user_id (FK)`, `organization_id (FK, NULL)`, `title`, `mode`, `created_at`, `updated_at` | Chat sessions synced across Web & Android |
| 6 | `messages` | `id (PK)`, `conversation_id (FK)`, `role (user/assistant/system)`, `content`, `metadata_json`, `created_at` | Conversation messages + citations |
| 7 | `documents` | `id (PK)`, `owner_user_id (FK)`, `organization_id (FK, NULL)`, `filename`, `storage_path`, `mime_type`, `size_bytes`, `status`, `page_count`, `error_message` | Uploaded PDF/DOCX/PPTX/XLSX/TXT files |
| 8 | `document_chunks` | `id (PK)`, `document_id (FK)`, `chunk_index`, `chunk_text`, `embedding_json / vector(384)`, `page_no`, `slide_no`, `sheet_name` | Chunked content + vector embeddings for RAG |
| 9 | `memories` | `id (PK)`, `user_id (FK)`, `category`, `memory_text`, `is_approved`, `source_conversation_id` | Transparent user-managed memories |
| 10 | `projects` | `id (PK)`, `owner_user_id (FK)`, `organization_id (FK, NULL)`, `name`, `description`, `status`, `deadline` | Personal & business projects |
| 11 | `tasks` | `id (PK)`, `project_id (FK, NULL)`, `user_id (FK)`, `assignee_id (FK, NULL)`, `title`, `description`, `status (todo/in_progress/review/done)`, `priority`, `due_date` | Tasks & Kanban board items |
| 12 | `reminders` | `id (PK)`, `user_id (FK)`, `task_id (FK, NULL)`, `title`, `remind_at`, `status` | Scheduled user reminders |
| 13 | `finance_records` | `id (PK)`, `user_id (FK)`, `organization_id (FK, NULL)`, `record_type (income/expense/cash_balance)`, `category`, `amount`, `currency`, `description`, `transaction_date` | Authorized financial ledger for Finance Agent |
| 14 | `agent_executions` | `id (PK)`, `user_id (FK)`, `conversation_id (FK, NULL)`, `user_prompt`, `intent`, `selected_agents_json`, `status`, `total_duration_ms`, `created_at` | Manager Agent execution trace |
| 15 | `agent_tasks` | `id (PK)`, `execution_id (FK)`, `agent_name`, `task_type`, `input_json`, `output_json`, `status`, `duration_ms`, `error_message` | Per-specialist-agent subtask log |
| 16 | `research_sources` | `id (PK)`, `execution_id (FK)`, `user_id (FK)`, `query`, `title`, `url`, `publisher`, `snippet`, `accessed_at` | Verifiable external citations |
| 17 | `recordings` | `id (PK)`, `user_id (FK)`, `organization_id (FK, NULL)`, `title`, `category (meeting/lecture/seminar/workshop/interview/discussion)`, `source_type (live_mic/audio_upload/video_upload)`, `language_mode (en/ta/ta-en/auto)`, `file_path`, `mime_type`, `duration_seconds`, `status`, `consent_confirmed`, `recorded_at` | ZENO Listen & Explain media records |
| 18 | `transcripts` | `id (PK)`, `recording_id (FK, UQ)`, `full_text`, `language_detected`, `provider`, `word_count`, `has_uncertain_segments`, `updated_at` | Full editable transcript |
| 19 | `transcript_segments` | `id (PK)`, `transcript_id (FK)`, `segment_index`, `start_seconds`, `end_seconds`, `speaker_label`, `text`, `confidence`, `is_uncertain` | Timestamped & speaker-labeled segments |
| 20 | `meeting_summaries` | `id (PK)`, `recording_id (FK)`, `title`, `main_topic`, `overview`, `discussion_points_json`, `key_explanations_json`, `decisions_json`, `qa_pairs_json`, `conclusion`, `simple_explanations_json`, `study_notes_json`, `meeting_intel_json` | AI summaries, Simple Explanation Modes, Study Notes & Meeting Intel |
| 21 | `action_items` | `id (PK)`, `recording_id (FK)`, `user_id (FK)`, `description`, `assigned_to`, `due_date_text`, `status`, `linked_task_id (FK, NULL)` | Extracted action items from meetings/lectures |
| 22 | `generated_documents` | `id (PK)`, `user_id (FK)`, `recording_id (FK, NULL)`, `doc_kind`, `title`, `format (docx/pdf/txt/pptx)`, `content_markdown`, `file_path`, `created_at` | Exported summaries, notes, minutes & presentations |
| 23 | `approvals` | `id (PK)`, `user_id (FK)`, `execution_id (FK, NULL)`, `action_type`, `summary`, `payload_json`, `status (pending/approved/rejected/executed)`, `decided_at` | Human-in-the-loop safety gate |
| 24 | `audit_logs` | `id (PK)`, `actor_id (FK, NULL)`, `organization_id (FK, NULL)`, `action`, `target_type`, `target_id`, `details_json`, `created_at` | Security & compliance audit trail |
| 25 | `api_usage` | `id (PK)`, `user_id (FK)`, `execution_id (FK, NULL)`, `provider`, `model`, `input_tokens`, `output_tokens`, `estimated_cost_usd`, `created_at` | Token, latency & free-tier quota monitoring |

## Relationships Summary
- `users` 1:1 `user_settings`; 1:N `conversations`, `documents`, `recordings`, `memories`, `tasks`, `reminders`, `approvals`, `api_usage`.
- `organizations` 1:N `memberships`, `projects`, `finance_records`, `audit_logs`.
- `documents` 1:N `document_chunks` (cascade delete on document deletion).
- `recordings` 1:1 `transcripts` 1:N `transcript_segments` (cascade delete).
- `recordings` 1:N `meeting_summaries`, `action_items`, `generated_documents` (cascade delete).
- `agent_executions` 1:N `agent_tasks`, `research_sources`.
