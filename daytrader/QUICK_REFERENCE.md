# Quick Reference Guide

## 🚀 Getting Started

### 1. Update API Credentials (MANDATORY FIRST STEP)

```bash
cd /home/sh0ter/.openclaw/workspace/daytrader
./update_credentials.sh
```

### 2. Validate Credentials

```bash
python3 validate_credentials.py
```

### 3. Restart Services

```bash
docker-compose restart
```

### 4. Monitor Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f oms
```

## 📋 Available Scripts

| Script | Purpose | Usage |
|--------|---------|-------|
| `update_credentials.sh` | Interactive credential update | `./update_credentials.sh` |
| `validate_credentials.py` | Test API credentials | `python3 validate_credentials.py` |
| `docker-compose.yml` | Service orchestration | `docker-compose up -d` |

## 🔧 Common Commands

```bash
# Check service status
docker-compose ps

# View logs
docker-compose logs -f [service_name]

# Stop all services
docker-compose down

# Start all services
docker-compose up -d

# Rebuild services
docker-compose build

# Clean up
docker system prune -a
```

## 📁 Key Files

```
/home/sh0ter/.openclaw/workspace/daytrader/
├── .env                          # API credentials (DO NOT COMMIT)
├── docker-compose.yml           # Service definitions
├── update_credentials.sh        # Credential update script
├── validate_credentials.py      # Credential validator
├── TROUBLESHOOTING.md           # Detailed troubleshooting guide
├── QUICK_REFERENCE.md           # This file
├── oms/                         # Order Management Service
├── market_data/                 # Market Data Service
├── risk_manager/                # Risk Management Service
├── execution_engine/            # Execution Engine Service
└── strategy_engine/             # Strategy Engine Service
```

## 🐛 If Something Goes Wrong

1. **Check credentials**: Run `validate_credentials.py`
2. **Check logs**: `docker-compose logs -f`
3. **Check status**: `docker-compose ps`
4. **Read troubleshooting guide**: `cat TROUBLESHOOTING.md`

## 📞 Getting Help

- **Alpaca API Docs**: https://alpaca.markets/docs/
- **Docker Docs**: https://docs.docker.com/
- **Check logs**: Always check logs first!

## ⚠️ Important Notes

- **Always** test with paper trading first
- **Never** share your API credentials
- **Backup** your `.env` file before making changes
- **Monitor** logs regularly during operation