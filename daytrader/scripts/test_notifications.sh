#!/bin/bash

# Test notification system
# This script verifies that notifications can be sent properly

set -e

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log() {
    echo -e "${BLUE}[TEST]${NC} $1"
}

success() {
    echo -e "${GREEN}✓${NC} $1"
}

error() {
    echo -e "${RED}✗${NC} $1"
}

# Test 1: Check if signals file exists
test_signals_file() {
    log "Testing signals file..."
    if [ -f "signals/notifications/entry_signals_20250321_143000.json" ]; then
        success "Signals file exists"
        return 0
    else
        error "Signals file not found"
        return 1
    fi
}

# Test 2: Check if notification script exists and is executable
test_notification_script() {
    log "Testing notification script..."
    if [ -x "scripts/send_notifications.sh" ]; then
        success "Notification script exists and is executable"
        return 0
    else
        error "Notification script not found or not executable"
        return 1
    fi
}

# Test 3: Check if configuration template exists
test_config_template() {
    log "Testing configuration template..."
    if [ -f "config/notifications.conf.template" ]; then
        success "Configuration template exists"
        return 0
    else
        error "Configuration template not found"
        return 1
    fi
}

# Test 4: Test JSON validity
test_json_validity() {
    log "Testing JSON validity..."
    if command -v jq &> /dev/null; then
        if jq empty signals/notifications/entry_signals_20250321_143000.json > /dev/null 2>&1; then
            success "JSON is valid"
            return 0
        else
            error "JSON is invalid"
            return 1
        fi
    else
        log "jq not installed, skipping JSON validation"
        return 0
    fi
}

# Test 5: Test notification script syntax
test_script_syntax() {
    log "Testing notification script syntax..."
    if bash -n scripts/send_notifications.sh; then
        success "Notification script syntax is valid"
        return 0
    else
        error "Notification script has syntax errors"
        return 1
    fi
}

# Test 6: Simulate desktop notification
test_desktop_notification() {
    log "Testing desktop notification capability..."
    if command -v notify-send &> /dev/null; then
        notify-send "Test Notification" "Desktop notifications are working!" --expire-time=3000
        success "Desktop notifications available"
        return 0
    else
        log "notify-send not available (install libnotify for desktop notifications)"
        return 0
    fi
}

# Test 7: Check for required commands
test_required_commands() {
    log "Testing required commands..."
    local missing_commands=()
    
    # Check for curl (needed for webhooks)
    if ! command -v curl &> /dev/null; then
        missing_commands+=("curl")
    fi
    
    # Check for mail (needed for email notifications)
    if ! command -v mail &> /dev/null; then
        missing_commands+=("mail")
    fi
    
    if [ ${#missing_commands[@]} -eq 0 ]; then
        success "All required commands available"
        return 0
    else
        error "Missing commands: ${missing_commands[*]}"
        return 1
    fi
}

# Test 8: Verify signal content
test_signal_content() {
    log "Testing signal content..."
    if grep -q "SHIB" signals/notifications/entry_signals_20250321_143000.json && \
       grep -q "FIL" signals/notifications/entry_signals_20250321_143000.json && \
       grep -q "PAXG" signals/notifications/entry_signals_20250321_143000.json; then
        success "Signal content is valid"
        return 0
    else
        error "Signal content is missing expected tickers"
        return 1
    fi
}

# Run all tests
run_all_tests() {
    echo -e "${BLUE}========================================${NC}"
    echo -e "${BLUE}  Notification System Test Suite${NC}"
    echo -e "${BLUE}========================================${NC}"
    echo
    
    local passed=0
    local total=0
    
    # Run each test
    for test in test_signals_file test_notification_script test_config_template \
                test_json_validity test_script_syntax test_desktop_notification \
                test_required_commands test_signal_content; do
        total=$((total + 1))
        if $test; then
            passed=$((passed + 1))
        fi
        echo
    done
    
    # Summary
    echo -e "${BLUE}========================================${NC}"
    echo -e "${BLUE}  Test Results: $passed/$total passed${NC}"
    echo -e "${BLUE}========================================${NC}"
    
    if [ $passed -eq $total ]; then
        echo -e "${GREEN}All tests passed!${NC}"
        return 0
    else
        echo -e "${RED}Some tests failed. Please check the output above.${NC}"
        return 1
    fi
}

# Show usage instructions
show_usage() {
    echo "Usage: $0 [test-name|all]"
    echo
    echo "Available tests:"
    echo "  signals_file        - Check if signals file exists"
    echo "  notification_script - Check if notification script exists"
    echo "  config_template     - Check if config template exists"
    echo "  json_validity       - Test JSON validity"
    echo "  script_syntax       - Test script syntax"
    echo "  desktop_notification- Test desktop notification"
    echo "  required_commands   - Check for required commands"
    echo "  signal_content      - Verify signal content"
    echo "  all                 - Run all tests (default)"
    echo
}

# Main execution
case "${1:-all}" in
    all)
        run_all_tests
        ;;
    test_*)
        $1
        ;;
    *)
        show_usage
        exit 1
        ;;
esac