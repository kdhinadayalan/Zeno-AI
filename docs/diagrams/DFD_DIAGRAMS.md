# ZENO AI — Data Flow Diagrams (DFD Level 0, Level 1, Level 2)

## DFD Level 0 — Context Diagram

```mermaid
flowchart LR
    USER((User)) -->|Prompts, Voice, Files, Recordings, Approvals| ZENO((0.0 ZENO AI System))
    ZENO -->|Answers, Citations, Summaries, Notes, Exports, Tasks| USER

    ZENO -->|Inference Prompts| LLM[External / Offline AI Provider]
    LLM -->|Generated Responses| ZENO

    ZENO -->|Search Queries| SEARCH[Free Web Search APIs]
    SEARCH -->|Web Snippets & URLs| ZENO

    ZENO -->|Read / Write| DB[(ZENO Database & Storage)]
    DB -->|User Data, Vectors, Transcripts| ZENO
```

---

## DFD Level 1 — Major Subsystems

```mermaid
flowchart TD
    USER((User)) --> P1[1.0 Auth & RBAC Management]
    P1 --> DB1[(Users, Orgs, Audit Logs)]

    USER --> P2[2.0 Conversation & Intent Processing]
    P2 --> P3[3.0 Manager Agent Orchestration]

    P3 --> P4[4.0 Document Upload & Vector RAG]
    P4 --> DB2[(Documents & Chunks)]

    P3 --> P5[5.0 Research & Presentation Studio]
    P5 --> EXT[Web Search / PPTX Export]

    USER --> P6[6.0 ZENO Listen & Explain]
    P6 --> DB3[(Recordings, Transcripts, Summaries)]
    P6 --> EXP[DOCX / PDF / TXT Export]

    P3 --> P7[7.0 Business, Tasks & Deterministic Finance]
    P7 --> DB4[(Projects, Tasks, Finance Ledger)]

    P3 --> P8[8.0 Approval Gate & Audit Logging]
    P8 --> DB1
    P8 --> USER
```

---

## DFD Level 2 — Multi-Agent Orchestration & Listen & Explain Flow

```mermaid
flowchart TD
    IN[User Prompt + Language + Attachments] --> CLS[3.1 Classify Intent]
    CLS --> SEL[3.2 Select Minimum Specialist Agents]
    SEL --> EXEC[3.3 Create AgentExecution Trace]
    EXEC --> DISP[3.4 Dispatch Specialist Tasks]

    DISP --> A1[Document RAG / Research]
    DISP --> A2[Finance / Project / Business]
    DISP --> A3[Listen & Explain / Education]
    DISP --> A4[Automation Proposal]

    A4 --> GATE{3.5 Sensitive Action?}
    GATE -->|Yes| APP[Create Pending Approval Record]
    GATE -->|No| MERGE[3.6 Consolidate & Cite Sources]
    APP --> MERGE
    MERGE --> SAVE[3.7 Save Message, Usage & Audit Log]
    SAVE --> OUT[Unified Response to Web / Android]
```
