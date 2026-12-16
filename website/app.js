// NovaDroid Website — Authentic Interactive Controls & Real Codebase Previews

const THEME_KEY = "novadroid_web_theme";
const htmlEl = document.documentElement;
const themeToggle = document.getElementById("theme-toggle");
const sunIcon = document.getElementById("theme-icon-sun");
const moonIcon = document.getElementById("theme-icon-moon");

function applyTheme(theme) {
  const resolved = theme === "light" ? "light" : "dark";
  htmlEl.setAttribute("data-theme", resolved);
  sunIcon.classList.toggle("hidden", resolved !== "dark");
  moonIcon.classList.toggle("hidden", resolved === "dark");
  localStorage.setItem(THEME_KEY, resolved);
}

applyTheme(localStorage.getItem(THEME_KEY) || "dark");
themeToggle.addEventListener("click", () => {
  const next = htmlEl.getAttribute("data-theme") === "dark" ? "light" : "dark";
  applyTheme(next);
});

// Mobile Navigation Drawer
const mobileMenuBtn = document.getElementById("mobile-menu-btn");
const mobileDrawer = document.getElementById("mobile-drawer");
const menuIconOpen = document.getElementById("menu-icon-open");
const menuIconClose = document.getElementById("menu-icon-close");

function setDrawerOpen(open) {
  mobileDrawer.hidden = !open;
  mobileMenuBtn.setAttribute("aria-expanded", String(open));
  menuIconOpen.classList.toggle("hidden", open);
  menuIconClose.classList.toggle("hidden", !open);
}

mobileMenuBtn.addEventListener("click", () => {
  setDrawerOpen(mobileDrawer.hidden);
});

mobileDrawer.querySelectorAll("a").forEach((link) => {
  link.addEventListener("click", () => setDrawerOpen(false));
});

document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && !mobileDrawer.hidden) {
    setDrawerOpen(false);
    mobileMenuBtn.focus();
  }
});

function escapeHtml(str) {
  return String(str)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

// ---------------------------------------------------------------------------
// 1. Authentic HybridAiRouter.decideRoute() Inspector (mirrors HybridAiRouter.kt)
// ---------------------------------------------------------------------------
const COMPLEX_INDICATORS = [
  "analyze",
  "compare",
  "architect",
  "explain",
  "strategy",
  "plan",
  "write code",
  "reason",
  "debug"
];

let routingMode = "AUTO";
const flagPrivacy = document.getElementById("flag-privacy");
const flagOnline = document.getElementById("flag-online");
const flagAuth = document.getElementById("flag-auth");
const simInput = document.getElementById("sim-input");
const simRun = document.getElementById("sim-run");
const simOrb = document.getElementById("sim-orb");
const simRoutePill = document.getElementById("sim-route-pill");
const simModel = document.getElementById("sim-model");
const simReason = document.getElementById("sim-reason");
const simSignals = document.getElementById("sim-signals");
const simReply = document.getElementById("sim-reply");
const simTags = document.getElementById("sim-tags");

function evaluateRouter() {
  const prompt = simInput.value.trim() || "Summarize my saved project notes";
  const lower = prompt.toLowerCase();
  const words = prompt.split(/\s+/).filter(Boolean).length;
  const matchedIndicators = COMPLEX_INDICATORS.filter((kw) => lower.includes(kw));

  const offlineMode = routingMode === "OFFLINE";
  const privacySensitive = flagPrivacy.checked;
  const isOnline = flagOnline.checked;
  const hasCloudAuth = flagAuth.checked;

  let target = "LOCAL";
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
  simRoutePill.textContent = target;
  simRoutePill.className = `route-pill mono ${isLocal ? "route-local" : "route-cloud"}`;
  simOrb.classList.toggle("is-offline", offlineMode || !isOnline || privacySensitive);
  simModel.textContent = model;
  simReason.textContent = reason;

  const hasAction = ["open ", "remind", "setting", "wifi", "wi-fi", "http", "sms"].some((k) =>
    lower.includes(k)
  );
  const ragHits = lower.includes("atlas") || lower.includes("maya") || lower.includes("note") ? 2 : 1;
  simSignals.textContent = `words=${words} (${words > 18 ? ">18" : "≤18"}) · indicators=${matchedIndicators.length} · rag_hits=${ragHits}`;

  const tags = [];
  if (lower.includes("atlas") || lower.includes("maya")) {
    simReply.innerHTML =
      'Retrieved from <strong>Long-Term Memory</strong> (92% cosine match): Meeting with Maya Chen on Friday at 15:00 regarding the Project Atlas Kubernetes rollout.';
    tags.push('<span class="tag tag-violet mono">Node: Maya Chen</span>');
    tags.push('<span class="tag tag-cyan mono">Edge: Atlas -[involves]-&gt; Maya Chen</span>');
  } else if (hasAction) {
    simReply.innerHTML =
      '<code>IntentActionParser</code> extracted candidate Android actions with <code>requiresConfirmation = true</code>. Opening <code>ActionConfirmationDialog</code> before execution.';
    tags.push('<span class="tag tag-amber mono">ActionType: OPEN_SETTINGS / CREATE_REMINDER</span>');
    tags.push('<span class="tag tag-emerald mono">Gate: Confirmation Required</span>');
  } else if (privacySensitive || lower.includes("private") || lower.includes("invoice") || lower.includes("screen")) {
    simReply.innerHTML =
      'Screen context processed locally via ML Kit OCR &amp; <code>NovaCore</code>. Zero bytes transmitted to external providers; sensitive packages remain blocked by <code>PrivacyPolicyGuard</code>.';
    tags.push('<span class="tag tag-emerald mono">On-Device Only</span>');
    tags.push('<span class="tag tag-violet mono">AES-256-GCM Storage Option</span>');
  } else if (!isLocal) {
    simReply.innerHTML =
      `Synthesizing "<strong>${escapeHtml(prompt.slice(0, 72))}</strong>" via authorized cloud provider with 128-dim local RAG citations attached over TLS.`;
    tags.push(`<span class="tag tag-cyan mono">Matched: ${escapeHtml(matchedIndicators.join(", ") || "CLOUD_PREFERRED")}</span>`);
    tags.push('<span class="tag tag-emerald mono">Local Fallback Ready</span>');
  } else {
    simReply.innerHTML =
      `Answered "<strong>${escapeHtml(prompt.slice(0, 72))}</strong>" locally via <code>LocalInferenceEngine</code> + Room semantic index.`;
    tags.push('<span class="tag tag-emerald mono">Local RAG Ready</span>');
  }

  simTags.innerHTML = tags.join("");
}

document.querySelectorAll(".policy-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".policy-btn").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    routingMode = btn.getAttribute("data-mode");
    evaluateRouter();
  });
});

document.querySelectorAll(".preset-row .chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    document.querySelectorAll(".preset-row .chip").forEach((c) => c.classList.remove("active"));
    chip.classList.add("active");
    simInput.value = chip.getAttribute("data-prompt");
    flagPrivacy.checked = chip.getAttribute("data-force-private") === "true";
    evaluateRouter();
  });
});

[flagPrivacy, flagOnline, flagAuth].forEach((el) => el.addEventListener("change", evaluateRouter));
simRun.addEventListener("click", evaluateRouter);
simInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter") evaluateRouter();
});
evaluateRouter();

// ---------------------------------------------------------------------------
// 2. Faithful 8 Jetpack Compose Screens Showcase
// ---------------------------------------------------------------------------
const deviceScreen = document.getElementById("device-screen-body");
const screenTabs = document.querySelectorAll(".screen-tab");
const dnavItems = document.querySelectorAll(".dnav-item");

const uiState = {
  screen: "chat",
  showActionDialog: false,
  memorySubTab: "Graph",
  selectedNode: "atlas",
  selectedModelId: "nova-core-offline",
  ocrSelections: new Set(["$450.00", "https://yashab-cyber.github.io/NovaDroid"]),
  tasksDone: new Set(["t1"]),
  permissions: {
    mic: true,
    notifications: true,
    accessibility: false,
    notifListener: true,
    exactAlarms: true
  },
  wipeArmed: false
};

const GRAPH_NODES = {
  atlas: { label: "Project Atlas", type: "project", color: "var(--emerald)", x: 140, y: 78, note: "Kubernetes rollout · pinned long-term" },
  maya: { label: "Maya Chen", type: "person", color: "var(--violet)", x: 52, y: 42, note: "Infra lead · Friday 15:00 sync" },
  k8s: { label: "K8s Cluster", type: "topic", color: "var(--cyan)", x: 228, y: 44, note: "128-dim embedding cluster" },
  web: { label: "github.io/NovaDroid", type: "url", color: "var(--cyan)", x: 220, y: 122, note: "Public website & GitHub Pages" }
};

const MODELS_CATALOG = [
  { id: "nova-core-offline", name: "NovaCore On-Device (Built-in)", meta: "Embedded · Native · 12 MB", local: true },
  { id: "qwen2.5-1.5b-instruct-q4", name: "Qwen 2.5 1.5B Instruct (GGUF)", meta: "1.5B · Q4_K_M · 986 MB", local: true },
  { id: "llama-3.2-3b-instruct-q4", name: "Llama 3.2 3B Instruct (GGUF)", meta: "3B · Q4_K_M · 2,019 MB", local: true },
  { id: "gemma-2-2b-it-q4", name: "Gemma 2 2B Instruct (GGUF)", meta: "2B · Q4_K_M · 1,620 MB", local: true },
  { id: "gpt-4o-mini", name: "OpenAI GPT-4o Mini", meta: "Cloud · reasoning / vision", local: false },
  { id: "claude-3-5-haiku-latest", name: "Anthropic Claude 3.5 Haiku", meta: "Cloud · reasoning / coding", local: false },
  { id: "gemini-2.0-flash", name: "Google Gemini 2.0 Flash", meta: "Cloud · multimodal / fast", local: false }
];

function renderDeviceScreen() {
  switch (uiState.screen) {
    case "chat": {
      deviceScreen.innerHTML = `
        <div class="d-card d-card-highlight">
          <div class="d-header">
            <div class="d-header-left">
              <span class="orb-mini" aria-hidden="true"></span>
              <div>
                <p class="d-title">NovaDroid AI</p>
                <span class="d-sub mono">AUTO · Hybrid Core</span>
              </div>
            </div>
            <span class="tag tag-emerald mono">LOCAL</span>
          </div>
          <div class="d-chips" style="margin-top:8px;">
            <span class="d-chip on">Strict Local Turn</span>
            <span class="d-chip">Offline OFF</span>
          </div>
        </div>
        <div class="d-bubble d-bubble-user">Open Wi-Fi settings and remind me about Atlas at 3 PM.</div>
        <div class="d-bubble d-bubble-ai">
          <div class="d-chips" style="margin-bottom:6px;">
            <span class="tag tag-emerald mono">nova-core-offline · 14 ms</span>
            <span class="tag tag-violet mono">RAG: Project Atlas (92%)</span>
          </div>
          Prepared Android settings navigation and a WorkManager reminder. Review details before authorizing:
          <div>
            <button type="button" class="d-btn-sm" id="d-open-dialog">${uiState.showActionDialog ? "Hide" : "Review"} ActionConfirmationDialog</button>
          </div>
        </div>
        ${
          uiState.showActionDialog
            ? `<div class="d-dialog">
                <strong class="mono" style="color:var(--amber);">Confirm Android Action</strong>
                <div class="d-chips" style="margin:6px 0;">
                  <span class="tag tag-cyan mono">OPEN_SETTINGS</span>
                  <span class="tag tag-emerald mono">RISK: LOW</span>
                </div>
                <div>Target: <code>android.settings.WIFI_SETTINGS</code></div>
                <div class="d-dialog-actions">
                  <button type="button" class="d-btn-sm" id="d-dismiss-dialog">Cancel</button>
                  <button type="button" class="d-btn-sm" id="d-confirm-dialog">Authorize &amp; Run</button>
                </div>
              </div>`
            : ""
        }
      `;
      const toggleBtn = document.getElementById("d-open-dialog");
      if (toggleBtn) {
        toggleBtn.addEventListener("click", () => {
          uiState.showActionDialog = !uiState.showActionDialog;
          renderDeviceScreen();
        });
      }
      ["d-dismiss-dialog", "d-confirm-dialog"].forEach((id) => {
        const el = document.getElementById(id);
        if (el) {
          el.addEventListener("click", () => {
            uiState.showActionDialog = false;
            renderDeviceScreen();
          });
        }
      });
      break;
    }

    case "memory": {
      const activeNode = GRAPH_NODES[uiState.selectedNode];
      deviceScreen.innerHTML = `
        <div class="d-header">
          <div>
            <p class="d-title">Memory Center</p>
            <span class="d-sub">128-dim cosine RAG + KnowledgeGraphCanvas</span>
          </div>
          <span class="tag tag-violet mono">AES-256</span>
        </div>
        <div class="d-subtabs">
          ${["All", "Long", "Short", "Graph"]
            .map(
              (tab) =>
                `<button type="button" class="d-subtab ${uiState.memorySubTab === tab ? "active" : ""}" data-memtab="${tab}">${tab}</button>`
            )
            .join("")}
        </div>
        ${
          uiState.memorySubTab === "Graph"
            ? `<div class="d-graph-box">
                <svg class="d-graph-svg" viewBox="0 0 280 155" aria-label="Knowledge graph nodes and edges">
                  <line x1="140" y1="78" x2="52" y2="42" stroke="var(--outline)" stroke-width="2" />
                  <line x1="140" y1="78" x2="228" y2="44" stroke="var(--outline)" stroke-width="2" />
                  <line x1="140" y1="78" x2="220" y2="122" stroke="var(--outline)" stroke-width="2" />
                  ${Object.entries(GRAPH_NODES)
                    .map(([id, n]) => {
                      const sel = id === uiState.selectedNode;
                      return `
                        <g class="d-graph-node" data-node="${id}">
                          ${sel ? `<circle cx="${n.x}" cy="${n.y}" r="20" fill="${n.color}" opacity="0.22" />` : ""}
                          <circle cx="${n.x}" cy="${n.y}" r="${sel ? 12 : 9}" fill="${n.color}" />
                          <text x="${n.x}" y="${n.y + 22}" text-anchor="middle" fill="var(--text)" font-size="9" font-family="JetBrains Mono, monospace">${n.label}</text>
                        </g>
                      `;
                    })
                    .join("")}
                </svg>
                <div class="d-list-item" style="margin-top:6px;">
                  <div>
                    <strong>${activeNode.label}</strong>
                    <span class="mono">${activeNode.type} · ${activeNode.note}</span>
                  </div>
                  <span class="tag tag-cyan mono">tap node</span>
                </div>
              </div>`
            : `<div class="d-list-item">
                <div><strong>Project Atlas Rollout</strong><span>Long-Term · Pinned · AES-256 encrypted</span></div>
                <span class="tag tag-emerald mono">0.94</span>
              </div>
              <div class="d-list-item">
                <div><strong>Maya Chen · Infra Sync</strong><span>Long-Term · Graph entity: person</span></div>
                <span class="tag tag-violet mono">0.89</span>
              </div>
              <div class="d-list-item">
                <div><strong>Session Context (24h TTL)</strong><span>Short-Term · Ephemeral working window</span></div>
                <span class="tag tag-cyan mono">TTL 19h</span>
              </div>`
        }
        <div class="d-list-item">
          <div><strong>Portable Export</strong><span>Markdown or JSON via Android Share Sheet</span></div>
          <span class="tag tag-emerald mono">Ready</span>
        </div>
      `;
      deviceScreen.querySelectorAll("[data-memtab]").forEach((btn) => {
        btn.addEventListener("click", () => {
          uiState.memorySubTab = btn.getAttribute("data-memtab");
          renderDeviceScreen();
        });
      });
      deviceScreen.querySelectorAll("[data-node]").forEach((node) => {
        node.addEventListener("click", () => {
          uiState.selectedNode = node.getAttribute("data-node");
          renderDeviceScreen();
        });
      });
      break;
    }

    case "screen": {
      const entities = ["$450.00", "2026-12-15", "https://yashab-cyber.github.io/NovaDroid"];
      deviceScreen.innerHTML = `
        <div class="d-card d-card-highlight">
          <div class="d-header">
            <div>
              <p class="d-title">Screen Intelligence</p>
              <span class="d-sub">On-demand MediaProjection + ML Kit OCR</span>
            </div>
            <span class="tag tag-emerald mono">CONSENT ON</span>
          </div>
          <div class="d-chips" style="margin-top:8px;">
            <span class="tag tag-cyan mono">isPassword == true skipped</span>
            <span class="tag tag-amber mono">Cloud Upload: OFF</span>
          </div>
        </div>
        <div class="d-card">
          <div class="d-sub mono" style="margin-bottom:6px;">PrivacyPolicyGuard Blocked Keywords</div>
          <div class="d-chips">
            <span class="d-chip">1password</span>
            <span class="d-chip">bitwarden</span>
            <span class="d-chip">bank</span>
            <span class="d-chip">wallet</span>
            <span class="d-chip">authenticator</span>
          </div>
        </div>
        <div class="d-card">
          <div class="d-sub mono" style="margin-bottom:6px;">Extracted OCR Entities (Tap to Select)</div>
          <div style="display:flex;flex-direction:column;gap:6px;">
            ${entities
              .map((ent) => {
                const active = uiState.ocrSelections.has(ent);
                return `<button type="button" class="d-list-item d-interactive-item ${active ? "active-item" : ""}" data-ocr="${ent}">
                  <div><strong class="mono">${ent}</strong><span>ML Kit offline entity</span></div>
                  <span class="tag ${active ? "tag-emerald" : "tag-cyan"} mono">${active ? "Saved" : "Select"}</span>
                </button>`;
              })
              .join("")}
          </div>
        </div>
      `;
      deviceScreen.querySelectorAll("[data-ocr]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const val = btn.getAttribute("data-ocr");
          if (uiState.ocrSelections.has(val)) uiState.ocrSelections.delete(val);
          else uiState.ocrSelections.add(val);
          renderDeviceScreen();
        });
      });
      break;
    }

    case "automation": {
      deviceScreen.innerHTML = `
        <div class="d-header">
          <div>
            <p class="d-title">Automation Center</p>
            <span class="d-sub">9 ActionTypes · Mandatory ActionConfirmationDialog</span>
          </div>
          <span class="tag tag-amber mono">GATED</span>
        </div>
        <div class="d-chips">
          <span class="d-chip on mono">OPEN_APP</span>
          <span class="d-chip mono">OPEN_SETTINGS</span>
          <span class="d-chip mono">CREATE_REMINDER</span>
          <span class="d-chip mono">DRAFT_MESSAGE</span>
          <span class="d-chip mono">MULTI_STEP_WORKFLOW</span>
        </div>
        <div class="d-list-item">
          <div><strong>Open Android Wi-Fi Settings</strong><span class="mono">OPEN_SETTINGS · com.android.settings</span></div>
          <span class="tag tag-emerald mono">LOW</span>
        </div>
        <div class="d-list-item">
          <div><strong>Schedule ReminderWorker (30m)</strong><span class="mono">CREATE_REMINDER · WorkManager</span></div>
          <span class="tag tag-amber mono">MEDIUM</span>
        </div>
        <div class="d-list-item">
          <div><strong>Morning Focus Workflow (3 steps)</strong><span class="mono">MULTI_STEP_WORKFLOW · Room audited</span></div>
          <span class="tag tag-crimson mono">SENSITIVE</span>
        </div>
      `;
      break;
    }

    case "models": {
      deviceScreen.innerHTML = `
        <div class="d-header">
          <div>
            <p class="d-title">AI Model Manager</p>
            <span class="d-sub">LocalModelRegistry.kt · SHA-256 GGUF</span>
          </div>
          <span class="tag tag-cyan mono">Tap to activate</span>
        </div>
        <div style="display:flex;flex-direction:column;gap:6px;">
          ${MODELS_CATALOG.map((m) => {
            const active = m.id === uiState.selectedModelId;
            return `<button type="button" class="d-list-item d-interactive-item ${active ? "active-item" : ""}" data-model="${m.id}">
              <div>
                <strong>${m.name}</strong>
                <span class="mono">${m.meta}</span>
              </div>
              <span class="tag ${active ? "tag-emerald" : m.local ? "tag-violet" : "tag-cyan"} mono">${active ? "ACTIVE" : m.local ? "LOCAL" : "CLOUD"}</span>
            </button>`;
          }).join("")}
        </div>
      `;
      deviceScreen.querySelectorAll("[data-model]").forEach((btn) => {
        btn.addEventListener("click", () => {
          uiState.selectedModelId = btn.getAttribute("data-model");
          renderDeviceScreen();
        });
      });
      break;
    }

    case "projects": {
      const tasks = [
        { id: "t1", title: "Verify TLS 1.3 on NovaDroid Pages", priority: "CRITICAL", badge: "tag-crimson" },
        { id: "t2", title: "Benchmark Qwen 2.5 1.5B Q4_K_M latency", priority: "HIGH", badge: "tag-amber" },
        { id: "t3", title: "Export Knowledge Graph backup (JSON)", priority: "MEDIUM", badge: "tag-cyan" }
      ];
      deviceScreen.innerHTML = `
        <div class="d-header">
          <div>
            <p class="d-title">Project &amp; Task Manager</p>
            <span class="d-sub">Room ProjectEntity + WorkManager 30m alerts</span>
          </div>
          <span class="tag tag-emerald mono">Offline Ready</span>
        </div>
        ${tasks
          .map((t) => {
            const done = uiState.tasksDone.has(t.id);
            return `<button type="button" class="d-list-item d-interactive-item ${done ? "active-item" : ""}" data-task="${t.id}">
              <div>
                <strong style="${done ? "text-decoration:line-through;opacity:0.7;" : ""}">${t.title}</strong>
                <span class="mono">ReminderWorker · ${done ? "Completed" : "Scheduled in 30m"}</span>
              </div>
              <span class="tag ${t.badge} mono">${t.priority}</span>
            </button>`;
          })
          .join("")}
      `;
      deviceScreen.querySelectorAll("[data-task]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const id = btn.getAttribute("data-task");
          if (uiState.tasksDone.has(id)) uiState.tasksDone.delete(id);
          else uiState.tasksDone.add(id);
          renderDeviceScreen();
        });
      });
      break;
    }

    case "privacy": {
      const perms = [
        ["mic", "Microphone (SpeechRecognizer)"],
        ["notifications", "POST_NOTIFICATIONS"],
        ["accessibility", "Accessibility Inspection (Armed Only)"],
        ["notifListener", "NotificationListenerService"],
        ["exactAlarms", "WorkManager Reminders"]
      ];
      deviceScreen.innerHTML = `
        <div class="d-header">
          <div>
            <p class="d-title">Settings &amp; Privacy</p>
            <span class="d-sub">PermissionAuditor + EncryptedSharedPreferences</span>
          </div>
          <span class="tag tag-emerald mono">AES-256</span>
        </div>
        <div style="display:flex;flex-direction:column;gap:6px;">
          ${perms
            .map(([key, label]) => {
              const on = uiState.permissions[key];
              return `<button type="button" class="d-list-item d-interactive-item" data-perm="${key}">
                <div><strong>${label}</strong><span class="mono">Tap to preview state</span></div>
                <span class="tag ${on ? "tag-emerald" : "tag-amber"} mono">${on ? "GRANTED" : "OFF"}</span>
              </button>`;
            })
            .join("")}
        </div>
        <div class="d-list-item" style="border-color:var(--crimson-soft);">
          <div><strong>LocalDataWiper</strong><span>Clears 10 Room tables, DataStore, keys &amp; GGUFs</span></div>
          <button type="button" class="d-btn-sm" id="d-wipe-btn" style="margin-top:0;border-color:var(--crimson);color:var(--crimson);background:var(--crimson-soft);">
            ${uiState.wipeArmed ? "Confirm Wipe?" : "Wipe Local"}
          </button>
        </div>
      `;
      deviceScreen.querySelectorAll("[data-perm]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const k = btn.getAttribute("data-perm");
          uiState.permissions[k] = !uiState.permissions[k];
          renderDeviceScreen();
        });
      });
      const wipeBtn = document.getElementById("d-wipe-btn");
      if (wipeBtn) {
        wipeBtn.addEventListener("click", () => {
          uiState.wipeArmed = !uiState.wipeArmed;
          renderDeviceScreen();
        });
      }
      break;
    }

    case "activity": {
      deviceScreen.innerHTML = `
        <div class="d-header">
          <div>
            <p class="d-title">System Activity</p>
            <span class="d-sub">ConnectivityMonitor + /ws/assistant</span>
          </div>
          <span class="tag tag-emerald mono">WS LIVE</span>
        </div>
        <div class="d-card">
          <div class="d-header">
            <strong style="font-size:0.78rem;">Local vs Cloud Inference Split</strong>
            <span class="mono" style="font-size:0.74rem;color:var(--emerald);">84% LOCAL</span>
          </div>
          <div class="d-progress"><span style="width:84%;"></span></div>
          <div class="d-sub mono" style="margin-top:6px;">Room DB: 10 entities · Avg local latency: 14 ms</div>
        </div>
        <div class="d-list-item">
          <div><strong>HybridAiRouter · LOCAL</strong><span class="mono">nova-core-offline · 2 RAG hits</span></div>
          <span class="tag tag-emerald mono">OK</span>
        </div>
        <div class="d-list-item">
          <div><strong>ScreenIntelligenceEngine</strong><span class="mono">Excluded app com.bank.app skipped</span></div>
          <span class="tag tag-amber mono">BLOCKED</span>
        </div>
        <div class="d-list-item">
          <div><strong>AutomationEngine</strong><span class="mono">OPEN_SETTINGS authorized by user</span></div>
          <span class="tag tag-cyan mono">AUDITED</span>
        </div>
      `;
      break;
    }
  }
}

function selectScreen(screenKey) {
  uiState.screen = screenKey;
  screenTabs.forEach((tab) => {
    const active = tab.getAttribute("data-screen") === screenKey;
    tab.classList.toggle("active", active);
    tab.setAttribute("aria-selected", String(active));
  });
  const navKey = ["chat", "memory", "screen", "automation"].includes(screenKey) ? screenKey : "models";
  dnavItems.forEach((item) => {
    item.classList.toggle("active", item.getAttribute("data-dnav") === navKey);
  });
  renderDeviceScreen();
}

screenTabs.forEach((tab) => {
  tab.addEventListener("click", () => selectScreen(tab.getAttribute("data-screen")));
});

dnavItems.forEach((item) => {
  item.addEventListener("click", () => selectScreen(item.getAttribute("data-dnav")));
});

selectScreen("chat");

// ---------------------------------------------------------------------------
// 3. 14-Module Android Architecture Explorer (Real Repo Packages)
// ---------------------------------------------------------------------------
const MODULES = [
  {
    id: ":app",
    pkg: "com.novadroid.app",
    summary: "Application entry point (NovaDroidApp), adaptive NavigationBar/NavigationRail shell (MainActivity), 3-step Onboarding, Chat, Memory, Screen Intelligence, and Automation UIs.",
    classes: ["MainActivity", "HomeChatScreen", "MemoryCenterScreen", "ScreenIntelligenceScreen", "AutomationCenterScreen"]
  },
  {
    id: ":ai-engine",
    pkg: "com.novadroid.aiengine",
    summary: "6-step HybridAiRouter decision logic, RAG context prompt synthesis, latency/token telemetry logging, automatic local fallback, and IntentActionParser.",
    classes: ["HybridAiRouter", "IntentActionParser", "RoutingDecision"]
  },
  {
    id: ":local-models",
    pkg: "com.novadroid.localmodels",
    summary: "On-device model catalog (NovaCore, Qwen 2.5, Llama 3.2, Gemma 2), streaming OkHttp GGUF ModelDownloadManager with SHA-256 verification, and LocalInferenceEngine.",
    classes: ["LocalModelRegistry", "ModelDownloadManager", "LocalInferenceEngine"]
  },
  {
    id: ":cloud-ai",
    pkg: "com.novadroid.cloudai",
    summary: "Reads encrypted credentials from :security and orchestrates OpenAI, Anthropic, Gemini, or self-hosted FastAPI backend proxy responses.",
    classes: ["CloudAiOrchestrator", "CloudProviderKind"]
  },
  {
    id: ":memory",
    pkg: "com.novadroid.memory",
    summary: "Generates normalized 128-dimensional local embeddings, maintains entity-relation Knowledge Graphs, and runs hybrid semantic + lexical RAG search with Markdown/JSON export.",
    classes: ["EmbeddingEngine", "KnowledgeGraphEngine", "MemoryRepository"]
  },
  {
    id: ":screen-intelligence",
    pkg: "com.novadroid.screenintel",
    summary: "Consent-gated foreground MediaProjection capture, ML Kit on-device OCR, and armed-only NovaAccessibilityService that ignores isPassword nodes.",
    classes: ["ScreenCaptureService", "NovaAccessibilityService", "ScreenIntelligenceEngine"]
  },
  {
    id: ":automation",
    pkg: "com.novadroid.automation",
    summary: "Executes confirmed Android intents (apps, Settings, WorkManager ReminderWorker, URLs, share/clipboard, SMS drafts, multi-step WorkflowPlan) and Notification access.",
    classes: ["AutomationEngine", "ReminderWorker", "NovaNotificationListenerService"]
  },
  {
    id: ":voice",
    pkg: "com.novadroid.voice",
    summary: "Android SpeechRecognizer voice capture, configurable TextToSpeech rate/pitch with instant barge-in interrupt(), and opt-in wake-phrase stripping.",
    classes: ["SpeechToTextManager", "TextToSpeechManager", "VoiceConversationController"]
  },
  {
    id: ":security",
    pkg: "com.novadroid.security",
    summary: "Android Keystore AES-256-GCM encryption, EncryptedSharedPreferences credential vault, PrivacyPolicyGuard package exclusions, and PermissionAuditor.",
    classes: ["CryptoManager", "SecureCredentialStore", "PrivacyPolicyGuard", "PermissionAuditor"]
  },
  {
    id: ":database",
    pkg: "com.novadroid.database",
    summary: "Room NovaDatabase with 10 SQLite entities & DAOs, Jetpack Preferences DataStore, and LocalDataWiper for complete device wipe.",
    classes: ["NovaDatabase", "NovaPreferencesDataStore", "LocalDataWiper"]
  },
  {
    id: ":networking",
    pkg: "com.novadroid.networking",
    summary: "OkHttp 4.12 TLS transport, ConnectivityMonitor, provider clients (OpenAI/Anthropic/Gemini/Ollama), and NovaBackendClient REST + WebSocket client.",
    classes: ["ConnectivityMonitor", "CloudApiClients", "NovaBackendClient"]
  },
  {
    id: ":ui-components",
    pkg: "com.novadroid.uicomponents",
    summary: "Obsidian Neural & Luminous Quartz Material 3 theme tokens, NovaDroidLogo, NeuralPulseOrb, ActionConfirmationDialog, and KnowledgeGraphCanvas.",
    classes: ["NovaDroidTheme", "NovaDroidLogo", "ActionConfirmationDialog", "KnowledgeGraphCanvas"]
  },
  {
    id: ":feature-settings",
    pkg: "com.novadroid.featuresettings",
    summary: "Feature screens and Hilt ViewModels for AI Model Manager, Project & Task Manager, Settings & Privacy, and System Activity Dashboard.",
    classes: ["ModelManagerScreen", "ProjectManagerScreen", "SettingsPrivacyScreen", "SystemActivityScreen"]
  },
  {
    id: ":core",
    pkg: "com.novadroid.core",
    summary: "Shared immutable Kotlin domain models (RoutingMode, ActionType, MemoryItem, ProposedAction), AppResult, DispatcherProvider, and TextUtils.",
    classes: ["DomainModels", "AppResult", "DispatcherProvider", "TextUtils"]
  }
];

const moduleGrid = document.getElementById("module-grid");
const moduleDetail = document.getElementById("module-detail");
let activeModuleId = ":ai-engine";

function renderModules() {
  moduleGrid.innerHTML = MODULES.map(
    (m) =>
      `<button type="button" class="mod-btn mono ${m.id === activeModuleId ? "active" : ""}" role="tab" aria-selected="${
        m.id === activeModuleId
      }" data-mod="${m.id}">${m.id}</button>`
  ).join("");

  const current = MODULES.find((m) => m.id === activeModuleId) || MODULES[0];
  moduleDetail.innerHTML = `
    <div class="module-detail-head">
      <h3 class="mono">${current.id}</h3>
      <span class="tag tag-cyan mono">${current.pkg}</span>
    </div>
    <p>${current.summary}</p>
    <div class="trace-tags">
      ${current.classes.map((c) => `<span class="tag tag-violet mono">${c}</span>`).join("")}
    </div>
  `;

  moduleGrid.querySelectorAll("[data-mod]").forEach((btn) => {
    btn.addEventListener("click", () => {
      activeModuleId = btn.getAttribute("data-mod");
      renderModules();
    });
  });
}

renderModules();

// ---------------------------------------------------------------------------
// 4. Tabbed Build & Run Snippets
// ---------------------------------------------------------------------------
const BUILD_SNIPPETS = {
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
# WebSocket hub: ws://localhost:8000/ws/assistant`
};

const buildCodeBlock = document.getElementById("build-code-block");
const buildCopy = document.getElementById("build-copy");
let currentBuildKey = "android";

document.querySelectorAll(".build-tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    currentBuildKey = tab.getAttribute("data-build");
    document.querySelectorAll(".build-tab").forEach((t) => {
      const active = t === tab;
      t.classList.toggle("active", active);
      t.setAttribute("aria-selected", String(active));
    });
    buildCodeBlock.innerHTML = `<code>${escapeHtml(BUILD_SNIPPETS[currentBuildKey])}</code>`;
  });
});

buildCopy.addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(BUILD_SNIPPETS[currentBuildKey]);
    const orig = buildCopy.textContent;
    buildCopy.textContent = "Copied";
    setTimeout(() => {
      buildCopy.textContent = orig;
    }, 1500);
  } catch {
    buildCopy.textContent = "Select & Copy";
  }
});
