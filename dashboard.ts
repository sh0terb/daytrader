import { FastifyInstance, FastifyRequest, FastifyReply } from 'fastify';
import fs from 'fs';
import path from 'path';

const TASKS_DIR = '/home/sh0ter/.openclaw/workspace/tasks';

/**
 * Register all dashboard routes
 */
export function registerDashboardRoutes(app: FastifyInstance, openClawService: any): void {
    // GET /api/dashboard/status - Get dashboard status
    app.get('/api/dashboard/status', async (_req: FastifyRequest, reply: FastifyReply) => {
        try {
            reply.send({
                status: 'ok',
                timestamp: new Date().toISOString(),
                version: '1.0.0'
            });
        } catch (err: any) {
            reply.status(500).send({ error: err.message });
        }
    });

    // GET /api/dashboard/quotas - Get dashboard quotas
    app.get('/api/dashboard/quotas', async (_req: FastifyRequest, reply: FastifyReply) => {
        try {
            reply.send({
                quotas: {
                    tasks: { limit: 1000, used: 0 },
                    storage: { limit: 1073741824, used: 0 }
                }
            });
        } catch (err: any) {
            reply.status(500).send({ error: err.message });
        }
    });

    // GET /api/dashboard/global/agent-status - Get agent status from inter-agent communication system
    app.get('/api/dashboard/global/agent-status', async (_req: FastifyRequest, reply: FastifyReply) => {
        try {
            const agentStatusPath = path.join(TASKS_DIR, '..', 'memory', 'agent-status.json');
            
            if (!fs.existsSync(agentStatusPath)) {
                return reply.status(404).send({ error: 'Agent status file not found' });
            }
            
            const content = fs.readFileSync(agentStatusPath, 'utf-8');
            const agentStatus = JSON.parse(content);
            
            reply.send({ agents: agentStatus.agents || {} });
        } catch (err: any) {
            console.error('[Dashboard] Error reading agent status:', err);
            reply.status(500).send({ error: 'Failed to read agent status', details: err.message });
        }
    });

    // Helper functions
    function parseTasksMd(content: string): any[] {
        const tasks: any[] = [];
        const lines = content.split('\n');
        let currentTask: any = null;
        let currentSection = '';

        for (const line of lines) {
            // Section headers
            if (line.startsWith('## ')) {
                currentSection = line.replace('## ', '').trim();
            }
            // Task headers (### TASK-XXX, ### IMPL-XXX, ### MIGR-XXX, ### PRJ-XXX)
            const taskRegex = /^### ((TASK|IMPL|MIGR|PRJ)-\d+):?\s*(.+)?/;
            if (line.match(taskRegex)) {
                if (currentTask) tasks.push(currentTask);
                const taskMatch = line.match(taskRegex);
                if (taskMatch) {
                    const prefix = taskMatch[2];
                    currentTask = {
                        id: taskMatch[1],
                        section: currentSection,
                        title: taskMatch[3]?.trim() || taskMatch[1],
                        category: prefix.toLowerCase()
                    };
                }
            }
            // Task properties
            else if (currentTask && line.startsWith('- **')) {
                const propMatch = line.match(/- \*\*(\w+(?:\s+\w+)?):?\*\*\s*(.+)/);
                if (propMatch) {
                    const key = propMatch[1].toLowerCase().replace(/\s+/g, '_');
                    currentTask[key] = propMatch[2].trim();
                }
            }
        }
        if (currentTask) tasks.push(currentTask);
        return tasks;
    }

    function parseProjectsMd(content: string): any[] {
        const projects: any[] = [];
        const lines = content.split('\n');
        let currentProject: any = null;

        for (const line of lines) {
            // Project headers (### PRJ-XXX)
            if (line.match(/^### (PRJ-\d+)/)) {
                if (currentProject) projects.push(currentProject);
                const projectMatch = line.match(/^### (PRJ-\d+):?\s*(.+)?/);
                if (projectMatch) {
                    currentProject = {
                        id: projectMatch[1],
                        title: projectMatch[2]?.trim() || projectMatch[1]
                    };
                }
            }
            // Project properties
            else if (currentProject && line.startsWith('- **')) {
                const propMatch = line.match(/- \*\*(\w+(?:\s+\w+)?):?\*\*\s*(.+)/);
                if (propMatch) {
                    const key = propMatch[1].toLowerCase().replace(/\s+/g, '_');
                    currentProject[key] = propMatch[2].trim();
                }
            }
        }
        if (currentProject) projects.push(currentProject);
        return projects;
    }

    function parseFocusMd(content: string): any {
        const focus: any = { current_focus: '', recent_activity: [] };
        const lines = content.split('\n');
        let inCurrentFocus = false;
        let inRecentActivity = false;

        for (const line of lines) {
            if (line.startsWith('## Current Focus')) {
                inCurrentFocus = true;
                inRecentActivity = false;
            } else if (line.startsWith('## Recent Activity')) {
                inCurrentFocus = false;
                inRecentActivity = true;
            } else if (inCurrentFocus && line.trim()) {
                focus.current_focus = line.trim();
            } else if (inRecentActivity && line.match(/^-\s*(.+)/)) {
                const activityMatch = line.match(/^-\s*(.+)/);
                if (activityMatch) {
                    focus.recent_activity.push(activityMatch[1].trim());
                }
            }
        }
        return focus;
    }

    function generateTaskId(content: string): string {
        const matches = content.matchAll(/TASK-(\d+)/g);
        let maxId = 0;
        for (const match of matches) {
            const id = parseInt(match[1], 10);
            if (id > maxId) maxId = id;
        }
        return `TASK-${maxId + 1}`;
    }

    function updateTaskInMarkdown(content: string, taskId: string, updates: any): string {
        const lines = content.split('\n');
        const newLines: string[] = [];
        let inTask = false;
        let taskEnded = false;

        for (const line of lines) {
            if (line.match(new RegExp(`^### ${taskId}`))) {
                inTask = true;
                newLines.push(line);
                // Update task properties
                for (const [key, value] of Object.entries(updates)) {
                    if (key === 'title') continue; // Title is in the header
                    const propName = key.charAt(0).toUpperCase() + key.slice(1).replace(/_/g, ' ');
                    newLines.push(`- **${propName}:** ${value}`);
                }
            } else if (inTask && line.startsWith('- **')) {
                // Skip old properties, they've been updated above
                continue;
            } else if (inTask && line.match(/^### /)) {
                // Next task starts
                inTask = false;
                taskEnded = true;
                newLines.push(line);
            } else if (!inTask || taskEnded) {
                newLines.push(line);
            }
        }
        return newLines.join('\n');
    }

    function formatTaskMarkdown(taskId: string, updates: any): string {
        let markdown = `### ${taskId}`;
        if (updates.title) {
            markdown += `: ${updates.title}`;
        }
        markdown += '\n';
        for (const [key, value] of Object.entries(updates)) {
            if (key === 'title' || key === 'id') continue;
            const propName = key.charAt(0).toUpperCase() + key.slice(1).replace(/_/g, ' ');
            markdown += `- **${propName}:** ${value}\n`;
        }
        return markdown;
    }

    function insertTaskInSection(content: string, section: string, taskContent: string): string {
        const lines = content.split('\n');
        const newLines: string[] = [];
        let inSection = false;
        let sectionFound = false;

        for (const line of lines) {
            if (line.startsWith(`## ${section}`)) {
                inSection = true;
                sectionFound = true;
                newLines.push(line);
            } else if (inSection && line.startsWith('## ')) {
                // Next section starts, insert task before this
                inSection = false;
                newLines.push(taskContent);
                newLines.push('');
                newLines.push(line);
            } else {
                newLines.push(line);
            }
        }

        if (!sectionFound) {
            // Section not found, add it at the end
            newLines.push(`## ${section}`);
            newLines.push('');
            newLines.push(taskContent);
        }

        return newLines.join('\n');
    }

    function deleteTaskFromMarkdown(content: string, taskId: string): string {
        const lines = content.split('\n');
        const newLines: string[] = [];
        let inTask = false;

        for (const line of lines) {
            if (line.match(new RegExp(`^### ${taskId}`))) {
                inTask = true;
            } else if (inTask && line.match(/^### /)) {
                // Next task starts, stop skipping
                inTask = false;
                newLines.push(line);
            } else if (!inTask) {
                newLines.push(line);
            }
        }
        return newLines.join('\n');
    }

    function broadcastDashboardEvent(event: string, data: any) {
        // Implementation would depend on the SSE setup
        console.log(`[Dashboard Event] ${event}:`, data);
    }

    function logAudit(action: string, entityType: string, entityId: string, user: string, details: any): void {
        try {
            // Simple console logging for audit
            console.log(`[Audit] ${action} - ${entityType}:${entityId} by ${user}`, details);
        } catch (err: any) {
            console.error('[Dashboard] Failed to log audit:', err.message);
        }
    }

    function hashPassword(password: string): string {
        // In a real implementation, use bcrypt or argon2
        // For now, just a simple hash for demonstration
        const crypto = require('crypto');
        return crypto.createHash('sha256').update(password).digest('hex');
    }
}
