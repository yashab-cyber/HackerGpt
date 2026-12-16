# NovaDroid Architecture Guide

## Overview

NovaDroid separates Android platform responsibilities from AI orchestration, local inference, persistent storage, and optional FastAPI cloud sync.

## 14-Module Android Project Structure (`android/`)

| Module | Package | Responsibility |
| --- | --- | --- |
| `:app` | `com.novadroid.app` | Application entry point (`NovaDroidApp`), adaptive navigation shell (`MainActivity`), Onboarding, Home/AI Chat, Memory Center, Screen Intelligence, and Automation Center UIs. |
| `:core` | `com.novadroid.core` | Shared immutable domain models, `AppResult`, `DispatcherProvider`, and deterministic entity/hash helpers (`TextUtils`). |
| `:security` | `com.novadroid.security` | `CryptoManager` (Android Keystore AES-256-GCM), `SecureCredentialStore` (`EncryptedSharedPreferences`), `PrivacyPolicyGuard` (consent + package blocklist), and `PermissionAuditor`. |
| `:database` | `com.novadroid.database` | Room `NovaDatabase` (10 tables + DAOs), `NovaPreferencesDataStore`, and `LocalDataWiper` for full device wipe. |
| `:networking` | `com.novadroid.networking` | OkHttp TLS client, `ConnectivityMonitor`, `CloudApiClients` (OpenAI, Anthropic, Gemini, Ollama), and `NovaBackendClient` (REST + WebSocket). |
| `:local-models` | `com.novadroid.localmodels` | `LocalModelRegistry`, `ModelDownloadManager` (streaming + SHA-256 verification), and `LocalInferenceEngine` (Ollama bridge + built-in offline `NovaCore` RAG synthesizer). |
| `:cloud-ai` | `com.novadroid.cloudai` | `CloudAiOrchestrator` reading encrypted credentials from `:security` and normalizing provider responses. |
| `:memory` | `com.novadroid.memory` | `EmbeddingEngine` (128-dim dense hashing vectors + cosine similarity), `KnowledgeGraphEngine` (entity extraction + node/edge traversal), and `MemoryRepository` (short-term, long-term, hybrid search, JSON/Markdown export). |
| `:ai-engine` | `com.novadroid.aiengine` | `HybridAiRouter` (6-step route selection, RAG prompt construction, telemetry, automatic local fallback) and `IntentActionParser`. |
| `:screen-intelligence` | `com.novadroid.screenintel` | Consent-gated `ScreenCaptureService` (`MediaProjection` foreground service), `NovaAccessibilityService` (ignores password fields, RAM-only when armed), and `ScreenIntelligenceEngine` (ML Kit OCR + entity extraction). |
| `:automation` | `com.novadroid.automation` | `AutomationEngine` (apps, Android settings, WorkManager `ReminderWorker`, websites, clipboard, share, SMS draft, multi-step `WorkflowPlan`) and `NovaNotificationListenerService`. |
| `:voice` | `com.novadroid.voice` | `SpeechToTextManager`, `TextToSpeechManager` (with barge-in `interrupt()`), and `VoiceConversationController` (opt-in wake-phrase stripping). |
| `:ui-components` | `com.novadroid.uicomponents` | `NovaDroidTheme` (Obsidian Neural dark & Luminous Quartz light), `NovaDroidLogo`, `NeuralPulseOrb`, `GlassCard`, `ActionConfirmationDialog`, and `KnowledgeGraphCanvas`. |
| `:feature-settings` | `com.novadroid.featuresettings` | UI + ViewModels for AI Model Manager, Project & Task Manager, Settings & Privacy, and System Activity Dashboard. |

## Hybrid AI Routing Flow

1. `HybridAiRouter.decideRoute()` inspects `offlineMode`, `routingMode`, `privacySensitive`, network state, credential availability, and query complexity.
2. `MemoryRepository.search()` embeds the query, ranks short/long-term memories by semantic cosine similarity + lexical overlap + importance/pinning, and expands 1-hop `KnowledgeGraphEngine` neighbors.
3. `IntentActionParser` extracts candidate Android actions (always marked `requiresConfirmation = true`).
4. Local or Cloud inference runs; if a cloud provider fails, `HybridAiRouter` logs `offlineFallback = true` and falls back seamlessly to `LocalInferenceEngine`.
5. Messages, token telemetry, and auditable log entries are persisted locally in Room.
