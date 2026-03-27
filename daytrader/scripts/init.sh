#!/bin/bash
# DayTrader Initialization Script
# This script initializes the database and deploys the application

set -e

WILDFLY_HOME=/opt/jboss/wildfly
DAYTRADER_HOME=/opt/daytrader
DEPLOYMENTS_DIR=${WILDFLY_HOME}/standalone/deployments

echo "=== DayTrader Initialization ==="
echo "Database Type: ${DAYTRADER_DB_TYPE:-derby}"
echo "Populate Database: ${DAYTRADER_POPULATE_DB:-true}"

# Wait for database to be ready
wait_for_database() {
    local db_type=$1
    local max_attempts=30
    local attempt=1
    
    echo "Waiting for ${db_type} database to be ready..."
    
    while [ $attempt -le $max_attempts ]; do
        if [ "$db_type" = "derby" ]; then
            if nc -z localhost 1527 2>/dev/null; then
                echo "Derby database is ready!"
                return 0
            fi
        elif [ "$db_type" = "postgres" ]; then
            if pg_isready -h ${POSTGRES_HOST:-postgres} -p ${POSTGRES_PORT:-5432} -U ${POSTGRES_USER:-daytrader} 2>/dev/null; then
                echo "PostgreSQL database is ready!"
                return 0
            fi
        fi
        
        echo "Attempt $attempt/$max_attempts - Database not ready yet, waiting..."
        sleep 5
        attempt=$((attempt + 1))
    done
    
    echo "ERROR: Database not ready after $max_attempts attempts"
    return 1
}

# Initialize Derby database
init_derby() {
    echo "Initializing Derby database..."
    
    # Derby is embedded in WildFly, no external initialization needed
    # The datasource will be created by WildFly
    
    if [ "${DAYTRADER_POPULATE_DB:-true}" = "true" ]; then
        echo "Database will be populated on first application startup"
    fi
}

# Initialize PostgreSQL database
init_postgres() {
    echo "Initializing PostgreSQL database..."
    
    # Wait for PostgreSQL to be ready
    wait_for_database "postgres"
    
    # Run initialization SQL if available
    if [ -f "${DAYTRADER_HOME}/sql/init.sql" ]; then
        echo "Running database initialization script..."
        PGPASSWORD=${POSTGRES_PASSWORD:-daytrader123} psql \
            -h ${POSTGRES_HOST:-postgres} \
            -p ${POSTGRES_PORT:-5432} \
            -U ${POSTGRES_USER:-daytrader} \
            -d ${POSTGRES_DB:-daytrader} \
            -f ${DAYTRADER_HOME}/sql/init.sql
    fi
}

# Deploy DayTrader application
deploy_application() {
    echo "Deploying DayTrader application..."
    
    if [ -f "${DAYTRADER_HOME}/daytrader.ear" ]; then
        # Create deployment marker file
        touch ${DEPLOYMENTS_DIR}/daytrader.ear.dodeploy
        cp ${DAYTRADER_HOME}/daytrader.ear ${DEPLOYMENTS_DIR}/
        echo "DayTrader EAR deployed successfully"
    else
        echo "WARNING: daytrader.ear not found at ${DAYTRADER_HOME}/daytrader.ear"
    fi
}

# Main initialization
main() {
    local db_type=${DAYTRADER_DB_TYPE:-derby}
    
    case $db_type in
        derby)
            init_derby
            ;;
        postgres)
            init_postgres
            ;;
        *)
            echo "ERROR: Unknown database type: $db_type"
            echo "Supported types: derby, postgres"
            exit 1
            ;;
    esac
    
    deploy_application
    
    echo "=== Initialization Complete ==="
}

# Run main function
main
