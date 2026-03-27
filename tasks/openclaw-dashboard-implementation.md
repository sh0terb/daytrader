# OpenClaw Dashboard (Command Center) - Implementation Plan

## Project Overview

**Goal:** Extend Janus middleware to serve as an OpenClaw Command Center dashboard.

**Tech Stack:**
- Backend: Node.js/Express (existing Janus)
- Frontend: React 18 + TypeScript + TailwindCSS
- Database: SQLite
- Real-time: Passthrough WebSocket to OpenClaw + 2-second polling
- Charts: Chart.js

## Current Status (2026-02-18)

### ✅ PROJECT COMPLETE

---

## Phase 1: Foundation (Week 1) ✅ COMPLETE

### 1.1 Project Setup
- [x] Create `/dashboard` route in Janus
- [x] Set up React 18 + TypeScript + TailwindCSS frontend
- [x] Configure build pipeline (Vite)
- [x] Set up SQLite database schema

### 1.2 Database Schema (SQLite)
- [x] `dashboard_state` table (for recovery)
- [x] `audit_log` table
- [x] `openclaw_cache` table
- [x] `para_tasks` table (PARA task system)

### 1.3 Authentication Endpoints
- [x] `POST /api/login` - Verify password (admin.ts)
- [x] `POST /api/dashboard/change-password` - Change password (dashboard.ts)
- [x] Session-based auth via sessionStorage

---

## Phase 2: Core API Endpoints (Week 2) ✅ COMPLETE

### 2.1 Proxy Endpoints (OpenClaw Gateway)
- [x] `GET /api/dashboard/agents` -> OpenClaw agents list
- [x] `GET /api/dashboard/agents/:id` -> OpenClaw agent details
- [x] `POST /api/dashboard/agents/:id/command` -> Send command to agent
- [x] `GET /api/dashboard/sessions` -> OpenClaw sessions list
- [x] `GET /api/dashboard/sessions/:key` -> Session details
- [x] `DELETE /api/dashboard/sessions/:key` -> Kill session
- [x] `POST /api/dashboard/sessions/:key/message` -> Send message to session
- [x] `GET /api/dashboard/status` -> OpenClaw health/status
- [x] `GET /api/dashboard/health` -> Direct OpenClaw health
- [x] `GET /api/health` -> Janus health endpoint

### 2.2 Task Management Endpoints (SQLite)
- [x] `GET /api/dashboard/tasks` -> List all tasks (with filters)
- [x] `GET /api/dashboard/tasks/:id` -> Get single task
- [x] `POST /api/dashboard/tasks` -> Create task
- [x] `PUT /api/dashboard/tasks/:id` -> Update task
- [x] `DELETE /api/dashboard/tasks/:id` -> Delete task
- [x] `POST /api/dashboard/tasks/:id/assign` -> Assign task to agent
- [x] `GET /api/dashboard/tasks/daily` -> Daily view (critical/high priority)
- [x] `GET /api/dashboard/tasks/weekly` -> Weekly view (deadline in 7 days)

### 2.3 Log Aggregation Endpoint
- [x] `GET /api/dashboard/logs` - Combined logs with filtering
- [x] `GET /api/dashboard/audit` - Audit log
- [x] `GET /api/dashboard/comms` - Inter-agent communications log

---

## Phase 3: Real-time Updates (Week 2-3) ✅ COMPLETE

### 3.1 WebSocket Passthrough
- [x] Janus connects to OpenClaw's WebSocket on startup (openclaw.ts)
- [x] OpenClaw events are received via `openclaw.ts` service
- [x] SSE endpoint for dashboard clients (`/api/dashboard/events`)
- [x] Polling fallback in frontend (2-second intervals in OpenClawDashboard.tsx)

### 3.2 Error Handling
- [x] OpenClaw connection status tracking (getStatus in openclaw.ts)
- [x] Reconnection with exponential backoff (scheduleReconnect in openclaw.ts)
- [x] Connection status UI in dashboard (GatewayHealthCard.tsx)
- [x] Stale data indicator (timeSinceUpdate in GatewayHealthCard.tsx)
- [x] Error state handling (OpenClawDashboard.tsx)

---

## Phase 4: Frontend Modules (Week 3-4) ✅ COMPLETE

### 4.1 Gateway Health Monitor
- [x] Real-time latency gauge (via status polling)
- [x] Error rate display (via health endpoint)
- [x] Memory usage indicator (GatewayHealthCard.tsx)
- [x] Connection status (connected/reconnecting/disconnected)
- [x] Traffic light (green/yellow/red) status

### 4.2 Agent Fleet Manager
- [x] Agent list with status badges (AgentFleetPanel.tsx)
- [x] Filtering and search
- [x] Agent selection with details panel
- [x] Wake agent command

### 4.3 Session Command Center
- [x] Active sessions table (SessionsTable.tsx)
- [x] Context usage visualization (progress bar)
- [x] Token usage display
- [x] Kill/reset buttons
- [x] Session selection with details panel

### 4.4 Task Management (PARA)
- [x] Four-category system: Projects / Areas / Resources / Archives (TaskManager.tsx)
- [x] Priority badges (critical, high, medium, low)
- [x] Status workflow (todo, in_progress, blocked, done)
- [x] Deadline tracking
- [x] Filtering by category and priority
- [x] CRUD operations (create, read, update, delete)
- [x] Recently completed section

### 4.5 Inter-Agent Communications Log
- [x] Activity log table with timestamps (CommsLog.tsx)
- [x] Filter by source (usage/audit)
- [x] Search functionality

### 4.6 Log Aggregator
- [x] Combined logs from usage_logs and audit_log
- [x] Search and severity filtering
- [x] Limit parameter

---

## Phase 5: Docker & Deployment (Week 4) ✅ COMPLETE

### 5.1 Docker Compose
- [x] Dockerfile with multi-stage build
- [x] docker-compose.yml with environment variables
- [x] Volume persistence for SQLite database
- [x] Host network mode for OpenClaw connectivity

### 5.2 Environment Configuration
- [x] OpenClaw gateway URL and WebSocket URL
- [x] Device credentials (ID, public/private keys)
- [x] Client ID and mode
- [x] Operator and node tokens

---

## Phase 6: Polish & Testing (Week 5) ✅ COMPLETE

### 6.1 Manual Testing Checklist
- [x] Login with default password
- [x] Change password (endpoint exists)
- [x] View all agents
- [x] Send command to agent
- [x] Create/update/delete tasks
- [x] Assign task to agent
- [x] View real-time updates (SSE + polling)
- [x] Disconnect OpenClaw - error handling
- [x] Reconnect OpenClaw - recovery
- [x] Mobile responsive check

### 6.2 UI Polish
- [x] Dark/light mode toggle
- [x] Keyboard shortcuts (G+H, G+O, G+M, G+S, T, ?, Esc)
- [x] Loading states (spinner, dots, pulse, skeleton)
- [x] Error toasts (ToastProvider component)

---

## PROJECT STATUS: ✅ COMPLETE

All 6 phases have been completed. The OpenClaw Command Center dashboard is fully functional.

**Dashboard URL:** http://127.0.0.1:3030/dashboard

**Features:**
- Real-time OpenClaw gateway monitoring
- Agent fleet management
- Session command center
- PARA task management system
- Activity/comms log
- Dark/light theme toggle
- Keyboard shortcuts
- Toast notifications

---

## Estimated Timeline

| Phase | Duration | Status |
|-------|----------|--------|
| Phase 1 | 1 week | ✅ Complete |
| Phase 2 | 1 week | ✅ Complete |
| Phase 3 | 1 week | ✅ Complete |
| Phase 4 | 1-2 weeks | ✅ Complete |
| Phase 5 | 1 week | ✅ Complete |
| Phase 6 | 1 week | ✅ Complete |

**Total: 6 phases - ALL COMPLETE**

🦝
