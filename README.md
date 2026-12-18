<div align="center">

<img src="public/logo.png" alt="NovaDroid Logo" width="140" />

# NovaDroid

### Next-Generation Privacy-First Android AI Operating Companion

[![Release](https://img.shields.io/github/v/release/yashab-cyber/NovaDroid?style=for-the-badge&color=38BDF8)](https://github.com/yashab-cyber/NovaDroid/releases/tag/v1.0.0)
[![Website](https://img.shields.io/badge/Website-novadroid--opal.vercel.app-34D399?style=for-the-badge)](https://novadroid-opal.vercel.app)
[![Android](https://img.shields.io/badge/Android-API%2026%2B%20%7C%20Kotlin%20%26%20Compose-818CF8?style=for-the-badge)](android/)
[![Backend](https://img.shields.io/badge/Backend-FastAPI%20%2B%20PostgreSQL-0284C7?style=for-the-badge)](backend/)
[![X](https://img.shields.io/badge/X-@yashabcyber7-000000?style=for-the-badge&logo=x&logoColor=white)](https://x.com/yashabcyber7)

**[Live Website (Vercel)](https://novadroid-opal.vercel.app) · [Download APK (v1.0.0)](https://github.com/yashab-cyber/NovaDroid/releases/tag/v1.0.0) · [Architecture](docs/ARCHITECTURE.md) · [API Docs](docs/API.md) · [Security](docs/SECURITY_PRIVACY.md) · [X (@yashabcyber7)](https://x.com/yashabcyber7)**

**CA:** `CmnBn88C7h9XngaT9eaiuETBFFC5LdNip4w7gWZppump`

</div>

---

> **Customizing the Logo:** Upload or replace [`public/logo.png`](public/logo.png) directly on GitHub (`512x512`+ transparent PNG recommended) and sync to `website/public/logo.png`. This README, the Next.js site on Vercel, GitHub Pages, and Android assets share the NovaDroid brand logo.

---

## Table of Contents

- [Vision](#vision)
- [Core Capabilities](#core-capabilities)
- [8 Production UI Screens](#8-production-ui-screens)
- [System Architecture](#system-architecture)
- [Quick Start](#quick-start)
- [Testing & Verification](#testing--verification)
- [Security & Privacy Guarantees](#security--privacy-guarantees)
- [Documentation](#documentation)

---

## Vision

**NovaDroid** transforms an Android smartphone into a context-aware, privacy-respecting personal computing environment. Unlike stateless chatbots, NovaDroid combines:

- **On-device and cloud AI intelligence** with automatic offline fallback.
- **Persistent multi-layer personal memory** backed by vector semantic search and a Knowledge Graph.
- **Explicit-consent screen understanding** using Android `MediaProjection`, ML Kit OCR, and safeguarded `AccessibilityService` inspection.
- **Confirmation-gated Android automation** for apps, settings, reminders, notifications, messaging drafts, and multi-step routines.

---

## Core Capabilities

| Subsystem | What It Delivers |
| --- | --- |
| **Hybrid AI Engine** | Routes requests across built-in offline `NovaCore`, local GGUF/Ollama models (`Qwen 2.5`, `Llama 3.2`, `Gemma 2`), and cloud providers (`OpenAI`, `Anthropic`, `Gemini`, or FastAPI Proxy) based on complexity, privacy flags, connectivity, and routing policy (`AUTO`, `LOCAL_ONLY`, `CLOUD_PREFERRED`, `OFFLINE`). |
| **3-Layer Personal Memory** | **Short-Term** rolling session context (24h TTL), **Long-Term** pinned/encrypted memories, and an entity-relation **Knowledge Graph** (`person`, `project`, `topic`, `url`) indexed with 128-dim normalized dense embeddings. Supports Markdown & JSON export. |
| **Screen Intelligence** | On-demand foreground `MediaProjection` screenshot OCR (ML Kit), gallery screenshot OCR, and password-safe `AccessibilityService` UI tree analysis. Extracts URLs, emails, dates, and currency amounts with one-tap selective saving to Memory. |
| **Android Automation Engine** | Executes user-confirmed intents: open installed apps, navigate Android Settings, schedule WorkManager notification reminders, launch websites, copy/share text, open prefilled SMS drafts, inspect/dismiss notifications, and run sequential multi-step `WorkflowPlan` routines. |
| **Voice Intelligence** | Android `SpeechRecognizer` + configurable `TextToSpeech` (rate, pitch, auto-speak), instant playback interruption (barge-in), and opt-in foreground wake-phrase stripping. |
| **Security & Privacy** | Android Keystore AES-256-GCM field encryption, `EncryptedSharedPreferences` for API keys, live Permission Dashboard, excluded app protections, auditable execution logs, and total local wipe (`LocalDataWiper`). |

---

## 8 Production UI Screens

Designed with a minimalist **Obsidian Neural** (dark) and **Luminous Quartz** (light) Material 3 system featuring adaptive `NavigationBar` / `NavigationRail`, an interactive **3-step Onboarding experience**, and custom `NovaDroidLogo` / `NeuralPulseOrb` branding:

1. **Home / AI Chat** — Hybrid routing badges, RAG memory citations, inline confirmation cards, voice input, TTS barge-in, and per-turn strict local privacy lock.
2. **Memory Center** — All / Long-Term / Short-Term / interactive `KnowledgeGraphCanvas` tabs, semantic search, create/edit/pin/delete, and Markdown/JSON export.
3. **Screen Intelligence** — Consent-gated `MediaProjection` capture, photo picker OCR, armed Accessibility UI reader, entity extraction, and capture recall history.
4. **Automation Center** — Quick Action launcher, Multi-Step Workflow Builder & Runner, live Notification Assistant digest, and execution audit history.
5. **AI Model Manager** — Routing mode selector, Offline Mode toggle, local GGUF downloader with progress & SHA-256 verification, cloud switcher, and token/latency telemetry.
6. **Project & Task Manager** — Priority-based project tracking with WorkManager 30-minute notification reminders.
7. **Settings & Privacy** — Theme switcher, encrypted API key manager, live Permission Dashboard, excluded package list, voice sliders, FastAPI sync config, and two-step Delete All Local Data.
8. **System Activity Dashboard** — Live network/WebSocket status, storage counters, token analytics, and auditable action log.

---

## System Architecture

```mermaid
flowchart LR
    UI["8 Compose Screens (:app, :feature-settings, :ui-components)"] --> Router["HybridAiRouter (:ai-engine)"]
    Router --> Local["LocalInferenceEngine (:local-models)"]
    Router --> Cloud["CloudAiOrchestrator (:cloud-ai)"]
    Router --> Memory["MemoryRepository & KnowledgeGraph (:memory)"]
    Screen["ScreenIntelligenceEngine (:screen-intelligence)"] --> Memory
    UI --> Auto["AutomationEngine & WorkManager (:automation)"]
    UI --> Voice["VoiceConversationController (:voice)"]
    Memory --> DB["Room + DataStore + Keystore (:database, :security)"]
    Cloud --> Net["OkHttp + WebSocket (:networking)"]
    Net <--> Backend["FastAPI + PostgreSQL / SQLite (backend/)"]
```

### Repository Structure

```text
.
├── android/                        # 14-module Android Studio Gradle project (AGP 8.5.2, Kotlin 1.9.24)
│   ├── app/                        # Application entry, adaptive shell, Onboarding, Chat, Memory, Screen, Automation
│   ├── core/                       # Immutable domain models, DispatcherProvider, AppResult, TextUtils
│   ├── security/                   # CryptoManager (AES-256-GCM), SecureCredentialStore, PrivacyPolicyGuard, PermissionAuditor
│   ├── database/                   # Room NovaDatabase (10 entities/DAOs), NovaPreferencesDataStore, LocalDataWiper
│   ├── networking/                 # ConnectivityMonitor, CloudApiClients, NovaBackendClient (REST + WebSocket)
│   ├── local-models/               # LocalModelRegistry, ModelDownloadManager, LocalInferenceEngine
│   ├── cloud-ai/                   # CloudAiOrchestrator (OpenAI, Anthropic, Gemini, Backend Proxy)
│   ├── ai-engine/                  # HybridAiRouter, IntentActionParser
│   ├── memory/                     # EmbeddingEngine, KnowledgeGraphEngine, MemoryRepository
│   ├── screen-intelligence/        # ScreenCaptureService, NovaAccessibilityService, ScreenIntelligenceEngine
│   ├── automation/                 # AutomationEngine, ReminderWorker, NovaNotificationListenerService
│   ├── voice/                      # SpeechToTextManager, TextToSpeechManager, VoiceConversationController
│   ├── ui-components/              # NovaDroidTheme, NovaDroidLogo, NeuralPulseOrb, ActionConfirmationDialog, KnowledgeGraphCanvas
│   └── feature-settings/           # AI Model Manager, Project & Task Manager, Settings & Privacy, System Activity Dashboard
├── backend/                        # Python FastAPI service, REST + WebSocket hub, SQLAlchemy ORM, PostgreSQL DDL & pytest suite
├── public/                         # Public brand logo assets (`public/logo.png`)
├── website/                        # Next.js App Router website (hosted on Vercel)
├── config/                         # Environment variable template (.env.example)
├── docs/                           # Architecture, API, Database Schema, Build & Security guides
└── docker-compose.yml              # FastAPI + PostgreSQL 16 containerized stack
```

---

## Quick Start

### 1. Install Android APK (Fastest)
Download `app-debug.apk` directly from the **[NovaDroid v1.0.0 Release](https://github.com/yashab-cyber/NovaDroid/releases/tag/v1.0.0)** on an Android 8.0+ (`API 26+`) device.

### 2. Open & Build in Android Studio
```bash
git clone https://github.com/yashab-cyber/NovaDroid.git
cd NovaDroid/android
./gradlew testDebugUnitTest assembleDebug
```
Or open the `android/` directory directly in **Android Studio** and run the `app` configuration (`minSdk 26`, `targetSdk 34`).

### 3. Run the FastAPI Backend (Optional Cloud Sync)

**Zero-Config Local Mode (SQLite):**
```bash
cd backend
cp ../config/.env.example .env
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**Production Mode (Docker + PostgreSQL 16):**
```bash
docker compose up --build
```
In the Android app under **Settings & Privacy**, set Backend URL to `http://10.0.2.2:8000` (emulator) or your LAN/HTTPS backend host.

---

## Testing & Verification

- **Android Unit Tests & APK Build**:
  ```bash
  cd android && ./gradlew testDebugUnitTest assembleDebug
  ```
  Verified 5/5 Gradle unit test suites passing (`TextUtilsTest`, `PrivacyPolicyGuardTest`, `EmbeddingEngineTest`, `IntentActionParserTest`, `LocalInferenceEngineTest`) and clean APK assembly (`app-debug.apk`).
- **Backend Integration & WebSocket Tests**:
  ```bash
  cd backend && pytest -v
  ```
  Verified 5/5 pytest integration tests passing across health/models, memory/knowledge-graph RAG chat, screen consent gating, automation confirmation gating, projects, privacy wipe, and WebSocket streaming.

---

## Security & Privacy Guarantees

- **Zero Covert Screen Capture**: `ScreenCaptureService` activates only on explicit user action with a visible OS foreground notification.
- **No Password Inspection**: `NovaAccessibilityService` discards password nodes (`isPassword == true`) and never persists screen text automatically.
- **Confirmation-Gated Actions**: Sensitive automation actions require explicit confirmation in `ActionConfirmationDialog` and cannot execute without authorization.
- **Local-First Defaults**: Cloud screen analysis is disabled (`false`) by default; sensitive memories and API keys are AES-256 encrypted locally.

---

## Documentation

- [Architecture Guide](docs/ARCHITECTURE.md)
- [REST & WebSocket API Reference](docs/API.md)
- [Database Schema Reference](docs/DATABASE_SCHEMA.md)
- [Build & Configuration Guide](docs/BUILD_AND_RUN.md)
- [Security & Privacy Architecture](docs/SECURITY_PRIVACY.md)

---

## Author & Connect

- **Creator**: [Yashab Alam (`yashab-cyber`)](https://github.com/yashab-cyber)
- **X (Twitter)**: [@yashabcyber7](https://x.com/yashabcyber7)
- **Website (Vercel)**: [https://novadroid-opal.vercel.app](https://novadroid-opal.vercel.app)
- **GitHub Pages Mirror**: [https://yashab-cyber.github.io/NovaDroid/](https://yashab-cyber.github.io/NovaDroid/)
