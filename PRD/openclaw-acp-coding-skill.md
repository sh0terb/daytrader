# OpenClaw ACP Coding Skill - Prototype PRD (Git-Centric & Tech-Aligned)

**Document Version:** 3.0-Final (Opencode Tech-Aligned)
**Target Architecture:** OpenClaw tech-agent initiated via Discord.
**Focus:** Discord-based invocation, strict Git state management, human-in-the-loop enforcement, and precise integration with Opencode's headless serve API and custom TypeScript tools.

---

## 1. Executive Summary

This PRD defines the OpenClaw ACP Coding Skill tailored specifically for your local OpenClaw environment. The system utilizes your existing tech-agent to orchestrate dedicated sub-agents (dev-agent, qa-agent) for complex programmatic tasks via Opencode's headless HTTP server. To ensure maximum safety during this prototype phase, development is strictly capped at a maximum of two parallel dev-agent instances, Git is utilized as the absolute source of truth for state management, and all auto-execution overrides have been removed to mandate human approval.

## 2. Core Agent Hierarchy & Routing

The system relies on your existing multi-agent orchestration setup defined in your OpenClaw configuration.

**Tech-Agent (Orchestrator & Planner):** Manages Discord sessions, analyzes requirements, generates the implementation plan, orchestrates Git branching, and enforces human approval gates.
- Primary Model: `anthropic/claude-opus-4-6`
- Fallback Model: `janus/kimi-k2.5:cloud`

**Dev-Agent (Execution):** Executes the coding tasks programmatically via the Opencode server based on the Tech-Agent's plan. Restricted to a maximum of two concurrent instances.
- Primary Model: `anthropic/claude-sonnet-4-6`
- Fallback Model: `janus/kimi-k2.5:cloud`

**QA-Agent (Validation):** Validates functionality, generates tests, and runs static analysis.
- Assigned Model: `janus/minimax-m2.7:cloud`

**Doc-Agent (Optional):** Can be conditionally spawned to write inline documentation or update the README.md.
- Assigned Model: `janus/glm-5:cloud`

## 3. Git-Centric Execution Workflow

The system operates using a strict two-phase approach to ensure quality, control, and secure state management.

### Phase 1: Plan & Branch (Strictly Human-Gated)

1. **Invocation:** The user invokes the command via the configured Discord channel (e.g., `@Tech Agent acp build "Add user auth"`).
2. **Branch Creation:** tech-agent uses the ACP Git tools to create a dedicated Git branch for the task (e.g., `git checkout -b acp-feature-auth`).
3. **Analysis & Plan Generation:** tech-agent analyzes the repository structure and generates a detailed implementation plan specifying files to modify, new files, and dependencies.
4. **Hard Stop (Mandatory Approval):** The plan is presented to the user in the Discord thread. Execution is entirely paused until the user explicitly clicks [Approve].

### Phase 2: Build, Test & Pull Request

1. **Execution:** Upon human approval, tech-agent delegates execution to dev-agent to perform file I/O operations via the Opencode server.
2. **File Division:** If two dev-agent instances are active, tech-agent explicitly divides their file access to prevent concurrent editing collisions.
3. **Validation:** qa-agent is spawned to generate tests and review the local branch code.
4. **Commit & PR:** Once tests pass, tech-agent uses the ACP Git tools to stage all changes, commit them to the dedicated branch, push to the remote repository, and generate a Pull Request link.
5. **Final Review:** The PR link is posted in the Discord thread for final human review.

## 4. Discord Interaction & Commands

The skill relies on Discord thread management to isolate contexts and track task lifecycles.

| Command | Description | Example |
|---------|-------------|---------|
| `acp plan` | Generates an implementation plan without executing. | `@Tech Agent acp plan "Add email service"` |
| `acp build` | Generates a plan and executes the full workflow (requires human approval mid-way). | `@Tech Agent acp build "Create auth system"` |
| `acp fix` | Debugs and patches existing code on a new branch. | `@Tech Agent acp fix "Login 500 error"` |
| `acp refactor` | Restructures existing code without changing behavior. | `@Tech Agent acp refactor "Use async/await"` |

**Note:** The `--approve` flag and unrestricted `--parallel` options have been explicitly removed to enforce safety.

## 5. Prototype Configuration Schema

This configuration block defines the OpenClaw skill. The `acp_server` settings reflect Opencode's headless server defaults, including the 4096 port and HTTP Basic Authentication.

```json
{
  "skills": {
    "acp_coding": {
      "enabled": true,
      "trigger": "@Tech Agent acp",
      "enforce_human_approval": true,
      "git_integration": {
        "auto_branching": true,
        "auto_pr_generation": true
      },
      "sub_agents": {
        "development": {
          "target_agent": "dev-agent",
          "max_parallel_instances": 2,
          "timeout_ms": 300000
        },
        "qa": {
          "target_agent": "qa-agent",
          "timeout_ms": 180000
        }
      },
      "acp_server": {
        "url": "http://localhost:4096",
        "auth_method": "basic",
        "env_credential": "OPENCODE_SERVER_PASSWORD"
      }
    }
  }
}
```

## 6. Opencode Custom Git Tools Implementation

To enable the tech-agent to manage Git state securely without granting arbitrary terminal execution, these TypeScript tool definitions must be placed in your Opencode project's `.opencode/tools/` directory. They utilize Opencode's `@opencode-ai/plugin` tool wrapper and Zod schema validation.

Create a file named `.opencode/tools/git.ts`:

```typescript
import { tool } from "@opencode-ai/plugin";
import { $ } from "bun";

// 1. Create Branch Tool
export const create_branch = tool({
  description: "Creates a new Git branch from the current main branch and checks it out.",
  args: {
    branch_name: tool.schema.string().describe("Name of the new branch (e.g., acp-feat-redis-cache)")
  },
  async execute(args, context) {
    const { worktree } = context;
    try {
      await $`git -C ${worktree} checkout main`.quiet();
      await $`git -C ${worktree} pull origin main`.quiet();
      await $`git -C ${worktree} checkout -b ${args.branch_name}`.quiet();
      return `Successfully created and checked out branch: ${args.branch_name}`;
    } catch (error) {
      return `Failed to create branch: ${error.message}`;
    }
  }
});

// 2. Commit Changes Tool
export const commit_changes = tool({
  description: "Stages all tracked and untracked files and commits them with the provided message.",
  args: {
    commit_message: tool.schema.string().describe("A conventional commit message")
  },
  async execute(args, context) {
    const { worktree } = context;
    try {
      await $`git -C ${worktree} add .`.quiet();
      await $`git -C ${worktree} commit -m ${args.commit_message}`.quiet();
      return `Successfully committed changes with message: "${args.commit_message}"`;
    } catch (error) {
      return `Failed to commit changes: ${error.message}`;
    }
  }
});

// 3. Push Branch Tool
export const push_branch = tool({
  description: "Pushes the currently checked-out branch to the remote origin.",
  args: {
    branch_name: tool.schema.string().describe("The exact name of the local branch to push")
  },
  async execute(args, context) {
    const { worktree } = context;
    try {
      await $`git -C ${worktree} push -u origin ${args.branch_name}`.quiet();
      return `Successfully pushed branch ${args.branch_name} to remote origin.`;
    } catch (error) {
      return `Failed to push branch: ${error.message}`;
    }
  }
});
```
