export const GITHUB_REPO_URL = "https://github.com/yashab-cyber/NovaDroid";
export const RELEASE_URL = "https://github.com/yashab-cyber/NovaDroid/releases/tag/v1.0.0";
export const APK_DOWNLOAD_URL =
  "https://github.com/yashab-cyber/NovaDroid/releases/download/v1.0.0/app-debug.apk";

export type RoutingMode = "AUTO" | "LOCAL_ONLY" | "CLOUD_PREFERRED" | "OFFLINE";

export type ScreenKey =
  | "chat"
  | "memory"
  | "screen"
  | "automation"
  | "models"
  | "projects"
  | "privacy"
  | "activity";

export type BuildTabKey = "android" | "sqlite" | "docker";

export const COMPLEX_INDICATORS = [
  "analyze",
  "compare",
  "architect",
  "explain",
  "strategy",
  "plan",
  "write code",
  "reason",
  "debug",
] as const;

export const PRESET_PROMPTS = [
  {
    label: "Memory RAG",
    prompt: "What did Maya say about the Atlas Kubernetes rollout?",
    forcePrivate: false,
  },
  {
    label: "Action Intent",
    prompt: "Open Android Wi-Fi settings and remind me to check VPN",
    forcePrivate: false,
  },
  {
    label: "Cloud Reasoning",
    prompt:
      "Analyze and compare our Q4 architecture options across memory and backend sync",
    forcePrivate: false,
  },
  {
    label: "Private Screen OCR",
    prompt: "Summarize this private banking invoice from my screen",
    forcePrivate: true,
  },
] as const;

export const SCREEN_TABS: Array<{
  key: ScreenKey;
  idx: string;
  title: string;
  subtitle: string;
}> = [
  {
    key: "chat",
    idx: "01",
    title: "Home / AI Chat",
    subtitle: "Hybrid route badges, voice & action cards",
  },
  {
    key: "memory",
    idx: "02",
    title: "Memory Center",
    subtitle: "Interactive Knowledge Graph & RAG layers",
  },
  {
    key: "screen",
    idx: "03",
    title: "Screen Intelligence",
    subtitle: "MediaProjection OCR & excluded app shield",
  },
  {
    key: "automation",
    idx: "04",
    title: "Automation Center",
    subtitle: "Risk-tagged actions, workflows & audit logs",
  },
  {
    key: "models",
    idx: "05",
    title: "AI Model Manager",
    subtitle: "Local GGUF catalog & cloud provider switch",
  },
  {
    key: "projects",
    idx: "06",
    title: "Project & Task Manager",
    subtitle: "Priority initiatives & WorkManager alerts",
  },
  {
    key: "privacy",
    idx: "07",
    title: "Settings & Privacy",
    subtitle: "PermissionAuditor, Keystore & total wipe",
  },
  {
    key: "activity",
    idx: "08",
    title: "System Activity",
    subtitle: "WebSocket live state, Room counters & trail",
  },
];

export const GRAPH_NODES = {
  atlas: {
    label: "Project Atlas",
    type: "project",
    color: "var(--emerald)",
    x: 140,
    y: 78,
    note: "Kubernetes rollout · pinned long-term",
  },
  maya: {
    label: "Maya Chen",
    type: "person",
    color: "var(--violet)",
    x: 52,
    y: 42,
    note: "Infra lead · Friday 15:00 sync",
  },
  k8s: {
    label: "K8s Cluster",
    type: "topic",
    color: "var(--cyan)",
    x: 228,
    y: 44,
    note: "128-dim embedding cluster",
  },
  web: {
    label: "NovaDroid Web",
    type: "url",
    color: "var(--cyan)",
    x: 220,
    y: 122,
    note: "Public Next.js website on Vercel",
  },
} as const;

export const MODELS_CATALOG = [
  {
    id: "nova-core-offline",
    name: "NovaCore On-Device (Built-in)",
    meta: "Embedded · Native · 12 MB",
    local: true,
  },
  {
    id: "qwen2.5-1.5b-instruct-q4",
    name: "Qwen 2.5 1.5B Instruct (GGUF)",
    meta: "1.5B · Q4_K_M · 986 MB",
    local: true,
  },
  {
    id: "llama-3.2-3b-instruct-q4",
    name: "Llama 3.2 3B Instruct (GGUF)",
    meta: "3B · Q4_K_M · 2,019 MB",
    local: true,
  },
  {
    id: "gemma-2-2b-it-q4",
    name: "Gemma 2 2B Instruct (GGUF)",
    meta: "2B · Q4_K_M · 1,620 MB",
    local: true,
  },
  {
    id: "gpt-4o-mini",
    name: "OpenAI GPT-4o Mini",
    meta: "Cloud · reasoning / vision",
    local: false,
  },
  {
    id: "claude-3-5-haiku-latest",
    name: "Anthropic Claude 3.5 Haiku",
    meta: "Cloud · reasoning / coding",
    local: false,
  },
  {
    id: "gemini-2.0-flash",
    name: "Google Gemini 2.0 Flash",
    meta: "Cloud · multimodal / fast",
    local: false,
  },
] as const;

export const ANDROID_MODULES = [
  {
    id: ":app",
    pkg: "com.novadroid.app",
    summary:
      "Application entry point (NovaDroidApp), adaptive NavigationBar/NavigationRail shell (MainActivity), 3-step Onboarding, Chat, Memory, Screen Intelligence, and Automation UIs.",
    classes: [
      "MainActivity",
      "HomeChatScreen",
      "MemoryCenterScreen",
      "ScreenIntelligenceScreen",
      "AutomationCenterScreen",
    ],
  },
  {
    id: ":ai-engine",
    pkg: "com.novadroid.aiengine",
    summary:
      "6-step HybridAiRouter decision logic, RAG context prompt synthesis, latency/token telemetry logging, automatic local fallback, and IntentActionParser.",
    classes: ["HybridAiRouter", "IntentActionParser", "RoutingDecision"],
  },
  {
    id: ":local-models",
    pkg: "com.novadroid.localmodels",
    summary:
      "On-device model catalog (NovaCore, Qwen 2.5, Llama 3.2, Gemma 2), streaming OkHttp GGUF ModelDownloadManager with SHA-256 verification, and LocalInferenceEngine.",
    classes: [
      "LocalModelRegistry",
      "ModelDownloadManager",
      "LocalInferenceEngine",
    ],
  },
  {
    id: ":cloud-ai",
    pkg: "com.novadroid.cloudai",
    summary:
      "Reads encrypted credentials from :security and orchestrates OpenAI, Anthropic, Gemini, or self-hosted FastAPI backend proxy responses.",
    classes: ["CloudAiOrchestrator", "CloudProviderKind"],
  },
  {
    id: ":memory",
    pkg: "com.novadroid.memory",
    summary:
      "Generates normalized 128-dimensional local embeddings, maintains entity-relation Knowledge Graphs, and runs hybrid semantic + lexical RAG search with Markdown/JSON export.",
    classes: ["EmbeddingEngine", "KnowledgeGraphEngine", "MemoryRepository"],
  },
  {
    id: ":screen-intelligence",
    pkg: "com.novadroid.screenintel",
    summary:
      "Consent-gated foreground MediaProjection capture, ML Kit on-device OCR, and armed-only NovaAccessibilityService that ignores isPassword nodes.",
    classes: [
      "ScreenCaptureService",
      "NovaAccessibilityService",
      "ScreenIntelligenceEngine",
    ],
  },
  {
    id: ":automation",
    pkg: "com.novadroid.automation",
    summary:
      "Executes confirmed Android intents (apps, Settings, WorkManager ReminderWorker, URLs, share/clipboard, SMS drafts, multi-step WorkflowPlan) and Notification access.",
    classes: [
      "AutomationEngine",
      "ReminderWorker",
      "NovaNotificationListenerService",
    ],
  },
  {
    id: ":voice",
    pkg: "com.novadroid.voice",
    summary:
      "Android SpeechRecognizer voice capture, configurable TextToSpeech rate/pitch with instant barge-in interrupt(), and opt-in wake-phrase stripping.",
    classes: [
      "SpeechToTextManager",
      "TextToSpeechManager",
      "VoiceConversationController",
    ],
  },
  {
    id: ":security",
    pkg: "com.novadroid.security",
    summary:
      "Android Keystore AES-256-GCM encryption, EncryptedSharedPreferences credential vault, PrivacyPolicyGuard package exclusions, and PermissionAuditor.",
    classes: [
      "CryptoManager",
      "SecureCredentialStore",
      "PrivacyPolicyGuard",
      "PermissionAuditor",
    ],
  },
  {
    id: ":database",
    pkg: "com.novadroid.database",
    summary:
      "Room NovaDatabase with 10 SQLite entities & DAOs, Jetpack Preferences DataStore, and LocalDataWiper for complete device wipe.",
    classes: ["NovaDatabase", "NovaPreferencesDataStore", "LocalDataWiper"],
  },
  {
    id: ":networking",
    pkg: "com.novadroid.networking",
    summary:
      "OkHttp 4.12 TLS transport, ConnectivityMonitor, provider clients (OpenAI/Anthropic/Gemini/Ollama), and NovaBackendClient REST + WebSocket client.",
    classes: ["ConnectivityMonitor", "CloudApiClients", "NovaBackendClient"],
  },
  {
    id: ":ui-components",
    pkg: "com.novadroid.uicomponents",
    summary:
      "Obsidian Neural & Luminous Quartz Material 3 theme tokens, NovaDroidLogo, NeuralPulseOrb, ActionConfirmationDialog, and KnowledgeGraphCanvas.",
    classes: [
      "NovaDroidTheme",
      "NovaDroidLogo",
      "ActionConfirmationDialog",
      "KnowledgeGraphCanvas",
    ],
  },
  {
    id: ":feature-settings",
    pkg: "com.novadroid.featuresettings",
    summary:
      "Feature screens and Hilt ViewModels for AI Model Manager, Project & Task Manager, Settings & Privacy, and System Activity Dashboard.",
    classes: [
      "ModelManagerScreen",
      "ProjectManagerScreen",
      "SettingsPrivacyScreen",
      "SystemActivityScreen",
    ],
  },
  {
    id: ":core",
    pkg: "com.novadroid.core",
    summary:
      "Shared immutable Kotlin domain models (RoutingMode, ActionType, MemoryItem, ProposedAction), AppResult, DispatcherProvider, and TextUtils.",
    classes: ["DomainModels", "AppResult", "DispatcherProvider", "TextUtils"],
  },
] as const;

export const BUILD_SNIPPETS: Record<BuildTabKey, string> = {
  android: `git clone https://github.com/yashab-cyber/NovaDroid.git
cd NovaDroid/android
./gradlew testDebugUnitTest assembleDebug
# Output APK: android/app/build/outputs/apk/debug/app-debug.apk`,
  sqlite: `cd backend
cp ../config/.env.example .env
pip install -r requirements.txt
pytest -v
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload`,
  docker: `cp config/.env.example backend/.env
docker compose up --build
# Swagger UI: http://localhost:8000/docs
# WebSocket hub: ws://localhost:8000/ws/assistant`,
};
