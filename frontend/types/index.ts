export type Severity = "critical" | "high" | "medium" | "low" | "informational";

export interface User {
  id: string;
  organization_id: string;
  email: string;
  full_name: string;
  role: "owner" | "admin" | "analyst" | "viewer";
  mfa_enabled: boolean;
  is_active: boolean;
  organization_name: string;
  created_at: string;
}

export interface Project {
  id: string;
  name: string;
  description: string;
  environment: string;
  is_archived: boolean;
  assessment_count: number;
  created_at: string;
}

export interface AssessmentSummary {
  id: string;
  project_id: string;
  name: string;
  objective: string;
  primary_target: string;
  stage: string;
  status: string;
  intensity: string;
  authorization_confirmed: boolean;
  authorization_statement: string;
  authorized_by: string;
  counts?: { findings?: number; assets?: number };
  plan?: Record<string, unknown>;
  analysis_summary?: {
    mode?: string;
    llm_configured?: boolean;
    narrative?: string;
    severity_counts?: Record<string, number>;
    total_findings?: number;
  };
  created_at: string;
  updated_at: string;
}

export interface Finding {
  id: string;
  assessment_id?: string;
  title: string;
  severity: Severity;
  cvss_score: number;
  cvss_vector?: string;
  confidence: string;
  validation_status: string;
  remediation_status: string;
  affected_asset: string;
  affected_endpoint: string;
  cwe_id?: string | null;
  cve_id?: string | null;
  in_cisa_kev?: boolean;
  source_tool: string;
  description: string;
  impact: string;
  safe_reproduction: string;
  remediation: string;
  references?: string[];
  evidence?: Array<{
    id: string;
    evidence_type: string;
    title: string;
    content: string;
    sha256?: string;
    created_at?: string;
  }>;
  remediation_tasks?: Array<{
    id: string;
    title: string;
    notes: string;
    status: string;
    due_date?: string | null;
  }>;
}

export interface ToolRecord {
  tool_id: string;
  name: string;
  category: string;
  description: string;
  execution_kind: string;
  version: string;
  installed: boolean;
  install_status: string;
  binary_path: string | null;
  status_detail: string;
  risk_level: string;
  requires_approval: boolean;
  timeout_seconds: number;
  max_memory_mb: number;
  scope_restrictions: string;
  execution_requirements: string;
  safe_defaults_note: string;
}

export interface AssessmentDetail extends AssessmentSummary {
  scope: {
    exclusions: string[];
    allowed_ports: number[];
    max_requests_per_min: number;
    allow_active_scanning: boolean;
    allow_subdomains: boolean;
    allow_local_targets: boolean;
    validated: boolean;
    validation_notes: string;
    targets: Array<{
      id: string;
      target_type: string;
      value: string;
      notes: string;
      verified: boolean;
      verification_detail: string;
    }>;
  };
  assets: Array<{
    id: string;
    asset_type: string;
    hostname: string;
    url: string | null;
    status_code: number | null;
    title: string | null;
    discovery_source: string;
  }>;
  subdomains: Array<{ id: string; hostname: string; source: string; in_scope: boolean }>;
  ips: Array<{ id: string; address: string; ip_version: number; hostname: string | null }>;
  services: Array<{
    id: string;
    ip_address: string;
    port: number;
    protocol: string;
    state: string;
    service_name: string;
    product: string;
    version: string;
  }>;
  technologies: Array<{
    id: string;
    name: string;
    category: string;
    version: string;
    confidence: number;
    evidence: string;
  }>;
  findings: Finding[];
  evidence: Array<{
    id: string;
    finding_id: string | null;
    evidence_type: string;
    title: string;
    content: string;
    sha256: string | null;
    created_at: string;
  }>;
  tool_executions: Array<{
    id: string;
    tool_id: string;
    target: string;
    status: string;
    risk_level: string;
    argv_preview: string;
    stdout_preview: string;
    stderr_preview: string;
    exit_code: number | null;
    duration_ms: number | null;
    error_message: string | null;
    created_at: string;
  }>;
  agent_executions: Array<{
    id: string;
    agent_key: string;
    stage: string;
    status: string;
    reasoning: string;
    error_message: string | null;
    created_at: string;
  }>;
  approvals: Array<{
    id: string;
    action_type: string;
    risk_level: string;
    title: string;
    rationale: string;
    status: string;
    payload: Record<string, unknown>;
    decision_note: string;
    created_at: string;
  }>;
  activity_logs: Array<{
    id: string;
    action: string;
    status: string;
    details: Record<string, unknown>;
    created_at: string;
  }>;
}

export interface DashboardSummary {
  total_assessments: number;
  active_assessments: number;
  completed_assessments: number;
  total_assets: number;
  vulnerabilities: Record<Severity, number>;
  total_vulnerabilities: number;
  recent_assessments: Array<{
    id: string;
    name: string;
    primary_target: string;
    stage: string;
    status: string;
    intensity: string;
    created_at: string;
  }>;
  recent_activities: Array<{
    id: string;
    action: string;
    resource_type: string;
    status: string;
    created_at: string;
  }>;
}
