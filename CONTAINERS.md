# Server Container Inventory

**Last Updated:** 2026-02-20
**Server:** server0fd00m

## Infrastructure & Management

| Container | Status | Ports | Common Name | Notes |
|-----------|--------|-------|-------------|-------|
| npm | Up 25 hours | 80:80, 81:81 (Tailscale), 443/tcp | Nginx Proxy Manager | Admin: http://100.95.244.4:81 |
| duckdns | Up 8 days | - | DuckDNS Updater | Keeps server0fd00m.duckdns.org updated |
| portainer | Up 8 days | 9000:9000 | Portainer (Docker UI) | Docker management interface |
| watchtower | Restarting | - | Watchtower (Auto-updates) | Currently restarting |

## Applications & Services

| Container | Status | Ports | Common Name | Notes |
|-----------|--------|-------|-------------|-------|
| vaultwarden | Up 8 days (healthy) | 8083:80 | Vaultwarden (Password Manager) | **Issue:** Proxy via npm timing out |
| paperless | Up 47 hours (healthy) | 8000:8000 | Paperless-ngx (Document Management) | Working via npm |
| linkwarden | Up 2 days (healthy) | 3000:3000 | Linkwarden (Bookmark Manager) | - |
| filebrowser | Up 8 days (healthy) | 8082:80 | FileBrowser (File Manager) | - |
| n8n | Up 5 days | 5678:5678 | n8n (Workflow Automation) | - |
| joplin | Up 8 days | 22300:22300 | Joplin (Notes) | - |
| stirling-pdf | Up 8 days | 8085:8080 | Stirling PDF (PDF Tools) | - |
| homer | Up 8 days (healthy) | 8080:8080 | Homer (Dashboard) | - |
| plex | Up 8 days | - | Plex (Media Server) | - |
| qbittorrent | Up 8 days | 6881:6881, 8090:8080 | qBittorrent | - |
| apprise | Up 8 days | 8010:8000 | Apprise (Notifications) | - |

## Databases & Cache

| Container | Status | Ports | Common Name | Notes |
|-----------|--------|-------|-------------|-------|
| postgres | Up 8 days | 5432/tcp | PostgreSQL | Main database |
| redis | Up 8 days | 6379/tcp | Redis | Cache/Queue |
| appwrite-mariadb | Up 8 days | 3306/tcp | MariaDB (Appwrite) | Appwrite database |
| appwrite-redis | Up 8 days | 6379/tcp | Redis (Appwrite) | Appwrite cache |

## Appwrite Stack

| Container | Status | Ports | Common Name | Notes |
|-----------|--------|-------|-------------|-------|
| appwrite | Up 8 days | 80/tcp | Appwrite (Backend) | Main appwrite instance |
| appwrite-traefik | Up 8 days | 83:80, 8443:443 | Appwrite Traefik | Appwrite reverse proxy |
| appwrite-realtime | Up 8 days | 80/tcp | Appwrite Realtime | Realtime functionality |
| appwrite-assistant | Up 8 days | 3003/tcp | Appwrite Assistant | AI assistant |
| appwrite-worker-* | Multiple | 80/tcp | Appwrite Workers | Background workers |
| appwrite-task-* | Multiple | 80/tcp | Appwrite Tasks | Scheduled tasks |

## Development Tools

| Container | Status | Ports | Common Name | Notes |
|-----------|--------|-------|-------------|-------|
| gideon-backend2 | Up 8 days | 5001:5001 | Gideon Backend | - |
| ts-sidecar1 | Up 8 days | - | Tailscale Sidecar | Tailscale networking |
| openruntimes-executor | Restarting | - | OpenRuntime Executor | Currently restarting |

## System Information

- **Tailscale IP**: `100.95.244.4`
- **DuckDNS Domain**: `server0fd00m.duckdns.org`
- **Janus**: Running on `server0fd00m:3030` (OpenClaw Command Center)
- **npm Admin**: `http://100.95.244.4:81` (Tailscale network only)

## Networks

- **web_proxy** (bridge): npm, vaultwarden, paperless, filebrowser, portainer, homer, linkwarden, n8n, joplin
- **default** (bridge): Most other containers

## Current Issues

1. **Vaultwarden Proxy**: Access via `vaultwarden.server0fd00m.duckdns.org` times out through npm
   - Direct access via Tailscale IP works
   - Curl from npm container to vaultwarden works
   - Nginx proxy_pass times out (investigating)

## Troubleshooting Commands

```bash
# View all containers
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"

# View logs for a specific container
docker logs <container_name> --tail 20

# Restart a container
docker restart <container_name>

# Access container shell
docker exec -it <container_name> sh

# Check container network
docker inspect <container_name> --format '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}'

# Test connection between containers
docker exec <container1> curl -I http://<container2>:<port>
```

## Common Access URLs

| Service | URL | Notes |
|---------|-----|-------|
| npm Admin | `http://100.95.244.4:81` | Tailscale only |
| Portainer | `http://server0fd00m.duckdns.org:9000` | Via npm |
| Vaultwarden | `https://vaultwarden.server0fd00m.duckdns.org` | Via npm (timing out) |
| Paperless | `https://paperless.server0fd00m.duckdns.org` | Via npm (working) |
| Homer Dashboard | `http://server0fd00m.duckdns.org:8080` | Via npm |
| Janus | `http://server0fd00m:3030` | Direct |

Last updated: 2026-02-20
