#!/usr/bin/env bash

# ============================================================================
# DroidGuard AI v2.0 - Database Backup Script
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
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
BACKUP_RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-7}"

# Database configuration (from environment or defaults)
POSTGRES_HOST="${POSTGRES_HOST:-db}"
POSTGRES_DB="${POSTGRES_DB:-droidguard}"
POSTGRES_USER="${POSTGRES_USER:-droidguard}"
POSTGRES_PASSWORD="${POSTGRES_PASSWORD:-}"

# S3 configuration (optional)
S3_BUCKET="${S3_BUCKET:-}"
S3_REGION="${S3_REGION:-us-east-1}"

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

create_backup_dir() {
    log_info "Creating backup directory..."
    mkdir -p "$BACKUP_DIR"
}

backup_database() {
    log_info "Backing up PostgreSQL database..."

    local backup_file="${BACKUP_DIR}/db_${TIMESTAMP}.sql.gz"

    # Create database backup
    docker-compose -f "$COMPOSE_FILE" exec -T db pg_dump \
        -U "$POSTGRES_USER" \
        -d "$POSTGRES_DB" \
        --no-owner \
        --no-acl \
        --clean \
        --if-exists \
        | gzip > "$backup_file"

    if [[ -f "$backup_file" ]]; then
        log_success "Database backup created: $backup_file"
        echo "$backup_file"
    else
        log_error "Database backup failed"
        return 1
    fi
}

backup_storage() {
    log_info "Backing up storage volumes..."

    local storage_backup="${BACKUP_DIR}/storage_${TIMESTAMP}.tar.gz"

    # Backup APK storage, reports, and evidence
    docker run --rm \
        -v droidguard_apk_storage:/apks:ro \
        -v droidguard_report_storage:/reports:ro \
        -v droidguard_evidence_storage:/evidence:ro \
        -v "${BACKUP_DIR}:/backup" \
        alpine:latest \
        tar czf "/backup/storage_${TIMESTAMP}.tar.gz" /apks /reports /evidence 2>/dev/null || true

    if [[ -f "$storage_backup" ]]; then
        log_success "Storage backup created: $storage_backup"
        echo "$storage_backup"
    else
        log_warning "Storage backup failed or no data to backup"
    fi
}

upload_to_s3() {
    local file=$1

    if [[ -z "$S3_BUCKET" ]]; then
        log_info "S3 bucket not configured, skipping upload"
        return 0
    fi

    log_info "Uploading to S3: s3://${S3_BUCKET}/"

    if command -v aws &> /dev/null; then
        aws s3 cp "$file" "s3://${S3_BUCKET}/backups/$(basename "$file")" \
            --region "$S3_REGION" \
            --storage-class STANDARD_IA

        log_success "Uploaded to S3"
    else
        log_warning "AWS CLI not installed, skipping S3 upload"
    fi
}

cleanup_old_backups() {
    log_info "Cleaning up backups older than ${BACKUP_RETENTION_DAYS} days..."

    find "$BACKUP_DIR" -name "db_*.sql.gz" -mtime +${BACKUP_RETENTION_DAYS} -delete
    find "$BACKUP_DIR" -name "storage_*.tar.gz" -mtime +${BACKUP_RETENTION_DAYS} -delete

    log_success "Old backups cleaned up"
}

verify_backup() {
    local backup_file=$1

    log_info "Verifying backup integrity..."

    if gzip -t "$backup_file" 2>/dev/null; then
        log_success "Backup verification passed"
        return 0
    else
        log_error "Backup verification failed"
        return 1
    fi
}

create_backup_metadata() {
    local backup_file=$1

    log_info "Creating backup metadata..."

    local metadata_file="${backup_file}.meta"
    local file_size=$(du -h "$backup_file" | cut -f1)

    cat > "$metadata_file" <<EOF
{
  "backup_timestamp": "${TIMESTAMP}",
  "backup_file": "$(basename "$backup_file")",
  "file_size": "${file_size}",
  "database": "${POSTGRES_DB}",
  "host": "${POSTGRES_HOST}",
  "created_at": "$(date -u +"%Y-%m-%dT%H:%M:%SZ")",
  "retention_days": ${BACKUP_RETENTION_DAYS}
}
EOF

    log_success "Metadata created: $metadata_file"
}

main() {
    echo "╔════════════════════════════════════════════════════════════════╗"
    echo "║           DroidGuard AI v2.0 - Backup Service                 ║"
    echo "╚════════════════════════════════════════════════════════════════╝"
    echo ""

    # Check if running in Docker
    if [[ -f /.dockerenv ]]; then
        log_info "Running inside Docker container"

        # If BACKUP_SCHEDULE is set, run as cron job
        if [[ -n "${BACKUP_SCHEDULE:-}" ]]; then
            log_info "Setting up cron schedule: $BACKUP_SCHEDULE"

            # Create crontab
            echo "$BACKUP_SCHEDULE /usr/local/bin/backup.sh" | crontab -

            # Start cron
            log_info "Starting cron daemon..."
            crond -f -l 2
            exit 0
        fi
    fi

    # Run backup
    create_backup_dir

    # Backup database
    db_backup=$(backup_database)
    if [[ -n "$db_backup" ]]; then
        verify_backup "$db_backup"
        create_backup_metadata "$db_backup"
        upload_to_s3 "$db_backup"
    fi

    # Backup storage
    storage_backup=$(backup_storage)
    if [[ -n "$storage_backup" ]]; then
        upload_to_s3 "$storage_backup"
    fi

    # Cleanup old backups
    cleanup_old_backups

    echo ""
    echo "╔════════════════════════════════════════════════════════════════╗"
    echo "║                Backup Completed Successfully!                  ║"
    echo "╚════════════════════════════════════════════════════════════════╝"
    echo ""
    log_info "Backup location: $BACKUP_DIR"
    log_info "Database backup: $db_backup"
    if [[ -n "$storage_backup" ]]; then
        log_info "Storage backup: $storage_backup"
    fi
}

main "$@"
