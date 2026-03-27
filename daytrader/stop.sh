#!/bin/bash

# DayTrader Service Stop Script
# This script stops the DayTrader application and cleans up resources

set -e

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Function to print colored output
print_success() {
    echo -e "${GREEN}✓${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

# Function to display usage information
usage() {
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Stop the DayTrader application"
    echo ""
    echo "Options:"
    echo "  -v, --volumes     Remove volumes (clears all data)"
    echo "  -p, --postgres    Also stop PostgreSQL profile services"
    echo "  -a, --all         Stop all services, networks, and volumes"
    echo "  -h, --help        Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0                  # Stop services, keep data"
    echo "  $0 -v               # Stop services and remove volumes"
    echo "  $0 --all            # Stop everything including networks"
}

# Parse command line arguments
REMOVE_VOLUMES=false
STOP_POSTGRES=false
REMOVE_ALL=false

while [[ $# -gt 0 ]]; do
    case $1 in
        -v|--volumes)
            REMOVE_VOLUMES=true
            shift
            ;;
        -p|--postgres)
            STOP_POSTGRES=true
            shift
            ;;
        -a|--all)
            REMOVE_ALL=true
            REMOVE_VOLUMES=true
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            print_error "Unknown option: $1"
            usage
            exit 1
            ;;
    esac
done

# Main execution
echo "Stopping DayTrader Application..."
echo "=================================="

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    print_warning "Docker is not running. Services may already be stopped."
    exit 0
fi

# Build Docker Compose command
COMPOSE_CMD="docker-compose down"

if [ "$REMOVE_VOLUMES" = true ]; then
    COMPOSE_CMD="$COMPOSE_CMD -v"
fi

if [ "$REMOVE_ALL" = true ]; then
    COMPOSE_CMD="$COMPOSE_CMD --rmi all --remove-orphans"
fi

if [ "$STOP_POSTGRES" = true ]; then
    COMPOSE_CMD="$COMPOSE_CMD --profile postgres"
fi

# Display configuration
echo ""
echo "Configuration:"
echo "  Remove volumes: $([ "$REMOVE_VOLUMES" = true ] && echo "Yes" || echo "No")"
echo "  Stop PostgreSQL: $([ "$STOP_POSTGRES" = true ] && echo "Yes" || echo "No")"
echo "  Remove all: $([ "$REMOVE_ALL" = true ] && echo "Yes" || echo "No")"
echo ""

# Show current status
echo "Current service status:"
docker-compose ps 2>/dev/null || echo "  No services running"
echo ""

# Stop services
print_warning "Stopping services..."
$COMPOSE_CMD

# Additional cleanup if requested
if [ "$REMOVE_ALL" = true ]; then
    print_warning "Removing networks..."
    docker network prune -f
    
    print_warning "Removing unused images..."
    docker image prune -f
fi

echo ""
print_success "DayTrader Application Stopped!"
echo "=================================="