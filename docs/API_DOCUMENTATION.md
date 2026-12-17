# ZENO AI — REST API Documentation

Base URL (local dev): `http://localhost:8000/api`  
Interactive Swagger UI: `http://localhost:8000/docs`  
Authentication: `Authorization: Bearer <access_token>` (JWT HS256)

## 1. Authentication & Profile
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Backend health, active AI provider, and database dialect |
| `POST` | `/api/auth/register` | Register a new user (`name`, `email`, `password`) -> returns JWT pair |
| `POST` | `/api/auth/login` | Authenticate user -> returns JWT pair |
| `POST` | `/api/auth/refresh` | Exchange `refresh_token` for new access/refresh tokens (checks revocation) |
| `POST` | `/api/auth/logout` | Revoke refresh token JTI & record logout audit event |
| `GET` | `/api/me` | Get authenticated user profile & settings |
| `PATCH` | `/api/settings` | Update language (`en`/`ta`/`ta-en`/`auto`), theme (`dark`/`light`), voice & explain defaults |

## 2. Conversations & Multi-Agent Assistant
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/conversations` | Create a new conversation |
| `GET` | `/api/conversations` | List user's conversations |
| `GET` | `/api/conversations/{id}/messages` | Fetch conversation messages & metadata |
| `POST` | `/api/conversations/{id}/messages` | Send prompt -> Manager Agent routes to selective specialists & returns answer, citations, approval ID |
| `POST` | `/api/conversations/{id}/messages/stream` | SSE stream emitting live `planning`, `agent_start`, `agent_done`, `critic`, and `complete` events |
| `DELETE` | `/api/conversations/{id}` | Delete user's conversation |

## 3. Documents & RAG
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/documents` | Upload PDF, DOCX, PPTX, XLSX, TXT/MD; extracts, chunks, and embeds |
| `GET` | `/api/documents` | List user's indexed documents |
| `POST` | `/api/documents/{id}/ask` | Ask grounded question with page/slide/sheet citations |
| `DELETE` | `/api/documents/{id}` | Delete document & chunks |

## 4. Research, Presentations & Agent Activity
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/research` | Run Research Agent using free Wikipedia/DuckDuckGo endpoints |
| `GET` | `/api/research/history` | List retrieved source citations |
| `POST` | `/api/presentations/generate` | Generate slide outline, speaker notes & downloadable `.pptx` |
| `GET` | `/api/presentations` | List generated `.pptx` decks |
| `GET` | `/api/presentations/download/{id}` | Download `.pptx` file |
| `GET` | `/api/executions` | Inspect Manager Agent execution traces & per-agent durations |

## 5. ZENO Listen & Explain
| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/listen/recordings` | Multipart upload of live/audio/video recording (requires `consent_confirmed=true`) |
| `POST` | `/api/listen/recordings/live` | Save live SpeechRecognizer/Web Speech transcript recording |
| `GET` | `/api/listen/recordings` | List & filter recordings (`category`, `search`) |
| `GET` | `/api/listen/recordings/{id}` | Get recording, transcript segments, 13-part summary, 7 simple modes, study notes, action items & exports |
| `GET` | `/api/listen/recordings/{id}/audio` | Stream stored recording audio for timestamped playback |
| `PATCH` | `/api/listen/recordings/{id}` | Rename or re-categorize recording |
| `DELETE` | `/api/listen/recordings/{id}` | Delete recording, media file & derived artifacts |
| `PUT` | `/api/listen/recordings/{id}/transcript` | Edit transcript text manually & optionally re-analyze |
| `POST` | `/api/listen/recordings/{id}/reanalyze` | Re-run AI summary & study-notes generation |
| `POST` | `/api/listen/recordings/{id}/ask` | Ask questions grounded in transcript with `[MM:SS]` references |
| `POST` | `/api/listen/recordings/{id}/export` | Generate DOCX, PDF, or TXT document (supports preview/edited markdown) |
| `GET` | `/api/listen/documents/{doc_id}/download` | Download exported DOCX/PDF/TXT file |
| `POST` | `/api/listen/action-items/{item_id}/convert-task` | Convert extracted action item to a tracked Task |

## 6. Tasks, Business, Finance, Memory, Orgs & Approvals
| Method | Endpoint | Description |
|---|---|---|
| `POST` / `GET` | `/api/projects` | Create / list projects |
| `POST` / `GET` / `PATCH` / `DELETE` | `/api/tasks` | Full task lifecycle |
| `POST` / `GET` | `/api/reminders` | Create / list reminders |
| `POST` / `GET` | `/api/finance/records` | Add / list income, expense & cash balance records |
| `GET` | `/api/business/dashboard` | Deterministic business & finance KPI dashboard |
| `POST` / `GET` / `DELETE` | `/api/memories` | User-controlled transparent memory entries |
| `POST` / `GET` | `/api/organizations` | Create / list organization workspaces |
| `POST` / `GET` | `/api/organizations/{id}/members` | Manage RBAC memberships (`OWNER`/`ADMIN`/`MANAGER`/`EMPLOYEE`/`VIEWER`) |
| `GET` | `/api/approvals` | List human-in-the-loop approval requests |
| `POST` | `/api/approvals/{id}/decision` | Approve or reject proposed automation actions |
| `GET` | `/api/audit-logs` | View user security audit trail |
| `GET` | `/api/usage` | View AI provider & token usage logs |
| `GET` | `/api/usage/summary` | View monthly AI token & TTS character budget utilization |
| `POST` | `/api/finance/import` | Import `.xlsx`/`.csv` ledger rows into deterministic finance analytics |
| `GET` | `/api/business/briefing` | Generate 60-second spoken executive morning briefing |
| `POST` / `GET` / `PATCH` | `/api/hr/records` | Manage HR onboarding, leave, attendance & reviews |
| `POST` | `/api/voice/speak` | Synthesize female `en-IN` / `ta-IN` speech (Google Cloud / Edge-TTS / fallback) |
| `POST` | `/api/voice/transcribe` | Transcribe short voice clip without saving a recording |
| `POST` | `/api/listen/recordings/{id}/propose-followup` | Draft meeting follow-up email into Human-in-the-Loop Approvals |
| `POST` | `/api/eval/run` | Run 25-case Single-Agent vs. ZENO Multi-Agent benchmark |
| `GET` | `/api/eval/runs` | List stored evaluation benchmark runs |
