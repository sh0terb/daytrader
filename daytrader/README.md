# Apache DayTrader - Docker Setup

A complete Docker-based setup for running Apache DayTrader, a benchmark application for Java EE and Jakarta EE platforms.

## Quick Start

### Option 1: Using Docker Compose (Recommended)

```bash
# Start with Derby database (default, simplest)
docker-compose up -d

# Start with PostgreSQL database
docker-compose --profile postgres up -d

# View logs
docker-compose logs -f

# Stop everything
docker-compose down
```

### Option 2: Using the Verification Script

```bash
# Run the complete verification script
./verify.sh

# Or run individual steps
./verify.sh build    # Build the Docker image
./verify.sh start    # Start containers
./verify.sh test     # Test the application
./verify.sh stop     # Stop containers
./verify.sh clean    # Remove all containers and images
```

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Docker Network                          │
│                                                             │
│  ┌──────────────────┐      ┌──────────────────┐            │
│  │   DayTrader App  │      │   Derby/Postgres │            │
│  │   WildFly 28     │─────▶│   Database       │            │
│  │   Port: 8080     │      │   Port: 1527/5432│            │
│  └────────┬─────────┘      └──────────────────┘            │
│           │                                                 │
│           ▼                                                 │
│  ┌──────────────────┐                                      │
│  │   Your Browser   │◀──── Host Port 8080                 │
│  │   localhost:8080 │                                      │
│  └──────────────────┘                                      │
└─────────────────────────────────────────────────────────────┘
```

## Access Points

Once running, access DayTrader at:

- **Application**: http://localhost:8080/daytrader
- **Admin Console**: http://localhost:9990 (WildFly management)
- **Database (Derby)**: localhost:1527
- **Database (PostgreSQL)**: localhost:5432
- **Adminer (DB UI)**: http://localhost:8081 (when using postgres profile)

## Configuration

### Environment Variables

Create a `.env` file to customize:

```bash
# Database type: derby or postgres
DAYTRADER_DB_TYPE=derby

# Auto-populate database with sample data
DAYTRADER_POPULATE_DB=true

# Connection pool size
DAYTRADER_POOL_SIZE=50

# PostgreSQL settings (if using postgres)
POSTGRES_HOST=postgres
POSTGRES_PORT=5432
POSTGRES_USER=daytrader
POSTGRES_PASSWORD=daytrader123
POSTGRES_DB=daytrader
```

### Database Options

**Derby (Default)**
- Embedded database, no external dependencies
- Good for testing and development
- Data stored in Docker volume

**PostgreSQL**
- Production-grade database
- Use `--profile postgres` flag
- Includes Adminer for database management

## Project Structure

```
daytrader/
├── docker-compose.yml      # Main compose file
├── docker-compose.override.yml  # Local overrides (gitignored)
├── Dockerfile              # Custom WildFly + DayTrader image
├── .env                    # Environment variables (gitignored)
├── .env.example            # Example environment file
├── verify.sh               # Verification script
├── README.md               # This file
├── config/
│   └── standalone.xml      # WildFly configuration
├── scripts/
│   └── init.sh             # Container initialization script
└── sql/
    └── init.sql            # PostgreSQL initialization
```

## Troubleshooting

### Application won't start

1. Check logs: `docker-compose logs daytrader`
2. Wait for startup (can take 60-90 seconds)
3. Verify database is healthy: `docker-compose ps`

### Database connection issues

```bash
# Check database container
docker-compose logs derby
# or
docker-compose logs postgres

# Test database connectivity
docker-compose exec derby nc -zv localhost 1527
```

### Reset everything

```bash
# Stop and remove all containers, networks, and volumes
docker-compose down -v

# Rebuild from scratch
docker-compose build --no-cache
docker-compose up -d
```

### Memory issues

If you encounter OutOfMemory errors, increase Docker's memory limit:

```bash
# In docker-compose.override.yml
services:
  daytrader:
    deploy:
      resources:
        limits:
          memory: 2G
```

## DayTrader Features

Once running, you can:

1. **Register** a new user account
2. **Login** with your credentials
3. **Buy/Sell** stocks
4. **View Portfolio** and account information
5. **Check Quotes** for various stocks
6. **Access Admin** features (if enabled)

Default test accounts (if populated):
- uid: `uid0`, password: `password`
- uid: `uid1`, password: `password`
- ... (up to uid9)

## Performance Testing

DayTrader includes built-in performance testing:

```bash
# Run the verification script's performance test
./verify.sh test

# Or manually test with curl
curl -s http://localhost:8080/daytrader | grep -o "DayTrader" | wc -l
```

## Cleanup

```bash
# Stop containers
docker-compose down

# Remove volumes (deletes all data)
docker-compose down -v

# Remove images
docker rmi daytrader-wildfly:latest

# Complete cleanup
./verify.sh clean
```

## Advanced Usage

### Custom WildFly Configuration

Edit `config/standalone.xml` and rebuild:

```bash
docker-compose build --no-cache
docker-compose up -d
```

### Direct Database Access

```bash
# Derby
docker-compose exec derby /bin/bash

# PostgreSQL
docker-compose exec postgres psql -U daytrader -d daytrader
```

### Application Logs

```bash
# View application logs
docker-compose logs -f daytrader

# Access WildFly server log
docker-compose exec daytrader cat /opt/jboss/wildfly/standalone/log/server.log
```

## Resources

- [Apache DayTrader Official](https://daytrader.apache.org/)
- [WildFly Documentation](https://docs.wildfly.org/)
- [Docker Compose Reference](https://docs.docker.com/compose/)

## License

Apache DayTrader is licensed under the Apache License 2.0.
