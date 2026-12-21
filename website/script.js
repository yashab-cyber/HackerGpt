const WORKFLOW_STAGES = [
  {
    num: 1,
    name: "Initialized",
    summary: "Project, assessment objective, primary target, intensity level, and explicit written authorization attestation are persisted in the database.",
    guard: "Authorization checkbox + statement (>= 10 chars)",
    output: "Assessment + AssessmentScope + AuditLog",
  },
  {
    num: 2,
    name: "Scope Validated",
    summary: "ScopeValidator checks exact hostnames, dot-bounded wildcards, bounded CIDRs (/24+ IPv4), exclusion precedence, and SSRF/cloud-metadata policy.",
    guard: "Exclusions override allowlist; metadata IPs blocked",
    output: "Verified AuthorizedTarget records",
  },
  {
    num: 3,
    name: "Reconnaissance",
    summary: "Runs passive DNS enumeration, HTTP header/cookie/CORS inspection, TLS certificate/SAN checks, and Wappalyzer-compatible technology fingerprinting.",
    guard: "GET-only HTTP with scope-checked redirect hops",
    output: "Asset, Subdomain, IPAddress, Technology rows",
  },
  {
    num: 4,
    name: "Planning",
    summary: "Generates a structured step-by-step assessment plan listing each selected agent, tool availability status, risk classification, and rationale.",
    guard: "Live binary probe checks prevent phantom steps",
    output: "Persisted JSON plan in Assessment.plan_json",
  },
  {
    num: 5,
    name: "Awaiting Approval",
    summary: "Active or intrusive testing pauses automatically and creates an ApprovalRequest plus notification until an authorized analyst approves or rejects.",
    guard: "Hard gate — active tools return blocked if unapproved",
    output: "ApprovalRequest (pending → approved / rejected)",
  },
  {
    num: 6,
    name: "Security Testing",
    summary: "Approved tools run via allowlisted create_subprocess_exec with CPU/FD/memory limits, timeouts, artifact persistence, and live WebSocket streaming.",
    guard: "No shell=True; emergency SIGKILL cancel hook",
    output: "ToolExecution records + stored raw artifacts",
  },
  {
    num: 7,
    name: "AI Analysis",
    summary: "Deduplicates findings by SHA-256 fingerprint, enriches MITRE CWE metadata and cached CISA KEV status, and produces risk synthesis.",
    guard: "Untrusted data isolated in <untrusted_data> tags",
    output: "LLM narrative or local deterministic analysis",
  },
  {
    num: 8,
    name: "Safe Validation",
    summary: "Re-verifies headers, disclosure banners, and TLS posture non-destructively against the authorized target. Ambiguous items require manual review.",
    guard: "Never sends payloads or modifies target data",
    output: "confirmed / false_positive / manual_review_required",
  },
  {
    num: 9,
    name: "Reporting & Remediation",
    summary: "Exports verifiable PDF, HTML, JSON, and CSV deliverables, tracks remediation task lifecycles, and compares findings across historical runs.",
    guard: "Jinja2 autoescaping + SHA-256 artifact checksums",
    output: "Report artifacts + RemediationTask tracking",
  },
];

const TOOLS = [
  { id: "dns_recon", cat: "recon", kind: "Built-in Python", risk: "passive", approval: "No", defaults: "Read-only DNS + SPF/DMARC checks" },
  { id: "http_probe", cat: "web", kind: "Built-in Python", risk: "low", approval: "No", defaults: "GET only, scope-checked redirects, headers/cookies/tech" },
  { id: "tls_inspect", cat: "tls", kind: "Built-in Python", risk: "passive", approval: "No", defaults: "Single TLS handshake & certificate metadata" },
  { id: "subfinder", cat: "recon", kind: "CLI Binary", risk: "passive", approval: "No", defaults: "-silent passive OSINT queries" },
  { id: "amass", cat: "recon", kind: "CLI Binary", risk: "passive", approval: "No", defaults: "enum -passive only" },
  { id: "theharvester", cat: "recon", kind: "CLI Binary", risk: "passive", approval: "No", defaults: "Passive public search sources" },
  { id: "pd_httpx", cat: "recon", kind: "CLI Binary", risk: "low", approval: "No", defaults: "Verified via -version banner (not Python httpx CLI)" },
  { id: "testssl", cat: "tls", kind: "CLI Binary", risk: "low", approval: "No", defaults: "JSON output, conservative TLS checks" },
  { id: "nmap", cat: "network", kind: "CLI Binary", risk: "active", approval: "Required", defaults: "-sT -Pn -T3 --version-light -oX - (DTD-safe XML)" },
  { id: "nikto", cat: "web", kind: "CLI Binary", risk: "active", approval: "Required", defaults: "-Tuning 2 (misconfig/info), maxtime capped" },
  { id: "nuclei", cat: "web", kind: "CLI Binary", risk: "active", approval: "Required", defaults: "Non-destructive tags only; excludes exploit/dos/fuzz/rce" },
  { id: "owasp_zap", cat: "web", kind: "CLI Binary", risk: "active", approval: "Required", defaults: "Baseline passive checks only" },
  { id: "masscan", cat: "network", kind: "CLI Binary", risk: "intrusive", approval: "Required", defaults: "Rate strictly capped <= 500 pps, CIDR <= /24" },
];

// Mobile nav toggle
const menuToggle = document.getElementById("menuToggle");
const navLinks = document.getElementById("navLinks");
if (menuToggle && navLinks) {
  menuToggle.addEventListener("click", () => {
    const open = navLinks.classList.toggle("open");
    menuToggle.setAttribute("aria-expanded", String(open));
  });
  navLinks.querySelectorAll("a").forEach((a) => {
    a.addEventListener("click", () => navLinks.classList.remove("open"));
  });
}

// Workflow stepper
const stepper = document.getElementById("workflowStepper");
const stageDetail = document.getElementById("stageDetail");

function renderStage(idx) {
  const st = WORKFLOW_STAGES[idx];
  stepper.querySelectorAll(".step-btn").forEach((btn, i) => {
    btn.classList.toggle("active", i === idx);
    btn.setAttribute("aria-selected", String(i === idx));
  });
  stageDetail.innerHTML = `
    <h3>Stage ${st.num}: ${st.name}</h3>
    <p>${st.summary}</p>
    <div class="stage-meta">
      <span><strong>Guardrail:</strong> ${st.guard}</span>
      <span><strong>Output:</strong> ${st.output}</span>
    </div>
  `;
}

if (stepper && stageDetail) {
  WORKFLOW_STAGES.forEach((st, idx) => {
    const btn = document.createElement("button");
    btn.className = "step-btn";
    btn.setAttribute("role", "tab");
    btn.textContent = `${st.num}. ${st.name}`;
    btn.addEventListener("click", () => renderStage(idx));
    stepper.appendChild(btn);
  });
  renderStage(0);
}

// Tool table filter
const tbody = document.getElementById("toolTableBody");
function renderTools(filter) {
  if (!tbody) return;
  const rows = filter === "all" ? TOOLS : TOOLS.filter((t) => t.risk === filter);
  tbody.innerHTML = rows
    .map(
      (t) => `
      <tr>
        <td><code>${t.id}</code></td>
        <td style="text-transform:capitalize;color:#8ea0b5">${t.cat}</td>
        <td>${t.kind}</td>
        <td><span class="badge ${t.risk}">${t.risk}</span></td>
        <td style="font-family:var(--mono);font-size:12px;color:${t.approval === "Required" ? "#fcd34d" : "#6ee7b7"}">${t.approval}</td>
        <td style="color:#a9bbd0">${t.defaults}</td>
      </tr>`
    )
    .join("");
}

document.querySelectorAll("#toolFilters .filter-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll("#toolFilters .filter-btn").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    renderTools(btn.dataset.filter || "all");
  });
});
renderTools("all");

// Deploy tabs
document.querySelectorAll(".tab-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    const target = btn.dataset.tab;
    document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".code-panel").forEach((p) => p.classList.remove("active"));
    btn.classList.add("active");
    document.getElementById(`tab-${target}`)?.classList.add("active");
  });
});

// Copy buttons
document.querySelectorAll(".copy-btn").forEach((btn) => {
  btn.addEventListener("click", async () => {
    const id = btn.dataset.copy;
    const text = document.getElementById(id)?.innerText || "";
    try {
      await navigator.clipboard.writeText(text);
      const orig = btn.textContent;
      btn.textContent = "Copied";
      setTimeout(() => {
        btn.textContent = orig;
      }, 1500);
    } catch {
      btn.textContent = "Failed";
    }
  });
});
