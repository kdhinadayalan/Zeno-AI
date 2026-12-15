# ZENO AI — UML Diagrams (Use Case, Class, Sequence, Activity, Deployment)

## 1. Use Case Diagram

```mermaid
flowchart LR
    User([User / Student / Employee])
    Admin([Org Admin / Manager])

    User --> UC1((Sign In / Register))
    User --> UC2((Chat & Voice EN/TA))
    User --> UC3((Upload & Query Documents))
    User --> UC4((Research & Generate PPTX))
    User --> UC5((Listen & Explain: Record / Notes / Export))
    User --> UC6((Manage Tasks & Reminders))
    User --> UC7((Approve / Reject Actions))

    Admin --> UC8((Manage Organization & RBAC))
    Admin --> UC9((View Business KPIs & Finance))
    Admin --> UC10((Inspect Agent Activity & Audit Logs))
```

## 2. Class Diagram (Core Domain Entities)

```mermaid
classDiagram
    class User {
        +UUID id
        +String name
        +String email
        +String password_hash
        +Boolean is_active
    }
    class Conversation {
        +UUID id
        +UUID user_id
        +String title
        +String mode
    }
    class AgentExecution {
        +UUID id
        +String intent
        +List~String~ selected_agents
        +Int total_duration_ms
    }
    class Document {
        +UUID id
        +String filename
        +Int page_count
        +String status
    }
    class Recording {
        +UUID id
        +String title
        +String category
        +String language_mode
        +Float duration_seconds
        +Boolean consent_confirmed
    }
    class Transcript {
        +UUID id
        +String full_text
        +String provider
        +Int word_count
    }
    class MeetingSummary {
        +UUID id
        +String overview
        +Dict simple_explanations
        +Dict study_notes
    }
    class Approval {
        +UUID id
        +String action_type
        +String status
    }

    User "1" --> "*" Conversation
    User "1" --> "*" Document
    User "1" --> "*" Recording
    User "1" --> "*" Approval
    Conversation "1" --> "*" AgentExecution
    Recording "1" --> "1" Transcript
    Recording "1" --> "*" MeetingSummary
```

## 3. Sequence Diagram (Multi-Agent Request)

```mermaid
sequenceDiagram
    participant U as User (Web / Android)
    participant API as FastAPI + Auth
    participant M as Manager Agent
    participant S as Specialist Agents
    participant AI as AI Provider / Fallback
    participant DB as PostgreSQL / SQLite

    U->>API: POST /api/conversations/{id}/messages (JWT)
    API->>API: Validate JWT & Ownership
    API->>M: orchestrate_request(prompt, language)
    M->>M: Select minimal required agents
    M->>DB: Record AgentExecution
    M->>S: Dispatch selected specialist(s)
    S->>DB: Query permitted records / chunks
    S->>AI: Generate grounded synthesis
    AI-->>S: Text + token usage
    S-->>M: AgentResult + Citations
    M->>DB: Save AgentTasks, ApiUsage & Assistant Message
    M-->>U: Unified answer + agent trace + citations
```

## 4. Activity Diagram (Listen & Explain Workflow)

```mermaid
flowchart TD
    A([Start]) --> B[Confirm Participant Consent]
    B --> C{Input Source}
    C -->|Live Mic| D[Capture Audio + Live STT]
    C -->|File| E[Upload Audio or Video]
    D --> F[Save Recording & Build Segments]
    E --> F
    F --> G[Run Listen & Explain Analysis]
    G --> H[Generate Overview, 7 Simple Modes, Study Notes & Action Items]
    H --> I[Review / Edit Transcript or Ask ZENO Q&A]
    I --> J[Preview & Export DOCX / PDF / TXT]
    J --> K([End])
```

## 5. Deployment Diagram

```mermaid
flowchart TB
    subgraph ClientTier[Client Devices]
        ANDROID[Android App - Jetpack Compose]
        BROWSER[Web Browser - React + Vite]
    end
    subgraph ServerTier[Backend Host / Docker]
        FASTAPI[FastAPI Uvicorn Container :8000]
        WEBSTATIC[Web Frontend Container :5173]
        STORAGE[(Local / Volume File Storage)]
    end
    subgraph DataTier[Database]
        PG[(PostgreSQL 16 + pgvector :5432)]
    end
    subgraph ExternalFree[Optional Free External APIs]
        GEMINI[Google AI Studio / Groq API]
        WIKI[Wikipedia / DuckDuckGo]
    end

    ANDROID -->|HTTPS/REST| FASTAPI
    BROWSER -->|HTTPS/REST| FASTAPI
    FASTAPI --> PG
    FASTAPI --> STORAGE
    FASTAPI -.->|Optional Free Key| GEMINI
    FASTAPI -.-> WIKI
```
