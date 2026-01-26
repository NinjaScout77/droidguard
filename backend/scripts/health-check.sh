#!/usr/bin/env bash

# ============================================================================
# DroidGuard AI v2.0 - Health Check and Monitoring Script
# ============================================================================

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
COMPOSE_FILE="${PROJECT_ROOT}/docker-compose.prod.yml"

# Health check endpoints
API_URL="${API_URL:-http://localhost}"
HEALTH_ENDPOINT="${API_URL}/health"

# Thresholds
MAX_CPU_PERCENT=80
MAX_MEMORY_PERCENT=80
MAX_DISK_PERCENT=85

# Functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[OK]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

check_service_status() {
    local service=$1
    local status=$(docker-compose -f "$COMPOSE_FILE" ps -q "$service" 2>/dev/null)

    if [[ -n "$status" ]]; then
        local running=$(docker inspect -f '{{.State.Running}}' "$status" 2>/dev/null || echo "false")
        if [[ "$running" == "true" ]]; then
            log_success "$service is running"
            return 0
        else
            log_error "$service is not running"
            return 1
        fi
    else
        log_error "$service container not found"
        return 1
    fi
}

check_service_health() {
    local service=$1
    local container_id=$(docker-compose -f "$COMPOSE_FILE" ps -q "$service" 2>/dev/null)

    if [[ -n "$container_id" ]]; then
        local health=$(docker inspect -f '{{.State.Health.Status}}' "$container_id" 2>/dev/null || echo "no_healthcheck")

        case "$health" in
            healthy)
                log_success "$service health: healthy"
                return 0
                ;;
            unhealthy)
                log_error "$service health: unhealthy"
                return 1
                ;;
            starting)
                log_warning "$service health: starting"
                return 1
                ;;
            no_healthcheck)
                log_info "$service health: no healthcheck configured"
                return 0
                ;;
        esac
    fi

    return 1
}

check_api_health() {
    log_info "Checking API health endpoint..."

    local response=$(curl -sf "$HEALTH_ENDPOINT" || echo "")

    if [[ -n "$response" ]]; then
        local status=$(echo "$response" | jq -r '.status' 2>/dev/null || echo "unknown")

        if [[ "$status" == "healthy" ]]; then
            log_success "API is healthy"
            echo "$response" | jq . 2>/dev/null || echo "$response"
            return 0
        else
            log_error "API is unhealthy: $status"
            return 1
        fi
    else
        log_error "API is not responding"
        return 1
    fi
}

check_database_connectivity() {
    log_info "Checking database connectivity..."

    if docker-compose -f "$COMPOSE_FILE" exec -T db pg_isready -U droidguard > /dev/null 2>&1; then
        log_success "Database is accepting connections"
        return 0
    else
        log_error "Database is not accepting connections"
        return 1
    fi
}

check_redis_connectivity() {
    log_info "Checking Redis connectivity..."

    if docker-compose -f "$COMPOSE_FILE" exec -T redis redis-cli ping 2>/dev/null | grep -q PONG; then
        log_success "Redis is responding"
        return 0
    else
        log_error "Redis is not responding"
        return 1
    fi
}

check_disk_usage() {
    log_info "Checking disk usage..."

    local volumes=("apk_storage" "report_storage" "evidence_storage" "postgres_data")

    for volume in "${volumes[@]}"; do
        local usage=$(docker system df -v | grep "${volume}" | awk '{print $5}' | sed 's/%//' || echo "0")

        if [[ -n "$usage" ]] && [[ "$usage" -gt "$MAX_DISK_PERCENT" ]]; then
            log_warning "Volume $volume usage: ${usage}% (threshold: ${MAX_DISK_PERCENT}%)"
        else
            log_success "Volume $volume usage: ${usage}%"
        fi
    done
}

check_container_resources() {
    log_info "Checking container resources..."

    local containers=$(docker-compose -f "$COMPOSE_FILE" ps -q)

    for container_id in $containers; do
        local name=$(docker inspect -f '{{.Name}}' "$container_id" | sed 's/\///')
        local stats=$(docker stats --no-stream --format "{{.CPUPerc}},{{.MemPerc}}" "$container_id")

        local cpu=$(echo "$stats" | cut -d',' -f1 | sed 's/%//')
        local mem=$(echo "$stats" | cut -d',' -f2 | sed 's/%//')

        # Check CPU
        if (( $(echo "$cpu > $MAX_CPU_PERCENT" | bc -l 2>/dev/null || echo 0) )); then
            log_warning "$name CPU: ${cpu}% (threshold: ${MAX_CPU_PERCENT}%)"
        else
            log_success "$name CPU: ${cpu}%"
        fi

        # Check Memory
        if (( $(echo "$mem > $MAX_MEMORY_PERCENT" | bc -l 2>/dev/null || echo 0) )); then
            log_warning "$name Memory: ${mem}% (threshold: ${MAX_MEMORY_PERCENT}%)"
        else
            log_success "$name Memory: ${mem}%"
        fi
    done
}

check_log_errors() {
    log_info "Checking for recent errors in logs..."

    local services=("backend" "db" "redis")
    local error_count=0

    for service in "${services[@]}"; do
        local errors=$(docker-compose -f "$COMPOSE_FILE" logs --tail=100 "$service" 2>/dev/null | grep -i error | wc -l)

        if [[ "$errors" -gt 0 ]]; then
            log_warning "$service has $errors error messages in recent logs"
            error_count=$((error_count + errors))
        fi
    done

    if [[ "$error_count" -eq 0 ]]; then
        log_success "No errors found in recent logs"
    else
        log_warning "Total errors in logs: $error_count"
    fi
}

check_backup_status() {
    log_info "Checking backup status..."

    local backup_dir="${PROJECT_ROOT}/backups"
    local latest_backup=$(find "$backup_dir" -name "db_*.sql.gz" -type f -printf '%T@ %p\n' | sort -n | tail -1 | cut -d' ' -f2-)

    if [[ -n "$latest_backup" ]]; then
        local age_hours=$(( ($(date +%s) - $(stat -f %m "$latest_backup" 2>/dev/null || stat -c %Y "$latest_backup")) / 3600 ))

        if [[ "$age_hours" -lt 24 ]]; then
            log_success "Latest backup is ${age_hours} hours old"
        elif [[ "$age_hours" -lt 48 ]]; then
            log_warning "Latest backup is ${age_hours} hours old (>24h)"
        else
            log_error "Latest backup is ${age_hours} hours old (>48h)"
        fi
    else
        log_warning "No backups found"
    fi
}

generate_report() {
    local output_file="${1:-/tmp/health-report-$(date +%Y%m%d_%H%M%S).txt}"

    log_info "Generating health report: $output_file"

    {
        echo "╔════════════════════════════════════════════════════════════════╗"
        echo "║     DroidGuard AI v2.0 - Health Check Report                  ║"
        echo "╚════════════════════════════════════════════════════════════════╝"
        echo ""
        echo "Generated: $(date)"
        echo "Hostname: $(hostname)"
        echo ""
        echo "Service Status:"
        echo "───────────────────────────────────────────────────────────────"
        docker-compose -f "$COMPOSE_FILE" ps
        echo ""
        echo "Container Resources:"
        echo "───────────────────────────────────────────────────────────────"
        docker stats --no-stream
        echo ""
        echo "Disk Usage:"
        echo "───────────────────────────────────────────────────────────────"
        df -h | grep -E 'Filesystem|/var/lib/docker'
        echo ""
        echo "Recent Logs (last 50 lines):"
        echo "───────────────────────────────────────────────────────────────"
        docker-compose -f "$COMPOSE_FILE" logs --tail=50
    } > "$output_file"

    log_success "Report saved to: $output_file"
}

main() {
    echo "╔════════════════════════════════════════════════════════════════╗"
    echo "║     DroidGuard AI v2.0 - Health Check & Monitoring            ║"
    echo "╚════════════════════════════════════════════════════════════════╝"
    echo ""

    local exit_code=0

    # Parse arguments
    VERBOSE=false
    GENERATE_REPORT=false
    CONTINUOUS=false

    while [[ $# -gt 0 ]]; do
        case $1 in
            -v|--verbose)
                VERBOSE=true
                shift
                ;;
            -r|--report)
                GENERATE_REPORT=true
                shift
                ;;
            -c|--continuous)
                CONTINUOUS=true
                shift
                ;;
            --help)
                echo "Usage: $0 [OPTIONS]"
                echo ""
                echo "Options:"
                echo "  -v, --verbose      Verbose output"
                echo "  -r, --report       Generate detailed report"
                echo "  -c, --continuous   Continuous monitoring (every 60s)"
                echo "  --help             Show this help message"
                exit 0
                ;;
            *)
                log_error "Unknown option: $1"
                exit 1
                ;;
        esac
    done

    # Health checks
    run_checks() {
        echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        echo "Service Status"
        echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        check_service_status "nginx" || exit_code=1
        check_service_status "backend" || exit_code=1
        check_service_status "db" || exit_code=1
        check_service_status "redis" || exit_code=1
        check_service_status "ollama" || exit_code=1

        echo ""
        echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        echo "Service Health"
        echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        check_service_health "nginx" || exit_code=1
        check_service_health "backend" || exit_code=1
        check_service_health "db" || exit_code=1
        check_service_health "redis" || exit_code=1

        echo ""
        echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        echo "API & Connectivity"
        echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        check_api_health || exit_code=1
        check_database_connectivity || exit_code=1
        check_redis_connectivity || exit_code=1

        echo ""
        echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        echo "Resources"
        echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        check_disk_usage
        check_container_resources

        if [[ "$VERBOSE" == true ]]; then
            echo ""
            echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
            echo "Logs & Backups"
            echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
            check_log_errors
            check_backup_status
        fi

        echo ""
    }

    if [[ "$CONTINUOUS" == true ]]; then
        log_info "Starting continuous monitoring (Ctrl+C to stop)"
        while true; do
            clear
            run_checks
            sleep 60
        done
    else
        run_checks
    fi

    if [[ "$GENERATE_REPORT" == true ]]; then
        generate_report
    fi

    echo "╔════════════════════════════════════════════════════════════════╗"
    if [[ "$exit_code" -eq 0 ]]; then
        echo "║              All Health Checks Passed ✓                       ║"
    else
        echo "║           Some Health Checks Failed ✗                         ║"
    fi
    echo "╚════════════════════════════════════════════════════════════════╝"

    exit $exit_code
}

main "$@"
