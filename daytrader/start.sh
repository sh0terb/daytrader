#!/bin/bash

# DayTrader Service Start Script
# This script starts the DayTrader application with docker-compose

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

# Function to check if Docker is running
check_docker() {
    if ! docker info > /dev/null 2>&1; then
        print_error "Docker is not running. Please start Docker and try again."
        exit 1
    fi
    print_success "Docker is running"
}

# Function to check if docker-compose is available
check_docker_compose() {
    if ! command -v docker-compose &> /dev/null; then
        print_error "docker-compose is not installed or not in PATH"
        exit 1
    fi
    print_success "docker-compose is available"
}

# Function to display usage information
usage() {
    echo "Usage: $0 [OPTIONS]"
    echo ""
    echo "Start the DayTrader application with docker-compose"
    echo ""
    echo "Options:"
    echo "  -p, --postgres    Use PostgreSQL database instead of Derby (default)"
    echo "  -d, --detached    Run in detached mode (background)"
    echo "  -b, --build       Build images before starting"
    echo "  -r, --rebuild     Rebuild images from scratch"
    echo "  -h, --help        Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0                  # Start with Derby database in foreground"
    echo "  $0 -d               # Start with Derby database in background"
    echo "  $0 -p -d            # Start with PostgreSQL in background"
    echo "  $0 --postgres --build # Build and start with PostgreSQL"
}

# Parse command line arguments
USE_POSTGRES=false
DETACHED=false
BUILD=false
REBUILD=false

while [[ $# -gt 0 ]]; do
    case $1 in
        -p|--postgres)
            USE_POSTGRES=true
            shift
            ;;
        -d|--detached)
            DETACHED=true
            shift
            ;;
        -b|--build)
            BUILD=true
            shift
            ;;
        -r|--rebuild)
            REBUILD=true
            BUILD=true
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
echo "Starting DayTrader Application..."
echo "=================================="

# Check prerequisites
check_docker
check_docker_compose

# Create necessary directories
mkdir -p sql
print_success "Created necessary directories"

# Build Docker Compose command
COMPOSE_CMD="docker-compose up"

if [ "$DETACHED" = true ]; then
    COMPOSE_CMD="$COMPOSE_CMD -d"
fi

if [ "$BUILD" = true ]; then
    if [ "$REBUILD" = true ]; then
        print_warning "Rebuilding images from scratch..."
        docker-compose build --no-cache
    else
        COMPOSE_CMD="$COMPOSE_CMD --build"
    fi
fi

if [ "$USE_POSTGRES" = true ]; then
    COMPOSE_CMD="$COMPOSE_CMD --profile postgres"
    print_success "Configured to use PostgreSQL database"
else
    print_success "Configured to use Derby database (default)"
fi

# Display configuration
echo ""
echo "Configuration:"
echo "  Database: $([ "$USE_POSTGRES" = true ] && echo "PostgreSQL" || echo "Derby")"
echo "  Mode: $([ "$DETACHED" = true ] && echo "Detached (background)" || echo "Foreground")"
echo "  Build: $([ "$BUILD" = true ] && echo "Yes" || echo "No")"
echo ""

# Execute Docker Compose
print_success "Starting services..."
echo ""

if [ "$DETACHED" = true ]; then
    $COMPOSE_CMD
    
    # Wait for services to be ready
    echo ""
    print_warning "Waiting for services to start..."
    sleep 10
    
    # Check service health
    echo ""
    echo "Checking service status..."
    docker-compose ps
    
    # Display access information
    echo ""
    echo "=================================="
    print_success "DayTrader Application Started!"
    echo "=================================="
    echo ""
    echo "Access URLs:"
    echo "  Application: http://localhost:8080/daytrader"
    echo "  HTTPS:       https://localhost:8443/daytrader"
    
    if [ "$USE_POSTGRES" = true ]; then
        echo "  Adminer:     http://localhost:8081"
        echo ""
        echo "Adminer Login:"
        echo "  Server:   postgres"
        echo "  Username: daytrader"
        echo "  Password: daytrader123"
        echo "  Database: daytrader"
    fi
    
    echo ""
    echo "Default Credentials:"
    echo "  Username: uid:0"
    echo "  Password: xxx"
    echo ""
    echo "To view logs: docker-compose logs -f"
    echo "To stop:      ./stop.sh"
    echo "To check status: ./status.sh"
else
    echo "Press Ctrl+C to stop the services"
    echo ""
    $COMPOSE_CMD
fi