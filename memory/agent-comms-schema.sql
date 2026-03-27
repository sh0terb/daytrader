-- SQLite Database Schema for Inter-Agent Communication System
-- File: memory/agent-comms.db
-- Created: 2026-02-25

-- ============================================
-- MESSAGES TABLE
-- Stores all inter-agent communication messages
-- ============================================
CREATE TABLE IF NOT EXISTS messages (
    id TEXT PRIMARY KEY,
    from_agent TEXT NOT NULL,
    to_agent TEXT NOT NULL,
    type TEXT NOT NULL,
    priority TEXT NOT NULL DEFAULT 'medium',
    task_ids TEXT, -- JSON array of task IDs
    context TEXT,
    timestamp TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    notes TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
    
    -- Constraints
    CHECK (priority IN ('critical', 'high', 'medium', 'low')),
    CHECK (status IN ('pending', 'delivered', 'acknowledged', 'failed')),
    CHECK (type IN ('task_handoff', 'status_update', 'request_help', 'broadcast', 'acknowledgment'))
);

-- Indexes for messages table
CREATE INDEX IF NOT EXISTS idx_messages_from_agent ON messages(from_agent);
CREATE INDEX IF NOT EXISTS idx_messages_to_agent ON messages(to_agent);
CREATE INDEX IF NOT EXISTS idx_messages_type ON messages(type);
CREATE INDEX IF NOT EXISTS idx_messages_status ON messages(status);
CREATE INDEX IF NOT EXISTS idx_messages_priority ON messages(priority);
CREATE INDEX IF NOT EXISTS idx_messages_timestamp ON messages(timestamp);
CREATE INDEX IF NOT EXISTS idx_messages_from_to ON messages(from_agent, to_agent);

-- ============================================
-- AGENTS TABLE
-- Stores agent status, workload, and capabilities
-- ============================================
CREATE TABLE IF NOT EXISTS agents (
    name TEXT PRIMARY KEY,
    role TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'idle',
    current_tasks TEXT, -- JSON array of task IDs
    workload REAL NOT NULL DEFAULT 0.0,
    last_heartbeat TEXT,
    capabilities TEXT, -- JSON array of capability strings
    model TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
    
    -- Constraints
    CHECK (status IN ('active', 'idle', 'busy', 'error', 'offline', 'pending_assignment')),
    CHECK (workload >= 0.0 AND workload <= 1.0)
);

-- Indexes for agents table
CREATE INDEX IF NOT EXISTS idx_agents_status ON agents(status);
CREATE INDEX IF NOT EXISTS idx_agents_workload ON agents(workload);
CREATE INDEX IF NOT EXISTS idx_agents_last_heartbeat ON agents(last_heartbeat);

-- ============================================
-- AUDIT_LOGS TABLE
-- Tracks all changes to messages and agents tables
-- ============================================
CREATE TABLE IF NOT EXISTS audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    table_name TEXT NOT NULL,
    record_id TEXT NOT NULL,
    action TEXT NOT NULL,
    old_data TEXT, -- JSON of previous state
    new_data TEXT, -- JSON of new state
    timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
    agent TEXT, -- Agent that made the change
    
    -- Constraints
    CHECK (table_name IN ('messages', 'agents')),
    CHECK (action IN ('INSERT', 'UPDATE', 'DELETE'))
);

-- Indexes for audit_logs table
CREATE INDEX IF NOT EXISTS idx_audit_logs_table ON audit_logs(table_name);
CREATE INDEX IF NOT EXISTS idx_audit_logs_record ON audit_logs(record_id);
CREATE INDEX IF NOT EXISTS idx_audit_logs_timestamp ON audit_logs(timestamp);
CREATE INDEX IF NOT EXISTS idx_audit_logs_action ON audit_logs(action);
CREATE INDEX IF NOT EXISTS idx_audit_logs_agent ON audit_logs(agent);

-- ============================================
-- TRIGGERS FOR AUTOMATIC AUDIT LOGGING
-- ============================================

-- Trigger for messages table INSERT
CREATE TRIGGER IF NOT EXISTS trg_messages_insert
AFTER INSERT ON messages
BEGIN
    INSERT INTO audit_logs (table_name, record_id, action, new_data, agent)
    VALUES (
        'messages',
        NEW.id,
        'INSERT',
        json_object(
            'id', NEW.id,
            'from_agent', NEW.from_agent,
            'to_agent', NEW.to_agent,
            'type', NEW.type,
            'priority', NEW.priority,
            'task_ids', NEW.task_ids,
            'context', NEW.context,
            'timestamp', NEW.timestamp,
            'status', NEW.status,
            'notes', NEW.notes
        ),
        NEW.from_agent
    );
END;

-- Trigger for messages table UPDATE
CREATE TRIGGER IF NOT EXISTS trg_messages_update
AFTER UPDATE ON messages
BEGIN
    INSERT INTO audit_logs (table_name, record_id, action, old_data, new_data, agent)
    VALUES (
        'messages',
        NEW.id,
        'UPDATE',
        json_object(
            'id', OLD.id,
            'from_agent', OLD.from_agent,
            'to_agent', OLD.to_agent,
            'type', OLD.type,
            'priority', OLD.priority,
            'task_ids', OLD.task_ids,
            'context', OLD.context,
            'timestamp', OLD.timestamp,
            'status', OLD.status,
            'notes', OLD.notes
        ),
        json_object(
            'id', NEW.id,
            'from_agent', NEW.from_agent,
            'to_agent', NEW.to_agent,
            'type', NEW.type,
            'priority', NEW.priority,
            'task_ids', NEW.task_ids,
            'context', NEW.context,
            'timestamp', NEW.timestamp,
            'status', NEW.status,
            'notes', NEW.notes
        ),
        NEW.from_agent
    );
END;

-- Trigger for agents table INSERT
CREATE TRIGGER IF NOT EXISTS trg_agents_insert
AFTER INSERT ON agents
BEGIN
    INSERT INTO audit_logs (table_name, record_id, action, new_data, agent)
    VALUES (
        'agents',
        NEW.name,
        'INSERT',
        json_object(
            'name', NEW.name,
            'role', NEW.role,
            'status', NEW.status,
            'current_tasks', NEW.current_tasks,
            'workload', NEW.workload,
            'last_heartbeat', NEW.last_heartbeat,
            'capabilities', NEW.capabilities,
            'model', NEW.model
        ),
        'system'
    );
END;

-- Trigger for agents table UPDATE
CREATE TRIGGER IF NOT EXISTS trg_agents_update
AFTER UPDATE ON agents
BEGIN
    INSERT INTO audit_logs (table_name, record_id, action, old_data, new_data, agent)
    VALUES (
        'agents',
        NEW.name,
        'UPDATE',
        json_object(
            'name', OLD.name,
            'role', OLD.role,
            'status', OLD.status,
            'current_tasks', OLD.current_tasks,
            'workload', OLD.workload,
            'last_heartbeat', OLD.last_heartbeat,
            'capabilities', OLD.capabilities,
            'model', OLD.model
        ),
        json_object(
            'name', NEW.name,
            'role', NEW.role,
            'status', NEW.status,
            'current_tasks', NEW.current_tasks,
            'workload', NEW.workload,
            'last_heartbeat', NEW.last_heartbeat,
            'capabilities', NEW.capabilities,
            'model', NEW.model
        ),
        NEW.name
    );
END;

-- ============================================
-- VIEWS FOR COMMON QUERIES
-- ============================================

-- View: Pending messages by priority
CREATE VIEW IF NOT EXISTS view_pending_messages AS
SELECT 
    id,
    from_agent,
    to_agent,
    type,
    priority,
    task_ids,
    context,
    timestamp,
    status,
    notes
FROM messages
WHERE status = 'pending'
ORDER BY 
    CASE priority
        WHEN 'critical' THEN 1
        WHEN 'high' THEN 2
        WHEN 'medium' THEN 3
        WHEN 'low' THEN 4
    END,
    timestamp ASC;

-- View: Agent workload summary
CREATE VIEW IF NOT EXISTS view_agent_workload AS
SELECT 
    name,
    role,
    status,
    workload,
    last_heartbeat,
    CASE 
        WHEN workload = 0.0 THEN 'available'
        WHEN workload <= 0.3 THEN 'light'
        WHEN workload <= 0.6 THEN 'moderate'
        WHEN workload <= 0.8 THEN 'heavy'
        ELSE 'at-capacity'
    END as workload_level,
    json_array_length(current_tasks) as task_count
FROM agents
ORDER BY workload DESC;

-- View: Recent audit activity
CREATE VIEW IF NOT EXISTS view_recent_audit AS
SELECT 
    id,
    table_name,
    record_id,
    action,
    timestamp,
    agent
FROM audit_logs
ORDER BY timestamp DESC
LIMIT 100;

-- ============================================
-- INITIAL DATA INSERTION (from existing JSON files)
-- This will be handled by the migration script (IMPL-002)
-- ============================================

-- Schema version tracking
CREATE TABLE IF NOT EXISTS schema_info (
    version TEXT PRIMARY KEY,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    description TEXT
);

INSERT INTO schema_info (version, description)
VALUES ('1.0.0', 'Initial schema for inter-agent communication system');

-- ============================================
-- END OF SCHEMA
-- ============================================