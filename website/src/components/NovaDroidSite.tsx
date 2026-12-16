"use client";

import Image from "next/image";
import { useEffect, useState } from "react";
import {
  Brain,
  Cpu,
  Download,
  Menu,
  Monitor,
  Moon,
  Sparkles,
  Sun,
  X,
  Zap,
} from "lucide-react";
import {
  ANDROID_MODULES,
  APK_DOWNLOAD_URL,
  BUILD_SNIPPETS,
  COMPLEX_INDICATORS,
  GITHUB_REPO_URL,
  GRAPH_NODES,
  MODELS_CATALOG,
  PRESET_PROMPTS,
  RELEASE_URL,
  SCREEN_TABS,
  type BuildTabKey,
  type RoutingMode,
  type ScreenKey,
} from "@/data/novadroid";

const THEME_KEY = "novadroid_web_theme";
const LOGO_SRC = `${process.env.NEXT_PUBLIC_BASE_PATH ?? ""}/logo.png`;

export function NovaDroidSite() {
  const [theme, setTheme] = useState<"dark" | "light">("dark");
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  // HybridAiRouter simulator state
  const [routingMode, setRoutingMode] = useState<RoutingMode>("AUTO");
  const [privacySensitive, setPrivacySensitive] = useState(false);
  const [isOnline, setIsOnline] = useState(true);
  const [hasCloudAuth, setHasCloudAuth] = useState(true);
  const [prompt, setPrompt] = useState<string>(PRESET_PROMPTS[0].prompt);
  const [activePreset, setActivePreset] = useState<string>(PRESET_PROMPTS[0].label);

  // Interactive 8 Compose screens state
  const [screen, setScreen] = useState<ScreenKey>("chat");
  const [showActionDialog, setShowActionDialog] = useState(false);
  const [memorySubTab, setMemorySubTab] = useState<"All" | "Long" | "Short" | "Graph">("Graph");
  const [selectedNode, setSelectedNode] = useState<keyof typeof GRAPH_NODES>("atlas");
  const [selectedModelId, setSelectedModelId] = useState("nova-core-offline");
  const [ocrSelections, setOcrSelections] = useState<string[]>([
    "$450.00",
    "https://github.com/yashab-cyber/NovaDroid",
  ]);
  const [tasksDone, setTasksDone] = useState<string[]>(["t1"]);
  const [permissions, setPermissions] = useState<Record<string, boolean>>({
    mic: true,
    notifications: true,
    accessibility: false,
    notifListener: true,
    exactAlarms: true,
  });
  const [wipeArmed, setWipeArmed] = useState(false);

  // Architecture & Build tabs
  const [activeModuleId, setActiveModuleId] = useState(":ai-engine");
  const [buildTab, setBuildTab] = useState<BuildTabKey>("android");
  const [copiedLabel, setCopiedLabel] = useState("Copy commands");

  useEffect(() => {
    const saved = localStorage.getItem(THEME_KEY);
    const resolved = saved === "light" ? "light" : "dark";
    setTheme(resolved);
    document.documentElement.setAttribute("data-theme", resolved);
  }, []);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape" && mobileMenuOpen) {
        setMobileMenuOpen(false);
      }
    };
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [mobileMenuOpen]);

  function toggleTheme() {
    const next = theme === "dark" ? "light" : "dark";
    setTheme(next);
    document.documentElement.setAttribute("data-theme", next);
    localStorage.setItem(THEME_KEY, next);
  }

  // Evaluate HybridAiRouter.decideRoute()
  const effectivePrompt = prompt.trim() || "Summarize my saved project notes";
  const lower = effectivePrompt.toLowerCase();
  const words = effectivePrompt.split(/\s+/).filter(Boolean).length;
  const matchedIndicators = COMPLEX_INDICATORS.filter((kw) => lower.includes(kw));
  const offlineMode = routingMode === "OFFLINE";

  let target: "LOCAL" | "CLOUD" = "LOCAL";
  let reason = "";
  let model = "nova-core-offline (Embedded)";

  if (offlineMode) {
    reason = "Offline mode active";
  } else if (routingMode === "LOCAL_ONLY") {
    reason = "Routing policy locked to Local Only";
  } else if (privacySensitive) {
    reason = "Privacy-sensitive context kept strictly on-device";
  } else if (!isOnline) {
    reason = "No internet connectivity; using offline AI";
  } else if (!hasCloudAuth) {
    reason = "No cloud provider configured; using local AI";
  } else if (routingMode === "CLOUD_PREFERRED") {
    target = "CLOUD";
    model = "gpt-4o-mini / claude-3-5-haiku / gemini-2.0-flash";
    reason = "Routing policy prefers Cloud AI";
  } else if (words > 18 || matchedIndicators.length > 0) {
    target = "CLOUD";
    model = "gpt-4o-mini / claude-3-5-haiku / gemini-2.0-flash";
    reason = "Complex reasoning routed to authorized cloud provider";
  } else {
    reason = "Fast query handled locally for low latency & privacy";
  }

  const isLocal = target === "LOCAL";
  const hasAction = ["open ", "remind", "setting", "wifi", "wi-fi", "http", "sms"].some((k) =>
    lower.includes(k)
  );
  const ragHits =
    lower.includes("atlas") || lower.includes("maya") || lower.includes("note") ? 2 : 1;

  const activeModule =
    ANDROID_MODULES.find((m) => m.id === activeModuleId) ?? ANDROID_MODULES[0];
  const activeNode = GRAPH_NODES[selectedNode];
  const navKey: ScreenKey = ["chat", "memory", "screen", "automation"].includes(screen)
    ? screen
    : "models";

  async function copyBuildCommands() {
    try {
      await navigator.clipboard.writeText(BUILD_SNIPPETS[buildTab]);
      setCopiedLabel("Copied");
      setTimeout(() => setCopiedLabel("Copy commands"), 1500);
    } catch {
      setCopiedLabel("Select & Copy");
    }
  }

  function toggleOcrEntity(val: string) {
    setOcrSelections((prev) =>
      prev.includes(val) ? prev.filter((item) => item !== val) : [...prev, val]
    );
  }

  function toggleTask(id: string) {
    setTasksDone((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  }

  return (
    <>
      <div className="bg-grid" aria-hidden="true" />

      <header className="site-header">
        <div className="container nav-inner">
          <a href="#top" className="brand">
            <Image
              src={LOGO_SRC}
              alt="NovaDroid Logo"
              width={40}
              height={40}
              className="brand-logo"
              priority
            />
            <div className="brand-copy">
              <span className="brand-name">NovaDroid</span>
              <span className="brand-tag mono">v1.0.0 · API 26+</span>
            </div>
          </a>

          <nav className="nav-links" aria-label="Primary navigation">
            <a href="#router">Router</a>
            <a href="#screens">8 Screens</a>
            <a href="#architecture">Modules</a>
            <a href="#security">Security</a>
            <a href="#quickstart">Build</a>
          </nav>

          <div className="nav-actions">
            <button
              id="theme-toggle"
              className="btn-icon"
              type="button"
              onClick={toggleTheme}
              aria-label="Switch between Obsidian Dark and Luminous Quartz Light theme"
              title="Switch Theme"
            >
              {theme === "dark" ? <Sun size={18} /> : <Moon size={18} />}
            </button>
            <a
              className="btn btn-outline nav-desktop-only"
              href={GITHUB_REPO_URL}
              target="_blank"
              rel="noopener noreferrer"
            >
              GitHub
            </a>
            <a
              className="btn btn-primary nav-desktop-only"
              href={APK_DOWNLOAD_URL}
              target="_blank"
              rel="noopener noreferrer"
            >
              Download APK
            </a>
            <button
              id="mobile-menu-btn"
              className="btn-icon mobile-only"
              type="button"
              onClick={() => setMobileMenuOpen((v) => !v)}
              aria-label={mobileMenuOpen ? "Close navigation menu" : "Open navigation menu"}
              aria-expanded={mobileMenuOpen}
            >
              {mobileMenuOpen ? <X size={18} /> : <Menu size={18} />}
            </button>
          </div>
        </div>

        {mobileMenuOpen && (
          <div id="mobile-drawer" className="mobile-drawer">
            <nav className="container mobile-drawer-inner" aria-label="Mobile navigation">
              <a
                href="#router"
                className="drawer-link"
                onClick={() => setMobileMenuOpen(false)}
              >
                Hybrid Router
              </a>
              <a
                href="#screens"
                className="drawer-link"
                onClick={() => setMobileMenuOpen(false)}
              >
                8 Compose Screens
              </a>
              <a
                href="#architecture"
                className="drawer-link"
                onClick={() => setMobileMenuOpen(false)}
              >
                14 Modules &amp; Backend
              </a>
              <a
                href="#security"
                className="drawer-link"
                onClick={() => setMobileMenuOpen(false)}
              >
                Zero-Trust Privacy
              </a>
              <a
                href="#quickstart"
                className="drawer-link"
                onClick={() => setMobileMenuOpen(false)}
              >
                Build &amp; Run
              </a>
              <div className="drawer-actions">
                <a
                  className="btn btn-outline"
                  href={GITHUB_REPO_URL}
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  GitHub Repo
                </a>
                <a
                  className="btn btn-primary"
                  href={APK_DOWNLOAD_URL}
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  Download APK (57.4 MB)
                </a>
              </div>
            </nav>
          </div>
        )}
      </header>

      <main id="top">
        {/* Hero + HybridAiRouter Inspector */}
        <section id="router" className="hero container">
          <div className="hero-copy">
            <div className="hero-brand-pill">
              <Image
                src={LOGO_SRC}
                alt="NovaDroid Mascot"
                width={34}
                height={34}
                className="hero-brand-logo"
                priority
              />
              <div className="hero-kicker mono">
                <span className="status-dot" />
                <span>KOTLIN 1.9.24 · JETPACK COMPOSE · NEXT.JS · FASTAPI</span>
              </div>
            </div>

            <h1>An Android AI companion built for local privacy first.</h1>
            <p className="hero-lead">
              NovaDroid is a 14-module Android application with a Python FastAPI companion. It
              indexes personal context into 128-dimensional local vectors and a Knowledge Graph,
              inspects your screen only on explicit tap, and gates every OS action behind a
              confirmation dialog.
            </p>

            <div className="hero-cta">
              <a
                className="btn btn-primary btn-lg"
                href={APK_DOWNLOAD_URL}
                target="_blank"
                rel="noopener noreferrer"
              >
                <Download size={17} />
                Download v1.0.0 APK
                <span className="btn-meta mono">57.4 MB</span>
              </a>
              <a
                className="btn btn-outline btn-lg"
                href={GITHUB_REPO_URL}
                target="_blank"
                rel="noopener noreferrer"
              >
                Browse Source
              </a>
              <a className="btn btn-ghost btn-lg" href="#screens">
                Inspect 8 Screens →
              </a>
            </div>

            <dl className="spec-strip">
              <div>
                <dt>Android Modules</dt>
                <dd className="mono">14 Gradle</dd>
              </div>
              <div>
                <dt>Local Database</dt>
                <dd className="mono">10 Room Tables</dd>
              </div>
              <div>
                <dt>Encryption</dt>
                <dd className="mono">AES-256-GCM</dd>
              </div>
              <div>
                <dt>Min / Target SDK</dt>
                <dd className="mono">API 26 / 34</dd>
              </div>
            </dl>
          </div>

          {/* Authentic HybridAiRouter.decideRoute() Live Inspector */}
          <aside className="panel router-inspector" aria-label="HybridAiRouter decision inspector">
            <div className="inspector-head">
              <div className="inspector-title">
                <Image
                  src={LOGO_SRC}
                  alt="NovaDroid Core"
                  width={34}
                  height={34}
                  className="inspector-logo"
                />
                <div>
                  <strong className="mono">HybridAiRouter.decideRoute()</strong>
                  <span>
                    Mirrors <code className="mono">:ai-engine</code> routing precedence
                  </span>
                </div>
              </div>
              <span className={`route-pill mono ${isLocal ? "route-local" : "route-cloud"}`}>
                {target}
              </span>
            </div>

            <div className="policy-bar" role="group" aria-label="RoutingMode policy">
              {(["AUTO", "LOCAL_ONLY", "CLOUD_PREFERRED", "OFFLINE"] as RoutingMode[]).map(
                (mode) => (
                  <button
                    key={mode}
                    type="button"
                    className={`policy-btn mono ${routingMode === mode ? "active" : ""}`}
                    onClick={() => setRoutingMode(mode)}
                  >
                    {mode === "CLOUD_PREFERRED" ? "CLOUD_PREF" : mode}
                  </button>
                )
              )}
            </div>

            <div className="flag-row">
              <label className="flag-toggle">
                <input
                  type="checkbox"
                  checked={privacySensitive}
                  onChange={(e) => setPrivacySensitive(e.target.checked)}
                />
                <span>Strict Local Turn</span>
              </label>
              <label className="flag-toggle">
                <input
                  type="checkbox"
                  checked={isOnline}
                  onChange={(e) => setIsOnline(e.target.checked)}
                />
                <span>Online</span>
              </label>
              <label className="flag-toggle">
                <input
                  type="checkbox"
                  checked={hasCloudAuth}
                  onChange={(e) => setHasCloudAuth(e.target.checked)}
                />
                <span>Cloud Key</span>
              </label>
            </div>

            <div className="preset-row" role="group" aria-label="Sample prompts">
              {PRESET_PROMPTS.map((preset) => (
                <button
                  key={preset.label}
                  type="button"
                  className={`chip ${activePreset === preset.label ? "active" : ""}`}
                  onClick={() => {
                    setActivePreset(preset.label);
                    setPrompt(preset.prompt);
                    setPrivacySensitive(preset.forcePrivate);
                  }}
                >
                  {preset.label}
                </button>
              ))}
            </div>

            <div className="prompt-input-wrap">
              <input
                type="text"
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                aria-label="Prompt to test HybridAiRouter"
              />
            </div>

            <div className="inspector-trace">
              <div className="trace-row">
                <span className="trace-key mono">Model</span>
                <span className="trace-val mono">{model}</span>
              </div>
              <div className="trace-row">
                <span className="trace-key mono">Decision</span>
                <span className="trace-val">{reason}</span>
              </div>
              <div className="trace-row">
                <span className="trace-key mono">Signals</span>
                <span className="trace-val mono">
                  words={words} ({words > 18 ? ">18" : "≤18"}) · indicators=
                  {matchedIndicators.length} · rag_hits={ragHits}
                </span>
              </div>

              <div className="trace-output">
                {lower.includes("atlas") || lower.includes("maya") ? (
                  <>
                    Retrieved from <strong>Long-Term Memory</strong> (92% cosine match): Meeting
                    with Maya Chen on Friday at 15:00 regarding the Project Atlas Kubernetes
                    rollout.
                  </>
                ) : hasAction ? (
                  <>
                    <code>IntentActionParser</code> extracted candidate Android actions with{" "}
                    <code>requiresConfirmation = true</code>. Opening{" "}
                    <code>ActionConfirmationDialog</code> before execution.
                  </>
                ) : privacySensitive ||
                  lower.includes("private") ||
                  lower.includes("invoice") ||
                  lower.includes("screen") ? (
                  <>
                    Screen context processed locally via ML Kit OCR &amp; <code>NovaCore</code>.
                    Zero bytes transmitted to external providers; sensitive packages remain blocked
                    by <code>PrivacyPolicyGuard</code>.
                  </>
                ) : !isLocal ? (
                  <>
                    Synthesizing &ldquo;<strong>{effectivePrompt.slice(0, 72)}</strong>&rdquo; via
                    authorized cloud provider with 128-dim local RAG citations attached over TLS.
                  </>
                ) : (
                  <>
                    Answered &ldquo;<strong>{effectivePrompt.slice(0, 72)}</strong>&rdquo; locally
                    via <code>LocalInferenceEngine</code> + Room semantic index.
                  </>
                )}
              </div>

              <div className="trace-tags">
                {lower.includes("atlas") || lower.includes("maya") ? (
                  <>
                    <span className="tag tag-violet mono">Node: Maya Chen</span>
                    <span className="tag tag-cyan mono">Edge: Atlas -[involves]-&gt; Maya Chen</span>
                  </>
                ) : hasAction ? (
                  <>
                    <span className="tag tag-amber mono">
                      ActionType: OPEN_SETTINGS / CREATE_REMINDER
                    </span>
                    <span className="tag tag-emerald mono">Gate: Confirmation Required</span>
                  </>
                ) : privacySensitive ||
                  lower.includes("private") ||
                  lower.includes("invoice") ||
                  lower.includes("screen") ? (
                  <>
                    <span className="tag tag-emerald mono">On-Device Only</span>
                    <span className="tag tag-violet mono">AES-256-GCM Storage Option</span>
                  </>
                ) : !isLocal ? (
                  <>
                    <span className="tag tag-cyan mono">
                      Matched: {matchedIndicators.join(", ") || "CLOUD_PREFERRED"}
                    </span>
                    <span className="tag tag-emerald mono">Local Fallback Ready</span>
                  </>
                ) : (
                  <span className="tag tag-emerald mono">Local RAG Ready</span>
                )}
              </div>
            </div>
          </aside>
        </section>

        {/* Core Engineering Pillars */}
        <section className="section container">
          <div className="brand-banner">
            <div className="brand-banner-left">
              <Image
                src={LOGO_SRC}
                alt="NovaDroid Official Logo"
                width={76}
                height={76}
                className="brand-banner-logo"
              />
              <div>
                <h3>Project NovaDroid — Unified On-Device Intelligence &amp; Brand Identity</h3>
                <p>
                  Every Android build, launcher icon, Onboarding surface, repository README, and
                  Vercel Next.js deployment uses the official NovaDroid emblem from{" "}
                  <code>public/logo.png</code>.
                </p>
              </div>
            </div>
            <a
              className="btn btn-outline"
              href={`${GITHUB_REPO_URL}/tree/main/public`}
              target="_blank"
              rel="noopener noreferrer"
            >
              View Brand Assets
            </a>
          </div>

          <div className="section-head">
            <span className="eyebrow mono">Subsystems</span>
            <h2>Built with real Android OS APIs, not mock wrappers.</h2>
            <p>
              Each capability lives in an isolated Gradle module with strict Hilt DI boundaries and
              JVM/integration test coverage.
            </p>
          </div>

          <div className="pillar-grid">
            <article className="pillar-card">
              <div className="pillar-top">
                <span className="pillar-num mono">01</span>
                <span className="pillar-mod mono">:ai-engine + :local-models</span>
              </div>
              <h3>Deterministic Hybrid Routing</h3>
              <p>
                <code>HybridAiRouter</code> checks offline mode, <code>privacySensitive</code>{" "}
                lock, connectivity, and complexity (<code>&gt;18</code> words or reasoning verbs)
                before selecting built-in <code>NovaCore</code>, GGUF/Ollama models, or OpenAI /
                Anthropic / Gemini—with automatic local fallback.
              </p>
            </article>

            <article className="pillar-card">
              <div className="pillar-top">
                <span className="pillar-num mono">02</span>
                <span className="pillar-mod mono">:memory + :database</span>
              </div>
              <h3>3-Layer Memory &amp; 128-D Vectors</h3>
              <p>
                <code>EmbeddingEngine</code> generates normalized 128-dim embeddings locally on
                device. <code>MemoryRepository</code> blends cosine similarity, lexical overlap,
                pinning, and 1-hop <code>KnowledgeGraphEngine</code> neighbors across 24h
                short-term and encrypted long-term Room tables.
              </p>
            </article>

            <article className="pillar-card">
              <div className="pillar-top">
                <span className="pillar-num mono">03</span>
                <span className="pillar-mod mono">:screen-intelligence</span>
              </div>
              <h3>Explicit-Consent Screen OCR</h3>
              <p>
                <code>ScreenCaptureService</code> uses Android <code>MediaProjection</code> with a
                mandatory OS foreground notification only on tap.{" "}
                <code>NovaAccessibilityService</code> discards any <code>isPassword</code> node, and{" "}
                <code>PrivacyPolicyGuard</code> blocks banking and password managers by default.
              </p>
            </article>

            <article className="pillar-card">
              <div className="pillar-top">
                <span className="pillar-num mono">04</span>
                <span className="pillar-mod mono">:automation + :voice</span>
              </div>
              <h3>Gated Actions &amp; Voice Barge-In</h3>
              <p>
                <code>IntentActionParser</code> proposes 9 structured <code>ActionType</code>s—apps,
                Settings, WorkManager <code>ReminderWorker</code>, SMS drafts, notifications, and
                multi-step routines—all forced through <code>ActionConfirmationDialog</code>. Voice
                supports instant TTS interruption on mic tap.
              </p>
            </article>
          </div>
        </section>

        {/* Interactive 8 Compose Screens Showcase */}
        <section id="screens" className="section container">
          <div className="section-head">
            <span className="eyebrow mono">Obsidian Neural &amp; Luminous Quartz</span>
            <h2>All 8 Jetpack Compose Screens</h2>
            <p>
              Explore the real adaptive Material 3 navigation destinations from{" "}
              <code className="mono">MainActivity.kt</code>—tap tabs, switch themes above, or tap
              inside the phone preview.
            </p>
          </div>

          <div className="screens-workspace">
            <div className="screen-tabs" role="tablist" aria-label="NovaDroid 8 Screens">
              {SCREEN_TABS.map((tab) => (
                <button
                  key={tab.key}
                  type="button"
                  className={`screen-tab ${screen === tab.key ? "active" : ""}`}
                  role="tab"
                  aria-selected={screen === tab.key}
                  onClick={() => setScreen(tab.key)}
                >
                  <span className="tab-idx mono">{tab.idx}</span>
                  <span>
                    <strong>{tab.title}</strong>
                    <small>{tab.subtitle}</small>
                  </span>
                </button>
              ))}
            </div>

            <div className="device-stage">
              <div className="device-frame" aria-label="Interactive Android device preview">
                <div className="device-statusbar mono">
                  <span>09:41</span>
                  <span className="device-camera" aria-hidden="true" />
                  <span>5G · 94%</span>
                </div>

                <div className="device-screen">
                  {screen === "chat" && (
                    <>
                      <div className="d-card d-card-highlight">
                        <div className="d-header">
                          <div className="d-header-left">
                            <Image
                              src={LOGO_SRC}
                              alt="NovaDroid AI"
                              width={28}
                              height={28}
                              className="d-logo"
                            />
                            <div>
                              <p className="d-title">NovaDroid AI</p>
                              <span className="d-sub mono">AUTO · Hybrid Core</span>
                            </div>
                          </div>
                          <span className="tag tag-emerald mono">LOCAL</span>
                        </div>
                        <div className="d-chips" style={{ marginTop: 8 }}>
                          <span className="d-chip on">Strict Local Turn</span>
                          <span className="d-chip">Offline OFF</span>
                        </div>
                      </div>
                      <div className="d-bubble d-bubble-user">
                        Open Wi-Fi settings and remind me about Atlas at 3 PM.
                      </div>
                      <div className="d-bubble d-bubble-ai">
                        <div className="d-chips" style={{ marginBottom: 6 }}>
                          <span className="tag tag-emerald mono">nova-core-offline · 14 ms</span>
                          <span className="tag tag-violet mono">RAG: Project Atlas (92%)</span>
                        </div>
                        Prepared Android settings navigation and a WorkManager reminder. Review
                        details before authorizing:
                        <div>
                          <button
                            type="button"
                            className="d-btn-sm"
                            onClick={() => setShowActionDialog((v) => !v)}
                          >
                            {showActionDialog ? "Hide" : "Review"} ActionConfirmationDialog
                          </button>
                        </div>
                      </div>
                      {showActionDialog && (
                        <div className="d-dialog">
                          <strong className="mono" style={{ color: "var(--amber)" }}>
                            Confirm Android Action
                          </strong>
                          <div className="d-chips" style={{ margin: "6px 0" }}>
                            <span className="tag tag-cyan mono">OPEN_SETTINGS</span>
                            <span className="tag tag-emerald mono">RISK: LOW</span>
                          </div>
                          <div>
                            Target: <code>android.settings.WIFI_SETTINGS</code>
                          </div>
                          <div className="d-dialog-actions">
                            <button
                              type="button"
                              className="d-btn-sm"
                              onClick={() => setShowActionDialog(false)}
                            >
                              Cancel
                            </button>
                            <button
                              type="button"
                              className="d-btn-sm"
                              onClick={() => setShowActionDialog(false)}
                            >
                              Authorize &amp; Run
                            </button>
                          </div>
                        </div>
                      )}
                    </>
                  )}

                  {screen === "memory" && (
                    <>
                      <div className="d-header">
                        <div>
                          <p className="d-title">Memory Center</p>
                          <span className="d-sub">128-dim cosine RAG + KnowledgeGraphCanvas</span>
                        </div>
                        <span className="tag tag-violet mono">AES-256</span>
                      </div>
                      <div className="d-subtabs">
                        {(["All", "Long", "Short", "Graph"] as const).map((tab) => (
                          <button
                            key={tab}
                            type="button"
                            className={`d-subtab ${memorySubTab === tab ? "active" : ""}`}
                            onClick={() => setMemorySubTab(tab)}
                          >
                            {tab}
                          </button>
                        ))}
                      </div>
                      {memorySubTab === "Graph" ? (
                        <div className="d-graph-box">
                          <svg
                            className="d-graph-svg"
                            viewBox="0 0 280 155"
                            aria-label="Knowledge graph nodes and edges"
                          >
                            <line
                              x1="140"
                              y1="78"
                              x2="52"
                              y2="42"
                              stroke="var(--outline)"
                              strokeWidth="2"
                            />
                            <line
                              x1="140"
                              y1="78"
                              x2="228"
                              y2="44"
                              stroke="var(--outline)"
                              strokeWidth="2"
                            />
                            <line
                              x1="140"
                              y1="78"
                              x2="220"
                              y2="122"
                              stroke="var(--outline)"
                              strokeWidth="2"
                            />
                            {(Object.keys(GRAPH_NODES) as Array<keyof typeof GRAPH_NODES>).map(
                              (id) => {
                                const n = GRAPH_NODES[id];
                                const sel = id === selectedNode;
                                return (
                                  <g
                                    key={id}
                                    className="d-graph-node"
                                    onClick={() => setSelectedNode(id)}
                                  >
                                    {sel && (
                                      <circle
                                        cx={n.x}
                                        cy={n.y}
                                        r="20"
                                        fill={n.color}
                                        opacity="0.22"
                                      />
                                    )}
                                    <circle
                                      cx={n.x}
                                      cy={n.y}
                                      r={sel ? 12 : 9}
                                      fill={n.color}
                                    />
                                    <text
                                      x={n.x}
                                      y={n.y + 22}
                                      textAnchor="middle"
                                      fill="var(--text)"
                                      fontSize="9"
                                      fontFamily="monospace"
                                    >
                                      {n.label}
                                    </text>
                                  </g>
                                );
                              }
                            )}
                          </svg>
                          <div className="d-list-item" style={{ marginTop: 6 }}>
                            <div>
                              <strong>{activeNode.label}</strong>
                              <span className="mono">
                                {activeNode.type} · {activeNode.note}
                              </span>
                            </div>
                            <span className="tag tag-cyan mono">tap node</span>
                          </div>
                        </div>
                      ) : (
                        <>
                          <div className="d-list-item">
                            <div>
                              <strong>Project Atlas Rollout</strong>
                              <span>Long-Term · Pinned · AES-256 encrypted</span>
                            </div>
                            <span className="tag tag-emerald mono">0.94</span>
                          </div>
                          <div className="d-list-item">
                            <div>
                              <strong>Maya Chen · Infra Sync</strong>
                              <span>Long-Term · Graph entity: person</span>
                            </div>
                            <span className="tag tag-violet mono">0.89</span>
                          </div>
                          <div className="d-list-item">
                            <div>
                              <strong>Session Context (24h TTL)</strong>
                              <span>Short-Term · Ephemeral working window</span>
                            </div>
                            <span className="tag tag-cyan mono">TTL 19h</span>
                          </div>
                        </>
                      )}
                      <div className="d-list-item">
                        <div>
                          <strong>Portable Export</strong>
                          <span>Markdown or JSON via Android Share Sheet</span>
                        </div>
                        <span className="tag tag-emerald mono">Ready</span>
                      </div>
                    </>
                  )}

                  {screen === "screen" && (
                    <>
                      <div className="d-card d-card-highlight">
                        <div className="d-header">
                          <div>
                            <p className="d-title">Screen Intelligence</p>
                            <span className="d-sub">On-demand MediaProjection + ML Kit OCR</span>
                          </div>
                          <span className="tag tag-emerald mono">CONSENT ON</span>
                        </div>
                        <div className="d-chips" style={{ marginTop: 8 }}>
                          <span className="tag tag-cyan mono">isPassword == true skipped</span>
                          <span className="tag tag-amber mono">Cloud Upload: OFF</span>
                        </div>
                      </div>
                      <div className="d-card">
                        <div className="d-sub mono" style={{ marginBottom: 6 }}>
                          PrivacyPolicyGuard Blocked Keywords
                        </div>
                        <div className="d-chips">
                          {["1password", "bitwarden", "bank", "wallet", "authenticator"].map(
                            (kw) => (
                              <span key={kw} className="d-chip">
                                {kw}
                              </span>
                            )
                          )}
                        </div>
                      </div>
                      <div className="d-card">
                        <div className="d-sub mono" style={{ marginBottom: 6 }}>
                          Extracted OCR Entities (Tap to Select)
                        </div>
                        <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                          {[
                            "$450.00",
                            "2026-12-15",
                            "https://github.com/yashab-cyber/NovaDroid",
                          ].map((ent) => {
                            const active = ocrSelections.includes(ent);
                            return (
                              <button
                                key={ent}
                                type="button"
                                className={`d-list-item d-interactive-item ${active ? "active-item" : ""}`}
                                onClick={() => toggleOcrEntity(ent)}
                              >
                                <div>
                                  <strong className="mono">{ent}</strong>
                                  <span>ML Kit offline entity</span>
                                </div>
                                <span
                                  className={`tag mono ${active ? "tag-emerald" : "tag-cyan"}`}
                                >
                                  {active ? "Saved" : "Select"}
                                </span>
                              </button>
                            );
                          })}
                        </div>
                      </div>
                    </>
                  )}

                  {screen === "automation" && (
                    <>
                      <div className="d-header">
                        <div>
                          <p className="d-title">Automation Center</p>
                          <span className="d-sub">
                            9 ActionTypes · Mandatory ActionConfirmationDialog
                          </span>
                        </div>
                        <span className="tag tag-amber mono">GATED</span>
                      </div>
                      <div className="d-chips">
                        <span className="d-chip on mono">OPEN_APP</span>
                        <span className="d-chip mono">OPEN_SETTINGS</span>
                        <span className="d-chip mono">CREATE_REMINDER</span>
                        <span className="d-chip mono">DRAFT_MESSAGE</span>
                        <span className="d-chip mono">MULTI_STEP_WORKFLOW</span>
                      </div>
                      <div className="d-list-item">
                        <div>
                          <strong>Open Android Wi-Fi Settings</strong>
                          <span className="mono">OPEN_SETTINGS · com.android.settings</span>
                        </div>
                        <span className="tag tag-emerald mono">LOW</span>
                      </div>
                      <div className="d-list-item">
                        <div>
                          <strong>Schedule ReminderWorker (30m)</strong>
                          <span className="mono">CREATE_REMINDER · WorkManager</span>
                        </div>
                        <span className="tag tag-amber mono">MEDIUM</span>
                      </div>
                      <div className="d-list-item">
                        <div>
                          <strong>Morning Focus Workflow (3 steps)</strong>
                          <span className="mono">MULTI_STEP_WORKFLOW · Room audited</span>
                        </div>
                        <span className="tag tag-crimson mono">SENSITIVE</span>
                      </div>
                    </>
                  )}

                  {screen === "models" && (
                    <>
                      <div className="d-header">
                        <div>
                          <p className="d-title">AI Model Manager</p>
                          <span className="d-sub">LocalModelRegistry.kt · SHA-256 GGUF</span>
                        </div>
                        <span className="tag tag-cyan mono">Tap to activate</span>
                      </div>
                      <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                        {MODELS_CATALOG.map((m) => {
                          const active = m.id === selectedModelId;
                          return (
                            <button
                              key={m.id}
                              type="button"
                              className={`d-list-item d-interactive-item ${active ? "active-item" : ""}`}
                              onClick={() => setSelectedModelId(m.id)}
                            >
                              <div>
                                <strong>{m.name}</strong>
                                <span className="mono">{m.meta}</span>
                              </div>
                              <span
                                className={`tag mono ${
                                  active ? "tag-emerald" : m.local ? "tag-violet" : "tag-cyan"
                                }`}
                              >
                                {active ? "ACTIVE" : m.local ? "LOCAL" : "CLOUD"}
                              </span>
                            </button>
                          );
                        })}
                      </div>
                    </>
                  )}

                  {screen === "projects" && (
                    <>
                      <div className="d-header">
                        <div>
                          <p className="d-title">Project &amp; Task Manager</p>
                          <span className="d-sub">Room ProjectEntity + WorkManager 30m alerts</span>
                        </div>
                        <span className="tag tag-emerald mono">Offline Ready</span>
                      </div>
                      {[
                        {
                          id: "t1",
                          title: "Ship NovaDroid Next.js site on Vercel",
                          priority: "CRITICAL",
                          badge: "tag-crimson",
                        },
                        {
                          id: "t2",
                          title: "Benchmark Qwen 2.5 1.5B Q4_K_M latency",
                          priority: "HIGH",
                          badge: "tag-amber",
                        },
                        {
                          id: "t3",
                          title: "Export Knowledge Graph backup (JSON)",
                          priority: "MEDIUM",
                          badge: "tag-cyan",
                        },
                      ].map((t) => {
                        const done = tasksDone.includes(t.id);
                        return (
                          <button
                            key={t.id}
                            type="button"
                            className={`d-list-item d-interactive-item ${done ? "active-item" : ""}`}
                            onClick={() => toggleTask(t.id)}
                          >
                            <div>
                              <strong
                                style={
                                  done
                                    ? { textDecoration: "line-through", opacity: 0.7 }
                                    : undefined
                                }
                              >
                                {t.title}
                              </strong>
                              <span className="mono">
                                ReminderWorker · {done ? "Completed" : "Scheduled in 30m"}
                              </span>
                            </div>
                            <span className={`tag mono ${t.badge}`}>{t.priority}</span>
                          </button>
                        );
                      })}
                    </>
                  )}

                  {screen === "privacy" && (
                    <>
                      <div className="d-header">
                        <div>
                          <p className="d-title">Settings &amp; Privacy</p>
                          <span className="d-sub">
                            PermissionAuditor + EncryptedSharedPreferences
                          </span>
                        </div>
                        <span className="tag tag-emerald mono">AES-256</span>
                      </div>
                      <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                        {[
                          ["mic", "Microphone (SpeechRecognizer)"],
                          ["notifications", "POST_NOTIFICATIONS"],
                          ["accessibility", "Accessibility Inspection (Armed Only)"],
                          ["notifListener", "NotificationListenerService"],
                          ["exactAlarms", "WorkManager Reminders"],
                        ].map(([key, label]) => {
                          const on = permissions[key];
                          return (
                            <button
                              key={key}
                              type="button"
                              className="d-list-item d-interactive-item"
                              onClick={() =>
                                setPermissions((prev) => ({ ...prev, [key]: !prev[key] }))
                              }
                            >
                              <div>
                                <strong>{label}</strong>
                                <span className="mono">Tap to preview state</span>
                              </div>
                              <span
                                className={`tag mono ${on ? "tag-emerald" : "tag-amber"}`}
                              >
                                {on ? "GRANTED" : "OFF"}
                              </span>
                            </button>
                          );
                        })}
                      </div>
                      <div
                        className="d-list-item"
                        style={{ borderColor: "var(--crimson-soft)" }}
                      >
                        <div>
                          <strong>LocalDataWiper</strong>
                          <span>Clears 10 Room tables, DataStore, keys &amp; GGUFs</span>
                        </div>
                        <button
                          type="button"
                          className="d-btn-sm"
                          style={{
                            marginTop: 0,
                            borderColor: "var(--crimson)",
                            color: "var(--crimson)",
                            background: "var(--crimson-soft)",
                          }}
                          onClick={() => setWipeArmed((v) => !v)}
                        >
                          {wipeArmed ? "Confirm Wipe?" : "Wipe Local"}
                        </button>
                      </div>
                    </>
                  )}

                  {screen === "activity" && (
                    <>
                      <div className="d-header">
                        <div>
                          <p className="d-title">System Activity</p>
                          <span className="d-sub">ConnectivityMonitor + /ws/assistant</span>
                        </div>
                        <span className="tag tag-emerald mono">WS LIVE</span>
                      </div>
                      <div className="d-card">
                        <div className="d-header">
                          <strong style={{ fontSize: "0.78rem" }}>
                            Local vs Cloud Inference Split
                          </strong>
                          <span
                            className="mono"
                            style={{ fontSize: "0.74rem", color: "var(--emerald)" }}
                          >
                            84% LOCAL
                          </span>
                        </div>
                        <div className="d-progress">
                          <span style={{ width: "84%" }} />
                        </div>
                        <div className="d-sub mono" style={{ marginTop: 6 }}>
                          Room DB: 10 entities · Avg local latency: 14 ms
                        </div>
                      </div>
                      <div className="d-list-item">
                        <div>
                          <strong>HybridAiRouter · LOCAL</strong>
                          <span className="mono">nova-core-offline · 2 RAG hits</span>
                        </div>
                        <span className="tag tag-emerald mono">OK</span>
                      </div>
                      <div className="d-list-item">
                        <div>
                          <strong>ScreenIntelligenceEngine</strong>
                          <span className="mono">Excluded app com.bank.app skipped</span>
                        </div>
                        <span className="tag tag-amber mono">BLOCKED</span>
                      </div>
                      <div className="d-list-item">
                        <div>
                          <strong>AutomationEngine</strong>
                          <span className="mono">OPEN_SETTINGS authorized by user</span>
                        </div>
                        <span className="tag tag-cyan mono">AUDITED</span>
                      </div>
                    </>
                  )}
                </div>

                <nav className="device-navbar" aria-label="Simulated Android bottom navigation">
                  {(
                    [
                      { key: "chat", label: "Chat", Icon: Sparkles },
                      { key: "memory", label: "Memory", Icon: Brain },
                      { key: "screen", label: "Screen", Icon: Monitor },
                      { key: "automation", label: "Automate", Icon: Zap },
                      { key: "models", label: "Hub", Icon: Cpu },
                    ] as const
                  ).map(({ key, label, Icon }) => (
                    <button
                      key={key}
                      type="button"
                      className={`dnav-item ${navKey === key ? "active" : ""}`}
                      onClick={() => setScreen(key)}
                    >
                      <Icon size={17} />
                      <span>{label}</span>
                    </button>
                  ))}
                </nav>
              </div>
            </div>
          </div>
        </section>

        {/* 14-Module Architecture & FastAPI Backend */}
        <section id="architecture" className="section container">
          <div className="section-head">
            <span className="eyebrow mono">Architecture</span>
            <h2>14 Android Modules + FastAPI Companion</h2>
            <p>
              Select any module below to inspect its package, responsibilities, and verified
              components from the repository.
            </p>
          </div>

          <div className="arch-workspace">
            <div className="panel">
              <div className="arch-group-label mono">
                ANDROID MULTI-MODULE GRADLE STACK · android/
              </div>
              <div className="module-grid" role="tablist" aria-label="Android Gradle modules">
                {ANDROID_MODULES.map((mod) => (
                  <button
                    key={mod.id}
                    type="button"
                    role="tab"
                    aria-selected={mod.id === activeModuleId}
                    className={`mod-btn mono ${mod.id === activeModuleId ? "active" : ""}`}
                    onClick={() => setActiveModuleId(mod.id)}
                  >
                    {mod.id}
                  </button>
                ))}
              </div>
              <div className="module-detail">
                <div className="module-detail-head">
                  <h3 className="mono">{activeModule.id}</h3>
                  <span className="tag tag-cyan mono">{activeModule.pkg}</span>
                </div>
                <p>{activeModule.summary}</p>
                <div className="trace-tags">
                  {activeModule.classes.map((cls) => (
                    <span key={cls} className="tag tag-violet mono">
                      {cls}
                    </span>
                  ))}
                </div>
              </div>
            </div>

            <div className="panel backend-panel">
              <div className="arch-group-label mono">
                COMPANION BACKEND · backend/ + docker-compose.yml
              </div>
              <h3>FastAPI REST &amp; WebSocket Hub</h3>
              <p className="backend-desc">
                Optional self-hosted sync server mirroring mobile 128-dim embeddings, RAG memory,
                project CRUD, and streaming responses over TLS or local LAN.
              </p>
              <ul className="endpoint-list mono">
                <li>
                  <span>GET / POST</span>
                  <code>/api/v1/chat</code>
                </li>
                <li>
                  <span>GET / POST</span>
                  <code>/api/v1/memories</code>
                </li>
                <li>
                  <span>POST</span>
                  <code>/api/v1/screen/analyze</code>
                </li>
                <li>
                  <span>POST</span>
                  <code>/api/v1/automation/execute</code>
                </li>
                <li>
                  <span>GET / POST</span>
                  <code>/api/v1/models · /projects</code>
                </li>
                <li>
                  <span>WS</span>
                  <code>/ws/assistant</code>
                </li>
              </ul>
              <div className="backend-footer">
                <span className="tag tag-emerald mono">PostgreSQL 16 + SQLAlchemy Async</span>
                <span className="tag tag-cyan mono">Zero-Config SQLite Fallback</span>
              </div>
            </div>
          </div>
        </section>

        {/* Zero-Trust Security Ledger */}
        <section id="security" className="section container">
          <div className="section-head">
            <span className="eyebrow mono">Zero-Trust Design</span>
            <h2>Verifiable Privacy Controls in Code</h2>
            <p>
              Every sensitive surface—key storage, accessibility inspection, screen capture, and
              device automation—is guarded in <code className="mono">:security</code> and{" "}
              <code className="mono">:database</code>.
            </p>
          </div>

          <div className="security-grid">
            <article className="sec-card">
              <span className="sec-code mono">CryptoManager.kt</span>
              <h3>Android Keystore AES-256-GCM</h3>
              <p>
                Encrypts sensitive memories with <code>AES/GCM/NoPadding</code> under alias{" "}
                <code>novadroid_master_aes_key_v1</code> and stores cloud API keys in{" "}
                <code>EncryptedSharedPreferences</code>.
              </p>
            </article>
            <article className="sec-card">
              <span className="sec-code mono">PrivacyPolicyGuard.kt</span>
              <h3>Sensitive Package Blocklist</h3>
              <p>
                Excludes banking, wallet, authenticator, incognito, and password-manager packages (
                <code>1password</code>, <code>bitwarden</code>, <code>keepass</code>, etc.) from
                screen inspection by default.
              </p>
            </article>
            <article className="sec-card">
              <span className="sec-code mono">NovaAccessibilityService.kt</span>
              <h3>Password-Safe UI Inspection</h3>
              <p>
                Skips all nodes where <code>isPassword == true</code>, stays unarmed until
                explicitly toggled, and keeps <code>allowCloudScreenUpload</code> disabled by
                default.
              </p>
            </article>
            <article className="sec-card">
              <span className="sec-code mono">LocalDataWiper.kt</span>
              <h3>Confirmed Wipe &amp; Audit Trail</h3>
              <p>
                Every action routes through <code>ActionConfirmationDialog</code> and logs to Room{" "}
                <code>AuditLogEntity</code>. A two-step wipe clears DB tables, DataStore, keys,
                and downloaded GGUF files.
              </p>
            </article>
          </div>
        </section>

        {/* Developer Quick Start */}
        <section id="quickstart" className="section container">
          <div className="section-head">
            <span className="eyebrow mono">Developer Quick Start</span>
            <h2>Build, Test &amp; Self-Host</h2>
            <p>
              Verified Gradle unit tests (<code className="mono">5/5</code> suites) and Pytest
              backend integration tests (<code className="mono">5/5</code> passing).
            </p>
          </div>

          <div className="panel build-panel">
            <div className="build-tabs-bar">
              <div className="build-tabs" role="tablist" aria-label="Setup commands">
                {(
                  [
                    { key: "android", label: "Android (Gradle)" },
                    { key: "sqlite", label: "FastAPI (SQLite)" },
                    { key: "docker", label: "Docker + PostgreSQL 16" },
                  ] as const
                ).map((t) => (
                  <button
                    key={t.key}
                    type="button"
                    role="tab"
                    aria-selected={buildTab === t.key}
                    className={`build-tab mono ${buildTab === t.key ? "active" : ""}`}
                    onClick={() => setBuildTab(t.key)}
                  >
                    {t.label}
                  </button>
                ))}
              </div>
              <button
                type="button"
                className="copy-btn mono"
                onClick={copyBuildCommands}
              >
                {copiedLabel}
              </button>
            </div>

            <pre className="build-code mono">
              <code>{BUILD_SNIPPETS[buildTab]}</code>
            </pre>
          </div>
        </section>
      </main>

      <footer className="site-footer">
        <div className="container footer-inner">
          <div className="footer-brand">
            <Image
              src={LOGO_SRC}
              alt="NovaDroid"
              width={32}
              height={32}
              className="footer-logo"
            />
            <div>
              <strong>NovaDroid</strong>
              <span>
                Built by{" "}
                <a
                  href="https://github.com/yashab-cyber"
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  Yashab Alam
                </a>{" "}
                · Next.js on Vercel
              </span>
            </div>
          </div>
          <nav className="footer-links" aria-label="Footer links">
            <a href={GITHUB_REPO_URL} target="_blank" rel="noopener noreferrer">
              GitHub
            </a>
            <a href={RELEASE_URL} target="_blank" rel="noopener noreferrer">
              v1.0.0 Release
            </a>
            <a
              href={`${GITHUB_REPO_URL}/blob/main/docs/ARCHITECTURE.md`}
              target="_blank"
              rel="noopener noreferrer"
            >
              Architecture
            </a>
            <a
              href={`${GITHUB_REPO_URL}/blob/main/docs/API.md`}
              target="_blank"
              rel="noopener noreferrer"
            >
              API Docs
            </a>
            <a
              href={`${GITHUB_REPO_URL}/blob/main/docs/SECURITY_PRIVACY.md`}
              target="_blank"
              rel="noopener noreferrer"
            >
              Security
            </a>
            <a
              href="https://x.com/yashabcyber7"
              target="_blank"
              rel="noopener noreferrer"
            >
              X (@yashabcyber7)
            </a>
          </nav>
        </div>
      </footer>
    </>
  );
}
