# 2026-02-17 - Janus OpenClaw Node Client Debug Session

## Summary
Extensive debugging session for janus OpenClaw node client pairing issue. Multiple bugs found and fixed, but environment variable loading issue remains.

## Key Discoveries & Fixes

### 1. Stale Code Location
- Deleted `~/.openclaw/janus` - stale copy from Feb 14
- Active code is at `~/janus` (2.9MB DB, actively used)

### 2. Ollama Fallback Provider Added
- Added `ollama` provider to `~/.openclaw/openclaw.json` with glm-5:cloud and kimi-k2.5:cloud
- Configured all agents (geoffrey, tech-agent, legal-agent, ops-agent, focus-agent) with fallback models
- Ollama running at 127.0.0.1:11434

### 3. Janus OpenClaw Client Bugs Fixed
**Token Loading Bug**: Code was checking cache instead of env vars. Fixed to check `OPENCLAW_NODE_TOKEN`/`OPENCLAW_OPERATOR_TOKEN` first.

**Signature Payload Format**: Was JSON, should be pipe-delimited:
```
v2|deviceId|clientId|clientMode|role|scopes|signedAtMs|token|nonce
```

**Signature Encoding**: Should be `base64url`, not `base64`

**Public Key Format**: Should be `base64url`, not `base64`

**Client Mode**: "operator" is not valid. Valid modes: webchat, cli, ui, backend, node, probe, test. Changed to "backend".

### 4. Current Blocker (UNRESOLVED)
Environment variables not loading in container:
- `docker exec janus printenv | grep OPENCLAW` returns nothing
- .env file exists at `/app/.env` with correct values
- `import 'dotenv/config'` may not be finding the file (cwd issue)
- CommonJS import hoisting might cause modules to load before dotenv

## Files Modified
- `~/janus/src/services/openclaw.ts` - token loading, signature/payload format fixes
- `~/janus/src/server.ts` - attempted dotenv loading fix
- `~/janus/.env` - OPENCLAW_CLIENT_MODE=backend
- `~/.openclaw/openclaw.json` - Ollama provider + agent fallbacks
- `tasks/openclaw-dashboard-implementation.md` - status update
- Deleted `~/.openclaw/janus/` (stale)

## Next Steps to Resolve
1. Fix env var loading - consider using `-e` flags in docker-compose or explicit path in dotenv.config()
2. Verify OPENCLAW_OPERATOR_TOKEN is loaded properly
3. Test pairing/connection again

## Technical Details
- OpenClaw device signature payload format discovered in `client-DV6vI7ic.js`: `buildDeviceAuthPayload()` creates pipe-delimited string
- Valid client modes from `GATEWAY_CLIENT_MODES`: webchat, cli, ui, backend, node, probe, test
- ED25519_SPKI_PREFIX = `302a300506032b6570032100` (hex) for public key verification





<!-- nav -->
---
[← 2026-02-14-discord-organization-implementation](../daily/2026/02/2026-02-14-discord-organization-implementation.md) | [📑 Index](../index/README.md) | [2026-02-21-docker-server-stack-fixes →](../daily/2026/02/2026-02-21-docker-server-stack-fixes.md)
<!-- /nav -->
