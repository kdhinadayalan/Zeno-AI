# ZENO AI — Architecture Diagram

```mermaid
flowchart TD
    U[User: Individual / Student / Manager] --> WEB[React + TypeScript + Tailwind Web App]
    U --> AND[Kotlin + Jetpack Compose Android App]

    WEB -->|HTTPS REST + JWT| API[FastAPI Backend + Security Middleware]
    AND -->|HTTPS REST + JWT| API

    API --> AUTH[Auth, Argon2, RBAC & Tenant Isolation]
    AUTH --> MGR[Central Manager / Orchestrator Agent]

    MGR --> POL[Policy, Allowlist & Human Approval Gate]
    POL --> RES[Research Agent]
    POL --> DOC[Document Analysis Agent]
    POL --> PRES[Presentation Agent]
    POL --> EDU[Education Agent]
    POL --> BIZ[Business Assistant Agent]
    POL --> PROJ[Project Management Agent]
    POL --> FIN[Finance Agent - Deterministic]
    POL --> MEM[Memory Agent]
    POL --> AUTO[Automation Agent]
    POL --> COMM[Communication Agent]
    POL --> MEET[Listen & Explain Meeting Agent]

    DOC --> RAG[PyMuPDF / DOCX / PPTX / XLSX + Vector RAG]
    MEET --> STT[Audio/Video + Speech Adapter EN/TA/TA-EN]
    MEET --> EXP[ReportLab PDF / DOCX / TXT Exporter]
    RES --> WEBSEARCH[Free Wikipedia & DuckDuckGo Search]

    MGR --> AI[Provider-Independent AI Adapter]
    AI --> GEM[Google AI Studio Gemini Free Tier]
    AI --> GROQ[Groq / OpenAI-Compatible API]
    AI --> OFF[Offline Deterministic Fallback]

    API --> DB[(PostgreSQL + pgvector / SQLite Dev)]
    API --> STORE[(Private Per-User File & Audio Storage)]
    API --> AUDIT[(Audit Logs & API Usage)]
```
