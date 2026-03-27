#!/bin/bash

# DayTrader Docker Setup Verification Script
# This script checks if the DayTrader application is running correctly

set -e

GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo "======================================"
echo "DayTrader Setup Verification"
echo "======================================"
echo ""

# Check if Docker is running
echo -n "Checking Docker... "
if docker info > /dev/null 2>&1; then
    echo -e "${GREEN}OK${NC}"
else
    echo -e "${RED}FAILED${NC} - Docker is not running"
    exit 1
fi

# Check if containers are running
echo -n "Checking containers... "
if docker-compose ps | grep -q "Up"; then
    echo -e "${GREEN}OK${NC}"
else
    echo -e "${YELLOW}WARNING${NC} - No containers running"
    echo "  Run: docker-compose up -d"
fi

# Check DayTrader container
echo -n "Checking DayTrader container... "
if docker-compose ps daytrader 2>/dev/null | grep -q "Up"; then
    echo -e "${GREEN}OK${NC}"
else
    echo -e "${YELLOW}WARNING${NC} - DayTrader container not running"
fi

# Check database container
echo -n "Checking database container... "
if docker-compose ps derby 2>/dev/null | grep -q "Up"; then
    echo -e "${GREEN}OK${NC} (Derby)"
elif docker-compose ps postgres 2>/dev/null | grep -q "Up"; then
    echo -e "${GREEN}OK${NC} (PostgreSQL)"
else
    echo -e "${YELLOW}WARNING${NC} - Database container not running"
fi

# Wait for application to be ready
echo ""
echo "Checking application readiness..."
MAX_ATTEMPTS=30
ATTEMPT=0

while [ $ATTEMPT -lt $MAX_ATTEMPTS ]; do
    ATTEMPT=$((ATTEMPT + 1))
    echo -n "  Attempt $ATTEMPT/$MAX_ATTEMPTS... "
    
    if curl -s -o /dev/null -w "%{http_code}" http://localhost:8080/daytrader | grep -q "200\|302"; then
        echo -e "${GREEN}OK${NC}"
        echo ""
        echo "======================================"
        echo -e "${GREEN}DayTrader is running!${NC}"
        echo "======================================"
        echo ""
        echo "Access the application at:"
        echo "  - Web Interface: http://localhost:8080/daytrader"
        echo "  - Management:    http://localhost:9990"
        echo "  - HTTPS:         https://localhost:8443/daytrader"
        echo ""
        echo "Default credentials:"
        echo "  - User:  user / password"
        echo "  - Admin: admin / admin"
        echo ""
        exit 0
    else
        echo -e "${YELLOW}WAITING${NC}"
        sleep 5
    fi
done

echo ""
echo -e "${RED}Application not ready after $MAX_ATTEMPTS attempts${NC}"
echo ""
echo "Troubleshooting tips:"
echo "  1. Check logs: docker-compose logs -f"
echo "  2. Wait longer (application can take 2-3 minutes to start)"
echo "  3. Check for errors: docker-compose logs | grep -i error"
echo ""
exit 1
