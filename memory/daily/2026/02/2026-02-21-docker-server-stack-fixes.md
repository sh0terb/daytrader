# Memory - 2026-02-21

## Docker Server-Stack Fixes (Discord #tech-infra)

### Issues Resolved

1. **Nginx Proxy Manager (NPM)**
   - Port 443 blocked by Tailscale Serve → Reset with `tailscale serve reset`
   - NPM container had no networks attached → Recreated container
   - YAML syntax error in docker-compose.yml (extra space before `- '0.0.0.0:443:443'`)
   - NPM not connected to web_proxy network → Connected manually with `docker network connect web_proxy npm`
   - Missing closing brace in /data/nginx/proxy_host/5.conf
   - Changed port bindings from Tailscale IP only to 0.0.0.0 (all interfaces)

2. **Linkwarden**
   - Database auth failure due to special characters in password (`!` and `$`)
   - Fixed by creating docker-compose.override.yml with new password
   - New password: `SecurePostgres2024`

3. **Paperless**
   - Same DB auth issue as Linkwarden
   - Additionally had CORS error: `PAPERLESS_URL` had path component
   - Fixed URL to `https://paperless.server0fd00m.duckdns.org`

4. **Watchtower**
   - Docker API version mismatch (1.25 vs 1.44+) - still failing
   - Disabled notifications in override file

### HTTPS Setup

- Created Let's Encrypt wildcard certificate for `*.server0fd00m.duckdns.org` (cert ID 7)
- NPM proxy hosts configured for:
  - vaultwarden.server0fd00m.duckdns.org → vaultwarden:80
  - linkwarden.server0fd00m.duckdns.org → linkwarden:3000
  - paperless.server0fd00m.duckdns.org → paperless:8000
- NPM admin password: `TVb33JQpxi7zr9k`

### Key Files Modified

- `~/server-stack/docker-compose.yml` - Fixed YAML syntax, changed port bindings to 0.0.0.0
- `~/server-stack/docker-compose.override.yml` - DB password fixes, watchtower notification disable

### Lessons Learned

- Prisma (used by Linkwarden) cannot handle special characters (`!`, `$`) in DATABASE_URL
- NPM proxy hosts need backend containers on the same Docker network
- Tailscale Serve and NPM both bind to port 443 - they conflict
- When docker-compose.override.yml merges ports, it adds to the list rather than replacing
- DuckDNS resolves to public IP, requires port forwarding for external access

### Current Status

- NPM listening on 0.0.0.0:80, 0.0.0.0:443 (public), 100.95.244.4:81 (admin on Tailscale only)
- All services accessible via HTTPS with valid Let's Encrypt cert
- For external access: Router needs ports 80/443 forwarded to this server
- For Tailscale access: Add hosts file entries or use MagicDNS with HTTP





<!-- nav -->
---
[← 2026-02-17-janus-node-debug-session](../daily/2026/02/2026-02-17-janus-node-debug-session.md) | [📑 Index](../index/README.md) | [2026-03-04-daytrader-session-summary →](../daily/2026/03/2026-03-04-daytrader-session-summary.md)
<!-- /nav -->
