-- NovaDroid Production PostgreSQL Schema
-- Compatible with PostgreSQL 15+ (and optional pgvector extension)

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

CREATE TABLE IF NOT EXISTS conversations (
    id VARCHAR(64) PRIMARY KEY,
    title VARCHAR(255) NOT NULL DEFAULT 'New Conversation',
    routing_mode VARCHAR(32) NOT NULL DEFAULT 'auto',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS chat_messages (
    id VARCHAR(64) PRIMARY KEY,
    conversation_id VARCHAR(64) NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    role VARCHAR(24) NOT NULL CHECK (role IN ('user', 'assistant', 'system')),
    content TEXT NOT NULL,
    model_used VARCHAR(128) NOT NULL DEFAULT 'offline-nova-core',
    route_target VARCHAR(32) NOT NULL DEFAULT 'local',
    memory_ids_json TEXT NOT NULL DEFAULT '[]',
    proposed_actions_json TEXT NOT NULL DEFAULT '[]',
    latency_ms INTEGER NOT NULL DEFAULT 0,
    tokens_used INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_chat_messages_conv ON chat_messages(conversation_id, created_at);

CREATE TABLE IF NOT EXISTS memories (
    id VARCHAR(64) PRIMARY KEY,
    layer VARCHAR(24) NOT NULL CHECK (layer IN ('short_term', 'long_term')),
    category VARCHAR(64) NOT NULL DEFAULT 'fact',
    title VARCHAR(255) NOT NULL,
    content TEXT NOT NULL,
    summary TEXT NOT NULL DEFAULT '',
    source_type VARCHAR(32) NOT NULL DEFAULT 'conversation',
    importance DOUBLE PRECISION NOT NULL DEFAULT 0.5 CHECK (importance >= 0.0 AND importance <= 1.0),
    pinned BOOLEAN NOT NULL DEFAULT FALSE,
    encrypted_at_rest BOOLEAN NOT NULL DEFAULT FALSE,
    consent_verified BOOLEAN NOT NULL DEFAULT TRUE,
    embedding_json TEXT NOT NULL DEFAULT '[]',
    tags_json TEXT NOT NULL DEFAULT '[]',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ NULL
);
CREATE INDEX IF NOT EXISTS idx_memories_layer_updated ON memories(layer, updated_at DESC);
CREATE INDEX IF NOT EXISTS idx_memories_category ON memories(category);

CREATE TABLE IF NOT EXISTS knowledge_nodes (
    id VARCHAR(64) PRIMARY KEY,
    label VARCHAR(255) NOT NULL,
    node_type VARCHAR(48) NOT NULL DEFAULT 'topic',
    properties_json TEXT NOT NULL DEFAULT '{}',
    memory_id VARCHAR(64) NULL REFERENCES memories(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_knowledge_nodes_label_type ON knowledge_nodes(LOWER(label), node_type);

CREATE TABLE IF NOT EXISTS knowledge_edges (
    id VARCHAR(64) PRIMARY KEY,
    source_node_id VARCHAR(64) NOT NULL REFERENCES knowledge_nodes(id) ON DELETE CASCADE,
    target_node_id VARCHAR(64) NOT NULL REFERENCES knowledge_nodes(id) ON DELETE CASCADE,
    relation VARCHAR(64) NOT NULL DEFAULT 'related_to',
    weight DOUBLE PRECISION NOT NULL DEFAULT 1.0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_knowledge_edges_src ON knowledge_edges(source_node_id);
CREATE INDEX IF NOT EXISTS idx_knowledge_edges_dst ON knowledge_edges(target_node_id);

CREATE TABLE IF NOT EXISTS screen_analyses (
    id VARCHAR(64) PRIMARY KEY,
    app_package VARCHAR(255) NOT NULL DEFAULT 'unknown',
    app_label VARCHAR(255) NOT NULL DEFAULT 'Unknown App',
    screen_type VARCHAR(64) NOT NULL DEFAULT 'general',
    extracted_text TEXT NOT NULL,
    ui_elements_json TEXT NOT NULL DEFAULT '[]',
    summary TEXT NOT NULL,
    important_items_json TEXT NOT NULL DEFAULT '[]',
    saved_memory_id VARCHAR(64) NULL REFERENCES memories(id) ON DELETE SET NULL,
    consent_verified BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS projects (
    id VARCHAR(64) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    status VARCHAR(32) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'paused', 'completed', 'archived')),
    priority VARCHAR(24) NOT NULL DEFAULT 'medium' CHECK (priority IN ('low', 'medium', 'high', 'critical')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS project_tasks (
    id VARCHAR(64) PRIMARY KEY,
    project_id VARCHAR(64) NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    notes TEXT NOT NULL DEFAULT '',
    completed BOOLEAN NOT NULL DEFAULT FALSE,
    priority VARCHAR(24) NOT NULL DEFAULT 'medium',
    due_at TIMESTAMPTZ NULL,
    reminder_enabled BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_project_tasks_project ON project_tasks(project_id);

CREATE TABLE IF NOT EXISTS automation_audit_logs (
    id VARCHAR(64) PRIMARY KEY,
    action_type VARCHAR(64) NOT NULL,
    target VARCHAR(255) NOT NULL DEFAULT '',
    params_json TEXT NOT NULL DEFAULT '{}',
    risk_level VARCHAR(24) NOT NULL DEFAULT 'low' CHECK (risk_level IN ('low', 'medium', 'high', 'sensitive')),
    confirmed_by_user BOOLEAN NOT NULL DEFAULT FALSE,
    status VARCHAR(32) NOT NULL DEFAULT 'pending',
    result_message TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_automation_audit_created ON automation_audit_logs(created_at DESC);

CREATE TABLE IF NOT EXISTS usage_telemetry (
    id VARCHAR(64) PRIMARY KEY,
    provider VARCHAR(64) NOT NULL,
    model_id VARCHAR(128) NOT NULL,
    route_target VARCHAR(32) NOT NULL,
    prompt_tokens INTEGER NOT NULL DEFAULT 0,
    completion_tokens INTEGER NOT NULL DEFAULT 0,
    latency_ms INTEGER NOT NULL DEFAULT 0,
    offline_fallback BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS model_registry (
    id VARCHAR(128) PRIMARY KEY,
    display_name VARCHAR(255) NOT NULL,
    provider VARCHAR(64) NOT NULL,
    runtime_kind VARCHAR(32) NOT NULL CHECK (runtime_kind IN ('local', 'cloud')),
    parameter_size VARCHAR(32) NOT NULL DEFAULT '',
    quantization VARCHAR(32) NOT NULL DEFAULT '',
    size_mb INTEGER NOT NULL DEFAULT 0,
    capabilities_json TEXT NOT NULL DEFAULT '[]',
    download_url TEXT NOT NULL DEFAULT '',
    sha256 VARCHAR(128) NOT NULL DEFAULT '',
    is_active BOOLEAN NOT NULL DEFAULT FALSE,
    is_downloaded BOOLEAN NOT NULL DEFAULT FALSE
);
