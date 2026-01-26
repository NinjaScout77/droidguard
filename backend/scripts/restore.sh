#!/usr/bin/env bash

# ============================================================================
# DroidGuard AI v2.0 - Database Restore Script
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
BACKUP_DIR="${BACKUP_DIR:-${PROJECT_ROOT}/backups}"
COMPOSE_FILE="${PROJECT_ROOT}/docker-compose.prod.yml"

# Database configuration
POSTGRES_DB="${POSTGRES_DB:-droidguard}"
POSTGRES_USER="${POSTGRES_USER:-droidguard}"

# Functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

list_available_backups() {
    log_info "Available backups:"
    echo ""

    local backups=$(find "$BACKUP_DIR" -name "db_*.sql.gz" -type f | sort -r)

    if [[ -z "$backups" ]]; then
        log_warning "No backups found in $BACKUP_DIR"
        return 1
    fi

    local count=1
    while IFS= read -r backup; do
        local size=$(du -h "$backup" | cut -f1)
        local date=$(basename "$backup" | sed 's/db_\(.*\)\.sql\.gz/\1/')
        echo "  $count) $date ($size)"
        count=$((count + 1))
    done <<< "$backups"

    echo ""
}

select_backup() {
    local backups=$(find "$BACKUP_DIR" -name "db_*.sql.gz" -type f | sort -r)
    local backup_array=()

    while IFS= read -r backup; do
        backup_array+=("$backup")
    done <<< "$backups"

    if [[ -z "${1:-}" ]]; then
        # Interactive mode
        read -p "Select backup number (or 'q' to quit): " selection

        if [[ "$selection" == "q" ]]; then
            log_info "Restore cancelled"
            exit 0
        fi

        if [[ ! "$selection" =~ ^[0-9]+$ ]] || [[ $selection -lt 1 ]] || [[ $selection -gt ${#backup_array[@]} ]]; then
            log_error "Invalid selection"
            exit 1
        fi

        echo "${backup_array[$((selection - 1))]}"
    else
        # Backup file provided as argument
        if [[ -f "$1" ]]; then
            echo "$1"
        else
            log_error "Backup file not found: $1"
            exit 1
        fi
    fi
}

confirm_restore() {
    local backup_file=$1

    log_warning "This will OVERWRITE the current database!"
    log_warning "Backup file: $backup_file"
    echo ""
    read -p "Are you sure you want to continue? (yes/no): " confirmation

    if [[ "$confirmation" != "yes" ]]; then
        log_info "Restore cancelled"
        exit 0
    fi
}

create_pre_restore_backup() {
    log_info "Creating pre-restore backup..."

    "${SCRIPT_DIR}/backup.sh"

    log_success "Pre-restore backup created"
}

stop_backend() {
    log_info "Stopping backend service..."

    docker-compose -f "$COMPOSE_FILE" stop backend

    log_success "Backend stopped"
}

restore_database() {
    local backup_file=$1

    log_info "Restoring database from: $backup_file"

    # Drop existing connections
    docker-compose -f "$COMPOSE_FILE" exec -T db psql \
        -U "$POSTGRES_USER" \
        -d postgres \
        -c "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = '$POSTGRES_DB' AND pid <> pg_backend_pid();" \
        2>/dev/null || true

    # Restore database
    gunzip < "$backup_file" | docker-compose -f "$COMPOSE_FILE" exec -T db psql \
        -U "$POSTGRES_USER" \
        -d "$POSTGRES_DB"

    log_success "Database restored successfully"
}

restore_storage() {
    local storage_backup="${1:-}"

    if [[ -z "$storage_backup" ]]; then
        log_info "No storage backup specified, skipping storage restore"
        return 0
    fi

    if [[ ! -f "$storage_backup" ]]; then
        log_warning "Storage backup not found: $storage_backup"
        return 0
    fi

    log_info "Restoring storage from: $storage_backup"

    # Restore storage volumes
    docker run --rm \
        -v droidguard_apk_storage:/apks \
        -v droidguard_report_storage:/reports \
        -v droidguard_evidence_storage:/evidence \
        -v "$(dirname "$storage_backup"):/backup:ro" \
        alpine:latest \
        tar xzf "/backup/$(basename "$storage_backup")"

    log_success "Storage restored successfully"
}

start_backend() {
    log_info "Starting backend service..."

    docker-compose -f "$COMPOSE_FILE" up -d backend

    log_success "Backend started"
}

verify_restore() {
    log_info "Verifying restore..."

    # Wait for backend to be ready
    sleep 5

    # Check database connectivity
    if docker-compose -f "$COMPOSE_FILE" exec -T db psql \
        -U "$POSTGRES_USER" \
        -d "$POSTGRES_DB" \
        -c "SELECT 1" > /dev/null 2>&1; then
        log_success "Database verification passed"
    else
        log_error "Database verification failed"
        return 1
    fi

    # Check backend health
    if curl -sf http://localhost/health > /dev/null 2>&1; then
        log_success "Backend health check passed"
    else
        log_warning "Backend health check failed"
    fi
}

main() {
    echo "╔════════════════════════════════════════════════════════════════╗"
    echo "║          DroidGuard AI v2.0 - Restore Service                 ║"
    echo "╚════════════════════════════════════════════════════════════════╝"
    echo ""

    # Parse arguments
    BACKUP_FILE="${1:-}"
    STORAGE_FILE="${2:-}"
    SKIP_BACKUP=false

    while [[ $# -gt 0 ]]; do
        case $1 in
            --skip-backup)
                SKIP_BACKUP=true
                shift
                ;;
            --help)
                echo "Usage: $0 [BACKUP_FILE] [STORAGE_FILE] [OPTIONS]"
                echo ""
                echo "Arguments:"
                echo "  BACKUP_FILE    Path to database backup file (optional, will prompt)"
                echo "  STORAGE_FILE   Path to storage backup file (optional)"
                echo ""
                echo "Options:"
                echo "  --skip-backup  Skip pre-restore backup"
                echo "  --help         Show this help message"
                exit 0
                ;;
            *)
                shift
                ;;
        esac
    done

    # List available backups
    list_available_backups || exit 1

    # Select backup
    backup_file=$(select_backup "$BACKUP_FILE")

    # Confirm restore
    confirm_restore "$backup_file"

    # Create pre-restore backup
    if [[ "$SKIP_BACKUP" == false ]]; then
        create_pre_restore_backup
    fi

    # Restore process
    stop_backend
    restore_database "$backup_file"

    if [[ -n "$STORAGE_FILE" ]]; then
        restore_storage "$STORAGE_FILE"
    fi

    start_backend
    verify_restore

    echo ""
    echo "╔════════════════════════════════════════════════════════════════╗"
    echo "║               Restore Completed Successfully!                  ║"
    echo "╚════════════════════════════════════════════════════════════════╝"
    echo ""
    log_info "Database restored from: $backup_file"
    if [[ -n "$STORAGE_FILE" ]]; then
        log_info "Storage restored from: $STORAGE_FILE"
    fi
}

main "$@"
