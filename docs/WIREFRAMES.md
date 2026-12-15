# ZENO AI — UI Wireframes (Web & Android)

**Visual Direction:** Deep Navy (`#0B1220`) & Clean Light (`#F8FAFC`) dual themes, Cyan/Electric Blue (`#06B6D4` / `#2563EB`) accents, Inter/Plus Jakarta Sans typography, clear hierarchy, non-overcrowded workspace.

---

## 1. Web Application Navigation & Layout

```
+-----------------------------------------------------------------------------------+
| [ZENO Logo] ZENO AI   [Personal / Org Switcher]      [Theme] [Alerts] [Profile v] |
+-------------------+---------------------------------------------------------------+
| Sidebar Nav       | Main Content Area                                             |
| ----------------- |                                                               |
| > Home            |  [Screen Content]                                             |
|   AI Assistant    |                                                               |
|   Research        |                                                               |
|   Documents       |                                                               |
|   Presentations   |                                                               |
|   Listen & Explain|                                                               |
|   Tasks           |                                                               |
|   Business        |                                                               |
|   Agent Activity  |                                                               |
|   Settings        |                                                               |
+-------------------+---------------------------------------------------------------+
```

---

## 2. Central AI Assistant Wireframe (Web & Android)

```
+-------------------------------------------------------------------+
| Good morning. What would you like ZENO to handle today?           |
| [New Chat]  Language: [English | தமிழ் | Bilingual]  Voice: [TTS] |
+-------------------------------------------------------------------+
| Quick Actions:                                                    |
| [Research Topic] [Explain PDF] [Build Slides] [Listen & Explain]  |
| [Business Update] [Prepare Viva]                                  |
+-------------------------------------------------------------------+
| Conversation Thread:                                              |
|  User: Explain my OS lecture notes in Tamil and create 5 MCQs.    |
|  ZENO [Agents: Document + Education]:                             |
|    - Tamil explanation...                                         |
|    - 5 MCQs with citations [doc: OS_Unit1.pdf, p.3]               |
|  [Pending Approval Card: Create 2 study tasks? Approve / Reject]  |
+-------------------------------------------------------------------+
| [Attach File] [Type message or command...]        [Mic] [Send]    |
+-------------------------------------------------------------------+
```

---

## 3. ZENO Listen & Explain — Dashboard, Recorder & Results Wireframe

### A. Listen & Explain Dashboard
```
+-------------------------------------------------------------------+
| ZENO LISTEN & EXPLAIN   [+ New Recording] [Upload Audio] [Video]  |
+-------------------------------------------------------------------+
| Notice: Always obtain participant permission before recording.     |
+-------------------------------------------------------------------+
| Stats: [Total Recordings] [Meetings] [Lectures] [Exported Docs]   |
| Filter: [All | Meetings | Lectures | Seminars]  [Search...]       |
|                                                                   |
| +-------------------------------+ +-----------------------------+ |
| | OS Lecture 04: Scheduling     | | Q4 Product Planning Meeting | |
| | [Lecture] [TA-EN] 18m 20s     | | [Meeting] [EN] 32m 10s      | |
| | Status: Processed  [Open ->]  | | Status: Processed [Open ->] | |
| +-------------------------------+ +-----------------------------+ |
+-------------------------------------------------------------------+
```

### B. Live Recording Screen
```
+-------------------------------------------------------------------+
| New Recording                          Language: [EN | TA | TA-EN]|
| Title: [_______________________]  Category: [Lecture v]           |
| [x] I confirm all participants consented to recording.            |
|                                                                   |
|               ((  [ LARGE MIC BUTTON ]  ))                        |
|                    Recording: 00:04:32                            |
|                  [ Pause ]      [ Stop & Save ]                   |
|                                                                   |
| Live Transcript Preview (Browser Web Speech / Android STT):       |
| "Today we will discuss CPU scheduling and memory allocation..."   |
+-------------------------------------------------------------------+
```

### C. Results Screen (9 Tabs)
```
+-------------------------------------------------------------------+
| < Back | OS Lecture 04: Scheduling   [Rename] [Re-analyze] [Del]  |
+-------------------------------------------------------------------+
| [Overview] [Transcript] [Simple Explain] [Key Points] [Decisions] |
| [Action Items] [Study Notes] [Ask ZENO] [Export Document]         |
+-------------------------------------------------------------------+
| Active Tab Content:                                               |
|  - Simple Explain: Mode [Simple EN | Tamil | Bilingual | Beginner |
|                          Examples | Technical Terms | By Topic]   |
|  - Transcript: Search [____], inline edit, [Uncertain] badges,    |
|                timestamp [02:14] + Speaker labels                 |
|  - Ask ZENO: "Explain the second topic in Tamil" -> timestamped   |
|  - Export: Template [Lecture Notes / Meeting Minutes / ...]       |
|            Format [DOCX | PDF | TXT] -> Preview & Edit -> Download|
+-------------------------------------------------------------------+
```

---

## 4. Android App Bottom Navigation + Drawer

```
+---------------------------------------+
| ZENO AI                   [Alert][Me] |
+---------------------------------------+
|                                       |
|       Active Jetpack Compose          |
|              Screen                   |
|                                       |
+---------------------------------------+
| [Home] [Chat] [Listen] [Docs] [More]  |
+---------------------------------------+
More Sheet: Research, Presentations, Tasks, Business, Agent Activity, Settings
```
