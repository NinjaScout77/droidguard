#!/usr/bin/env bash

# ============================================================================
# DroidGuard AI v2.0 - Production Deployment Script
# ============================================================================

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
BACKUP_DIR="${PROJECT_ROOT}/backups"
COMPOSE_FILE="${PROJECT_ROOT}/docker-compose.prod.yml"
ENV_FILE="${PROJECT_ROOT}/.env.production"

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

check_prerequisites() {
    log_info "Checking prerequisites..."

    # Check Docker
    if ! command -v docker &> /dev/null; then
        log_error "Docker is not installed"
        exit 1
    fi

    # Check Docker Compose
    if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
        log_error "Docker Compose is not installed"
        exit 1
    fi

    # Check .env.production
    if [[ ! -f "$ENV_FILE" ]]; then
        log_error ".env.production file not found"
        log_info "Please create .env.production from .env.production.example"
        exit 1
    fi

    log_success "Prerequisites check passed"
}

backup_database() {
    log_info "Creating database backup before deployment..."

    if docker ps | grep -q droidguard-db; then
        "${SCRIPT_DIR}/backup.sh" || {
            log_warning "Backup failed, but continuing deployment"
        }
    else
        log_warning "Database not running, skipping backup"
    fi
}

pull_latest_code() {
    log_info "Pulling latest code from repository..."

    cd "$PROJECT_ROOT"

    if [[ -d .git ]]; then
        git fetch origin
        git pull origin main || git pull origin master
        log_success "Code updated"
    else
        log_warning "Not a git repository, skipping pull"
    fi
}

build_images() {
    log_info "Building Docker images..."

    cd "$PROJECT_ROOT"

    # Export version from git tag or use latest
    export VERSION=$(git describe --tags --always 2>/dev/null || echo "latest")

    docker-compose -f "$COMPOSE_FILE" build --pull

    log_success "Images built successfully"
}

run_database_migrations() {
    log_info "Running database migrations..."

    docker-compose -f "$COMPOSE_FILE" run --rm backend alembic upgrade head

    log_success "Migrations completed"
}

start_services() {
    log_info "Starting services..."

    cd "$PROJECT_ROOT"

    # Determine which profiles to use
    PROFILES=""
    if grep -q "RAG_ENABLED=true" "$ENV_FILE"; then
        PROFILES="--profile rag"
    fi
    if grep -q "MOBSF_URL" "$ENV_FILE"; then
        PROFILES="$PROFILES --profile mobsf"
    fi

    # Start services
    docker-compose -f "$COMPOSE_FILE" $PROFILES up -d

    log_success "Services started"
}

pull_ollama_model() {
    log_info "Pulling Ollama model..."

    # Get model name from .env
    MODEL=$(grep OLLAMA_MODEL "$ENV_FILE" | cut -d '=' -f2 | tr -d '"' || echo "qwen2.5-coder:7b")

    # Wait for Ollama to be ready
    sleep 10

    docker-compose -f "$COMPOSE_FILE" exec -T ollama ollama pull "$MODEL" || {
        log_warning "Failed to pull Ollama model, will retry later"
    }

    log_success "Ollama model pulled"
}

wait_for_services() {
    log_info "Waiting for services to be healthy..."

    local max_attempts=60
    local attempt=0

    while [[ $attempt -lt $max_attempts ]]; do
        if curl -sf http://localhost/health > /dev/null 2>&1; then
            log_success "Services are healthy"
            return 0
        fi

        attempt=$((attempt + 1))
        echo -n "."
        sleep 5
    done

    log_error "Services failed to become healthy"
    return 1
}

show_status() {
    log_info "Deployment status:"
    echo ""
    docker-compose -f "$COMPOSE_FILE" ps
    echo ""
    log_info "Logs (last 20 lines):"
    docker-compose -f "$COMPOSE_FILE" logs --tail=20
}

cleanup_old_images() {
    log_info "Cleaning up old Docker images..."

    docker image prune -f

    log_success "Cleanup completed"
}

main() {
    echo "╔════════════════════════════════════════════════════════════════╗"
    echo "║         DroidGuard AI v2.0 - Production Deployment            ║"
    echo "╚════════════════════════════════════════════════════════════════╝"
    echo ""

    # Parse arguments
    SKIP_BACKUP=false
    SKIP_PULL=false
    SKIP_MIGRATION=false

    while [[ $# -gt 0 ]]; do
        case $1 in
            --skip-backup)
                SKIP_BACKUP=true
                shift
                ;;
            --skip-pull)
                SKIP_PULL=true
                shift
                ;;
            --skip-migration)
                SKIP_MIGRATION=true
                shift
                ;;
            --help)
                echo "Usage: $0 [OPTIONS]"
                echo ""
                echo "Options:"
                echo "  --skip-backup      Skip database backup"
                echo "  --skip-pull        Skip git pull"
                echo "  --skip-migration   Skip database migrations"
                echo "  --help             Show this help message"
                exit 0
                ;;
            *)
                log_error "Unknown option: $1"
                exit 1
                ;;
        esac
    done

    # Deployment steps
    check_prerequisites

    if [[ "$SKIP_BACKUP" == false ]]; then
        backup_database
    fi

    if [[ "$SKIP_PULL" == false ]]; then
        pull_latest_code
    fi

    build_images

    if [[ "$SKIP_MIGRATION" == false ]]; then
        run_database_migrations
    fi

    start_services
    pull_ollama_model
    wait_for_services
    show_status
    cleanup_old_images

    echo ""
    echo "╔════════════════════════════════════════════════════════════════╗"
    echo "║              Deployment Completed Successfully!               ║"
    echo "╚════════════════════════════════════════════════════════════════╝"
    echo ""
    log_info "API URL: https://$(hostname)"
    log_info "Health Check: https://$(hostname)/health"
    log_info "API Docs: https://$(hostname)/docs"
    echo ""
}

main "$@"
