# DroidGuard AI v2.0 - Production Deployment Guide

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [System Requirements](#system-requirements)
3. [Pre-Deployment Checklist](#pre-deployment-checklist)
4. [Initial Setup](#initial-setup)
5. [SSL/TLS Configuration](#ssltls-configuration)
6. [Deployment Steps](#deployment-steps)
7. [Post-Deployment Verification](#post-deployment-verification)
8. [Backup and Restore](#backup-and-restore)
9. [Monitoring](#monitoring)
10. [Troubleshooting](#troubleshooting)
11. [Scaling](#scaling)
12. [Security Best Practices](#security-best-practices)
13. [Maintenance](#maintenance)

---

## Prerequisites

### Software Requirements

| Component | Minimum Version | Recommended Version | Purpose |
|-----------|----------------|---------------------|---------|
| Docker | 24.0+ | 25.0+ | Container runtime |
| Docker Compose | 2.20+ | 2.23+ | Multi-container orchestration |
| Git | 2.30+ | Latest | Source control |
| OpenSSL | 1.1+ | 3.0+ | SSL certificate generation |
| Python | 3.11+ | 3.12+ | Backup scripts (if running locally) |
| Bash | 4.0+ | 5.0+ | Deployment scripts |

### Hardware Requirements

#### Minimum Configuration
- **CPU**: 4 cores
- **RAM**: 16 GB
- **Disk**: 100 GB SSD
- **Network**: 1 Gbps

#### Recommended Configuration
- **CPU**: 8 cores (16 threads)
- **RAM**: 32 GB
- **Disk**: 500 GB NVMe SSD
- **Network**: 10 Gbps

#### Production Configuration
- **CPU**: 16 cores (32 threads)
- **RAM**: 64 GB
- **Disk**: 1 TB NVMe SSD (RAID 10)
- **Network**: 10 Gbps
- **GPU**: Optional - NVIDIA GPU with 8GB+ VRAM for faster LLM inference

### Operating System

**Supported**:
- Ubuntu 22.04 LTS (recommended)
- Ubuntu 24.04 LTS
- Debian 12
- RHEL 9
- Rocky Linux 9

**Not Recommended**:
- macOS (development only)
- Windows (use WSL2 for development)

---

## System Requirements

### Disk Space Breakdown

```
Total: ~500 GB recommended
├── Docker images: ~50 GB
├── APK storage: ~200 GB
├── Database: ~50 GB
├── Reports: ~100 GB
├── Evidence: ~50 GB
├── Backups: ~50 GB
└── System/Logs: ~20 GB
```

### Network Requirements

- **Inbound**:
  - Port 80 (HTTP - redirects to HTTPS)
  - Port 443 (HTTPS)
  - Port 22 (SSH - restricted to admin IPs)

- **Outbound**:
  - Port 443 (HTTPS - for package downloads, updates)
  - Port 80 (HTTP - for Let's Encrypt challenges)

### Firewall Configuration

```bash
# UFW (Ubuntu/Debian)
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable

# Firewalld (RHEL/Rocky)
sudo firewall-cmd --permanent --add-service=ssh
sudo firewall-cmd --permanent --add-service=http
sudo firewall-cmd --permanent --add-service=https
sudo firewall-cmd --reload
```

---

## Pre-Deployment Checklist

### Security Checklist

- [ ] Server has latest security updates installed
- [ ] SSH key-based authentication configured
- [ ] Root login disabled
- [ ] Firewall configured (only ports 22, 80, 443 open)
- [ ] fail2ban installed and configured
- [ ] Automatic security updates enabled
- [ ] SSL certificates obtained (or Let's Encrypt configured)
- [ ] Strong passwords generated for all services
- [ ] `.env.production` secrets generated and secured
- [ ] Database backups configured
- [ ] Monitoring and alerting configured

### Performance Checklist

- [ ] Sufficient disk space available (500 GB+)
- [ ] Sufficient RAM (32 GB+ recommended)
- [ ] SSD/NVMe storage configured
- [ ] Docker storage driver optimized (overlay2)
- [ ] System swap configured (equal to RAM)
- [ ] File descriptor limits increased
- [ ] Docker resource limits configured

### Backup Checklist

- [ ] Backup storage location configured
- [ ] S3 bucket created (if using cloud backups)
- [ ] Backup schedule configured
- [ ] Backup retention policy set
- [ ] Restore procedure tested
- [ ] Backup monitoring configured

---

## Initial Setup

### 1. Clone Repository

```bash
# Clone the repository
git clone https://github.com/your-org/droidguard-ai-v2.git
cd droidguard-ai-v2/backend

# Verify you're on the main branch
git branch
```

### 2. Configure Environment

```bash
# Copy production environment template
cp .env.production.example .env.production

# Generate secrets
openssl rand -hex 32  # JWT_SECRET
openssl rand -hex 32  # POSTGRES_PASSWORD
openssl rand -hex 32  # REDIS_PASSWORD
openssl rand -hex 32  # API_KEY_SECRET

# Edit configuration
nano .env.production
```

**Critical Variables to Set**:

```env
# Database
POSTGRES_PASSWORD=<generated-password>
DATABASE_URL=postgresql+asyncpg://droidguard:<generated-password>@db:5432/droidguard

# Redis
REDIS_PASSWORD=<generated-password>
REDIS_URL=redis://:<generated-password>@redis:6379/0

# Authentication
JWT_SECRET=<generated-secret>
API_KEY_SECRET=<generated-secret>

# Application
API_BASE_URL=https://your-domain.com
CORS_ORIGINS=https://your-domain.com

# Email (if enabled)
SMTP_HOST=smtp.gmail.com
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=<app-password>

# Backup (if using S3)
S3_BUCKET=your-backup-bucket
S3_ACCESS_KEY=<aws-access-key>
S3_SECRET_KEY=<aws-secret-key>
```

### 3. Prepare Directories

```bash
# Create required directories
sudo mkdir -p /var/backups/droidguard
sudo mkdir -p /var/log/droidguard
sudo mkdir -p /etc/droidguard/ssl

# Set permissions
sudo chown -R $USER:$USER /var/backups/droidguard
sudo chown -R $USER:$USER /var/log/droidguard
sudo chmod 750 /etc/droidguard/ssl
```

### 4. System Optimization

```bash
# Increase file descriptor limits
sudo tee -a /etc/security/limits.conf <<EOF
* soft nofile 65536
* hard nofile 65536
EOF

# Increase inotify limits
sudo tee -a /etc/sysctl.conf <<EOF
fs.inotify.max_user_watches=524288
fs.inotify.max_user_instances=512
EOF

# Apply sysctl changes
sudo sysctl -p

# Configure Docker storage driver
sudo tee /etc/docker/daemon.json <<EOF
{
  "storage-driver": "overlay2",
  "log-driver": "json-file",
  "log-opts": {
    "max-size": "10m",
    "max-file": "3"
  }
}
EOF

# Restart Docker
sudo systemctl restart docker
```

---

## SSL/TLS Configuration

### Option 1: Let's Encrypt (Recommended)

```bash
# Install certbot
sudo apt-get update
sudo apt-get install -y certbot

# Set your domain in .env.production
LETSENCRYPT_EMAIL=admin@your-domain.com
LETSENCRYPT_DOMAIN=your-domain.com

# Create directory for Let's Encrypt challenges
mkdir -p nginx/certbot

# Obtain certificate (ensure DNS points to your server)
sudo certbot certonly --standalone \
  --email admin@your-domain.com \
  --agree-tos \
  --no-eff-email \
  -d your-domain.com

# Copy certificates to nginx directory
sudo cp /etc/letsencrypt/live/your-domain.com/fullchain.pem \
  /etc/droidguard/ssl/cert.pem
sudo cp /etc/letsencrypt/live/your-domain.com/privkey.pem \
  /etc/droidguard/ssl/key.pem

# Set permissions
sudo chmod 644 /etc/droidguard/ssl/cert.pem
sudo chmod 600 /etc/droidguard/ssl/key.pem

# Setup auto-renewal
sudo crontab -e
# Add: 0 3 * * * certbot renew --quiet --deploy-hook "docker restart droidguard-nginx"
```

### Option 2: Self-Signed Certificate (Development/Testing Only)

```bash
# Generate self-signed certificate
sudo openssl req -x509 -nodes -days 365 -newkey rsa:4096 \
  -keyout /etc/droidguard/ssl/key.pem \
  -out /etc/droidguard/ssl/cert.pem \
  -subj "/C=US/ST=State/L=City/O=Organization/CN=your-domain.com"

# Set permissions
sudo chmod 644 /etc/droidguard/ssl/cert.pem
sudo chmod 600 /etc/droidguard/ssl/key.pem
```

### Option 3: Commercial Certificate

```bash
# Generate CSR
openssl req -new -newkey rsa:4096 -nodes \
  -keyout /etc/droidguard/ssl/key.pem \
  -out /etc/droidguard/ssl/cert.csr \
  -subj "/C=US/ST=State/L=City/O=Organization/CN=your-domain.com"

# Submit CSR to certificate authority
# Download certificate and intermediate chain

# Combine certificate with chain
cat your-certificate.crt intermediate.crt > /etc/droidguard/ssl/cert.pem

# Set permissions
sudo chmod 644 /etc/droidguard/ssl/cert.pem
sudo chmod 600 /etc/droidguard/ssl/key.pem
```

### Update docker-compose.prod.yml

```yaml
services:
  nginx:
    volumes:
      - /etc/droidguard/ssl:/etc/nginx/ssl:ro
```

---

## Deployment Steps

### Automated Deployment (Recommended)

```bash
# Make scripts executable
chmod +x scripts/deploy.sh
chmod +x scripts/backup.sh
chmod +x scripts/restore.sh
chmod +x scripts/health-check.sh

# Run deployment
./scripts/deploy.sh

# What deploy.sh does:
# 1. Checks prerequisites
# 2. Creates backup of existing database (if running)
# 3. Pulls latest code from git
# 4. Builds Docker images
# 5. Runs database migrations
# 6. Starts services with health checks
# 7. Pulls Ollama model
# 8. Waits for services to be healthy
# 9. Shows deployment status
# 10. Cleans up old images
```

**Deployment Options**:

```bash
# Skip backup (first deployment)
./scripts/deploy.sh --skip-backup

# Skip git pull (already updated)
./scripts/deploy.sh --skip-pull

# Skip migrations (no schema changes)
./scripts/deploy.sh --skip-migration

# Combine options
./scripts/deploy.sh --skip-backup --skip-pull
```

### Manual Deployment

If you prefer manual control:

```bash
# 1. Build images
docker-compose -f docker-compose.prod.yml build --pull

# 2. Create volumes
docker volume create droidguard_postgres_data
docker volume create droidguard_apk_storage
docker volume create droidguard_report_storage
docker volume create droidguard_evidence_storage

# 3. Start database first
docker-compose -f docker-compose.prod.yml up -d db redis

# 4. Wait for database to be ready
sleep 10

# 5. Run migrations
docker-compose -f docker-compose.prod.yml run --rm backend alembic upgrade head

# 6. Start all services
docker-compose -f docker-compose.prod.yml up -d

# 7. Check status
docker-compose -f docker-compose.prod.yml ps
```

### Deploying Optional Services

```bash
# Enable RAG (vector search)
docker-compose -f docker-compose.prod.yml --profile rag up -d

# Enable MobSF integration
docker-compose -f docker-compose.prod.yml --profile mobsf up -d

# Enable monitoring (Prometheus + Grafana)
docker-compose -f docker-compose.prod.yml --profile monitoring up -d

# Enable multiple profiles
docker-compose -f docker-compose.prod.yml \
  --profile rag \
  --profile mobsf \
  --profile monitoring \
  up -d
```

---

## Post-Deployment Verification

### Automated Health Check

```bash
# Run comprehensive health check
./scripts/health-check.sh

# Verbose output
./scripts/health-check.sh --verbose

# Generate detailed report
./scripts/health-check.sh --report

# Continuous monitoring
./scripts/health-check.sh --continuous
```

### Manual Verification

#### 1. Check Service Status

```bash
# All services should be "Up" and "healthy"
docker-compose -f docker-compose.prod.yml ps

# Expected output:
# NAME                STATUS              PORTS
# droidguard-nginx    Up (healthy)        80/tcp, 443/tcp
# droidguard-backend  Up (healthy)        8000/tcp
# droidguard-db       Up (healthy)        5432/tcp
# droidguard-redis    Up (healthy)        6379/tcp
# droidguard-ollama   Up (healthy)        11434/tcp
```

#### 2. Test API Health Endpoint

```bash
# Test HTTP (should redirect to HTTPS)
curl -I http://localhost/health

# Test HTTPS
curl -k https://localhost/health

# Expected response:
# {
#   "status": "healthy",
#   "version": "2.0.0",
#   "timestamp": "2024-01-20T10:30:00Z",
#   "services": {
#     "database": "healthy",
#     "redis": "healthy",
#     "ollama": "healthy"
#   }
# }
```

#### 3. Test API Documentation

```bash
# API docs (if enabled)
curl https://localhost/docs

# OpenAPI spec
curl https://localhost/openapi.json
```

#### 4. Test WebSocket Connection

```bash
# Using wscat (install: npm install -g wscat)
wscat -c wss://localhost/ws/scans/test-scan-id
```

#### 5. Check Logs

```bash
# View all logs
docker-compose -f docker-compose.prod.yml logs

# Follow logs in real-time
docker-compose -f docker-compose.prod.yml logs -f

# Logs for specific service
docker-compose -f docker-compose.prod.yml logs backend
docker-compose -f docker-compose.prod.yml logs nginx

# Check for errors
docker-compose -f docker-compose.prod.yml logs | grep -i error
```

#### 6. Test Database Connection

```bash
# Connect to database
docker-compose -f docker-compose.prod.yml exec db psql -U droidguard -d droidguard

# Run test query
\dt  # List tables
SELECT COUNT(*) FROM users;
\q   # Quit
```

#### 7. Test Redis Connection

```bash
# Connect to Redis
docker-compose -f docker-compose.prod.yml exec redis redis-cli -a <REDIS_PASSWORD>

# Test commands
PING  # Should return PONG
INFO  # Should show Redis stats
QUIT
```

#### 8. Test Ollama Model

```bash
# List loaded models
docker-compose -f docker-compose.prod.yml exec ollama ollama list

# Test model inference
docker-compose -f docker-compose.prod.yml exec ollama ollama run qwen2.5-coder:14b "Hello, test"
```

#### 9. Verify SSL Certificate

```bash
# Check certificate details
openssl s_client -connect localhost:443 -servername your-domain.com < /dev/null

# Check certificate expiry
echo | openssl s_client -connect localhost:443 2>/dev/null | openssl x509 -noout -dates
```

#### 10. Test APK Upload

```bash
# Upload test APK
curl -X POST https://localhost/api/v1/apks/upload \
  -H "Authorization: Bearer <your-token>" \
  -F "file=@test.apk"
```

---

## Backup and Restore

### Automated Backups

#### Configure Backup Schedule

```bash
# Edit .env.production
BACKUP_SCHEDULE=0 2 * * *  # Daily at 2 AM
BACKUP_RETENTION_DAYS=7

# S3 backup (optional)
S3_BUCKET=your-backup-bucket
S3_REGION=us-east-1
S3_ACCESS_KEY=<your-access-key>
S3_SECRET_KEY=<your-secret-key>

# Restart backup service
docker-compose -f docker-compose.prod.yml restart backup
```

#### Manual Backup

```bash
# Run backup script
./scripts/backup.sh

# What it backs up:
# 1. PostgreSQL database (compressed SQL dump)
# 2. Storage volumes (APKs, reports, evidence)
# 3. Uploads to S3 (if configured)
# 4. Creates metadata file
# 5. Cleans up old backups

# Backups saved to:
# /var/backups/droidguard/db_YYYYMMDD_HHMMSS.sql.gz
# /var/backups/droidguard/storage_YYYYMMDD_HHMMSS.tar.gz
```

### Restore from Backup

#### Interactive Restore

```bash
# Run restore script (interactive)
./scripts/restore.sh

# It will:
# 1. List available backups
# 2. Let you select one
# 3. Ask for confirmation
# 4. Create pre-restore backup
# 5. Stop backend service
# 6. Restore database
# 7. Restore storage (if selected)
# 8. Start backend service
# 9. Verify restore
```

#### Non-Interactive Restore

```bash
# Restore specific backup
./scripts/restore.sh /var/backups/droidguard/db_20240120_020000.sql.gz

# Skip pre-restore backup
./scripts/restore.sh --skip-backup <backup-file>

# Restore with storage
./scripts/restore.sh <db-backup> <storage-backup>
```

### Backup Verification

```bash
# List all backups
ls -lh /var/backups/droidguard/

# Check backup integrity
gzip -t /var/backups/droidguard/db_*.sql.gz

# View backup metadata
cat /var/backups/droidguard/db_20240120_020000.sql.gz.meta
```

### Disaster Recovery

```bash
# 1. Stop all services
docker-compose -f docker-compose.prod.yml down

# 2. Backup current volumes (just in case)
docker run --rm \
  -v droidguard_postgres_data:/source:ro \
  -v /var/backups/droidguard/disaster:/backup \
  alpine tar czf /backup/disaster_postgres.tar.gz -C /source .

# 3. Remove corrupted volumes
docker volume rm droidguard_postgres_data
docker volume rm droidguard_apk_storage

# 4. Recreate volumes
docker volume create droidguard_postgres_data
docker volume create droidguard_apk_storage

# 5. Restore from backup
./scripts/restore.sh --skip-backup <last-good-backup>

# 6. Verify and restart
./scripts/health-check.sh
```

---

## Monitoring

### Health Check Monitoring

```bash
# Setup cron job for regular health checks
crontab -e

# Add:
*/15 * * * * /path/to/scripts/health-check.sh >> /var/log/droidguard/health.log 2>&1

# Email alerts on failure
*/15 * * * * /path/to/scripts/health-check.sh || mail -s "DroidGuard Health Check Failed" admin@your-domain.com
```

### Prometheus + Grafana (Optional)

```bash
# Enable monitoring profile
docker-compose -f docker-compose.prod.yml --profile monitoring up -d

# Access Grafana
# URL: https://your-domain.com:3000
# Username: admin
# Password: <GRAFANA_ADMIN_PASSWORD from .env>

# Import DroidGuard dashboard
# Dashboard ID: (will be provided in future release)
```

### Log Monitoring

```bash
# View real-time logs
docker-compose -f docker-compose.prod.yml logs -f backend

# Search logs
docker-compose -f docker-compose.prod.yml logs backend | grep ERROR

# Export logs
docker-compose -f docker-compose.prod.yml logs --since 24h > /var/log/droidguard/export.log

# Log rotation (configure in .env.production)
LOG_MAX_BYTES=10485760    # 10MB
LOG_BACKUP_COUNT=10
```

### Metrics Endpoints

```bash
# Application metrics (if enabled)
curl https://localhost:9091/metrics

# Nginx status
curl http://localhost/nginx_status

# Container stats
docker stats

# Disk usage
docker system df
```

### Alerting

Configure email alerts in `.env.production`:

```env
EMAIL_ENABLED=true
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=<app-password>
ALERT_RECIPIENTS=admin@your-domain.com,security@your-domain.com
```

---

## Troubleshooting

### Service Won't Start

```bash
# Check logs
docker-compose -f docker-compose.prod.yml logs <service-name>

# Check container status
docker-compose -f docker-compose.prod.yml ps

# Inspect container
docker inspect <container-name>

# Common fixes:
# 1. Port conflict
sudo lsof -i :80
sudo lsof -i :443

# 2. Permission issues
ls -la /var/backups/droidguard
ls -la /etc/droidguard/ssl

# 3. Resource limits
docker stats
free -h
df -h
```

### Database Connection Failed

```bash
# Check database is running
docker-compose -f docker-compose.prod.yml ps db

# Test connection
docker-compose -f docker-compose.prod.yml exec db psql -U droidguard -d droidguard -c "SELECT 1;"

# Check credentials
grep POSTGRES .env.production

# Reset database (WARNING: destroys data)
docker-compose -f docker-compose.prod.yml down -v
docker volume rm droidguard_postgres_data
./scripts/deploy.sh
```

### Redis Connection Failed

```bash
# Check Redis is running
docker-compose -f docker-compose.prod.yml ps redis

# Test connection
docker-compose -f docker-compose.prod.yml exec redis redis-cli -a <REDIS_PASSWORD> PING

# Check password
grep REDIS_PASSWORD .env.production

# Flush Redis (clears cache)
docker-compose -f docker-compose.prod.yml exec redis redis-cli -a <REDIS_PASSWORD> FLUSHALL
```

### Ollama Model Issues

```bash
# Check Ollama is running
docker-compose -f docker-compose.prod.yml ps ollama

# List models
docker-compose -f docker-compose.prod.yml exec ollama ollama list

# Pull model manually
docker-compose -f docker-compose.prod.yml exec ollama ollama pull qwen2.5-coder:14b

# Check Ollama logs
docker-compose -f docker-compose.prod.yml logs ollama

# Test model
docker-compose -f docker-compose.prod.yml exec ollama ollama run qwen2.5-coder:14b "test"
```

### SSL Certificate Issues

```bash
# Verify certificate files exist
ls -la /etc/droidguard/ssl/

# Check certificate validity
openssl x509 -in /etc/droidguard/ssl/cert.pem -text -noout

# Check certificate matches key
openssl x509 -in /etc/droidguard/ssl/cert.pem -noout -modulus | md5sum
openssl rsa -in /etc/droidguard/ssl/key.pem -noout -modulus | md5sum
# Hashes should match

# Renew Let's Encrypt
sudo certbot renew
sudo cp /etc/letsencrypt/live/your-domain.com/fullchain.pem /etc/droidguard/ssl/cert.pem
sudo cp /etc/letsencrypt/live/your-domain.com/privkey.pem /etc/droidguard/ssl/key.pem
docker-compose -f docker-compose.prod.yml restart nginx
```

### High Memory Usage

```bash
# Check container stats
docker stats

# Identify high-memory containers
docker stats --no-stream --format "table {{.Name}}\t{{.MemUsage}}" | sort -k 2 -h

# Adjust resource limits in .env.production
BACKEND_MEMORY_LIMIT=8G  # Increase if needed

# Restart with new limits
docker-compose -f docker-compose.prod.yml up -d
```

### Disk Space Issues

```bash
# Check disk usage
df -h

# Check Docker disk usage
docker system df

# Clean up Docker
docker system prune -a --volumes

# Clean old backups
find /var/backups/droidguard -name "*.sql.gz" -mtime +7 -delete

# Clean old logs
find /var/log/droidguard -name "*.log" -mtime +30 -delete
```

### Network Issues

```bash
# Check Docker network
docker network ls
docker network inspect droidguard_network

# Recreate network
docker-compose -f docker-compose.prod.yml down
docker network rm droidguard_network
docker-compose -f docker-compose.prod.yml up -d

# Check firewall
sudo ufw status
sudo iptables -L -n
```

---

## Scaling

### Vertical Scaling (Single Server)

```bash
# Increase resource limits in .env.production
BACKEND_CPU_LIMIT=8.0
BACKEND_MEMORY_LIMIT=16G
WORKERS=8

# Increase Ollama resources
OLLAMA_CPU_LIMIT=8.0
OLLAMA_MEMORY_LIMIT=16G

# Increase database connections
DB_POOL_SIZE=50
DB_MAX_OVERFLOW=20

# Apply changes
docker-compose -f docker-compose.prod.yml up -d
```

### Horizontal Scaling (Multiple Backend Instances)

Edit `docker-compose.prod.yml`:

```yaml
services:
  backend:
    deploy:
      replicas: 3  # Add this line
    # ... rest of config
```

```bash
# Start with multiple replicas
docker-compose -f docker-compose.prod.yml up -d --scale backend=3

# Verify load balancing
curl https://localhost/health
# Repeat - should hit different backends
```

### Database Scaling

#### Read Replicas

```yaml
services:
  db-replica:
    image: postgres:14-alpine
    environment:
      POSTGRES_PRIMARY_HOST: db
      POSTGRES_REPLICATION_MODE: slave
    # ... configure replication
```

#### Connection Pooling

Use PgBouncer:

```yaml
services:
  pgbouncer:
    image: pgbouncer/pgbouncer:latest
    environment:
      DATABASES: droidguard=host=db port=5432 dbname=droidguard
      POOL_MODE: transaction
      MAX_CLIENT_CONN: 1000
      DEFAULT_POOL_SIZE: 25
```

### Redis Clustering

For high availability:

```yaml
services:
  redis-sentinel:
    image: redis:7-alpine
    command: redis-sentinel /etc/redis/sentinel.conf

  redis-replica:
    image: redis:7-alpine
    command: redis-server --slaveof redis 6379
```

---

## Security Best Practices

### 1. Secrets Management

```bash
# Never commit .env.production
echo ".env.production" >> .gitignore

# Use Docker secrets (for Swarm/Kubernetes)
echo "my-secret-password" | docker secret create db_password -

# Or use external secret manager
# - AWS Secrets Manager
# - HashiCorp Vault
# - Azure Key Vault
```

### 2. Network Security

```bash
# Restrict Docker network to internal only
# In docker-compose.prod.yml:
networks:
  droidguard_network:
    internal: true  # No external access

# Use Nginx as only external-facing service
```

### 3. Container Security

```bash
# Run security scan on images
docker scan droidguard-backend:latest

# Enable Docker Content Trust
export DOCKER_CONTENT_TRUST=1

# Use specific image versions (not :latest)
image: postgres:14-alpine  # Good
image: postgres:latest     # Bad
```

### 4. Regular Updates

```bash
# Update system packages
sudo apt-get update && sudo apt-get upgrade -y

# Update Docker images
docker-compose -f docker-compose.prod.yml pull
./scripts/deploy.sh

# Update Python dependencies
pip list --outdated
```

### 5. Access Control

```bash
# Limit SSH access
sudo nano /etc/ssh/sshd_config
# Set: PermitRootLogin no
# Set: PasswordAuthentication no

# Use fail2ban
sudo apt-get install fail2ban
sudo systemctl enable fail2ban

# Implement rate limiting (already in nginx config)
# - API: 10 req/s
# - Upload: 2 req/s
```

### 6. Audit Logging

```bash
# Enable audit logging in .env.production
AUDIT_LOG_ENABLED=true
AUDIT_LOG_PATH=/var/log/droidguard/audit.log

# Review audit logs regularly
tail -f /var/log/droidguard/audit.log

# Set up log forwarding to SIEM
# - Splunk
# - ELK Stack
# - Datadog
```

### 7. SSL/TLS Hardening

Already configured in `nginx/conf.d/droidguard.conf`:
- TLS 1.2 and 1.3 only
- Strong cipher suites
- HSTS enabled
- Security headers

### 8. Database Security

```bash
# Use SSL for database connections
POSTGRES_SSLMODE=require

# Encrypt backups
gpg --encrypt /var/backups/droidguard/db_*.sql.gz

# Rotate credentials regularly
# Update POSTGRES_PASSWORD in .env.production
# Restart services
```

---

## Maintenance

### Daily Tasks

```bash
# Check service health
./scripts/health-check.sh

# Review logs for errors
docker-compose -f docker-compose.prod.yml logs --since 24h | grep ERROR

# Monitor disk usage
df -h
docker system df
```

### Weekly Tasks

```bash
# Review backup status
./scripts/health-check.sh --verbose

# Check for security updates
sudo apt-get update
apt list --upgradable

# Review audit logs
tail -n 1000 /var/log/droidguard/audit.log

# Test restore procedure (monthly)
./scripts/restore.sh --help  # Verify scripts work
```

### Monthly Tasks

```bash
# Full system update
sudo apt-get update && sudo apt-get upgrade -y
sudo reboot

# Update Docker images
docker-compose -f docker-compose.prod.yml pull
./scripts/deploy.sh

# Review and rotate credentials
# Update passwords in .env.production

# Performance review
docker stats
./scripts/health-check.sh --report
```

### Quarterly Tasks

```bash
# Security audit
# - Review firewall rules
# - Check SSL certificate expiry
# - Review user access logs
# - Scan for vulnerabilities

# Capacity planning
# - Review disk usage trends
# - Review memory usage trends
# - Review CPU usage trends
# - Plan hardware upgrades if needed

# Disaster recovery test
# - Full backup
# - Test restore to separate server
# - Verify all data and functionality
```

---

## Upgrade Procedures

### Minor Version Upgrade (2.0.1 → 2.0.2)

```bash
# 1. Backup
./scripts/backup.sh

# 2. Pull latest code
git pull origin main

# 3. Deploy
./scripts/deploy.sh

# 4. Verify
./scripts/health-check.sh
```

### Major Version Upgrade (2.0 → 3.0)

```bash
# 1. Read upgrade guide
cat UPGRADE_GUIDE.md

# 2. Full backup
./scripts/backup.sh

# 3. Test upgrade on staging environment first

# 4. Schedule maintenance window

# 5. Put application in maintenance mode
docker-compose -f docker-compose.prod.yml exec nginx \
  cp /etc/nginx/maintenance.html /usr/share/nginx/html/index.html

# 6. Stop services
docker-compose -f docker-compose.prod.yml down

# 7. Pull new version
git checkout v3.0.0

# 8. Run migrations
docker-compose -f docker-compose.prod.yml run --rm backend alembic upgrade head

# 9. Start services
./scripts/deploy.sh

# 10. Verify
./scripts/health-check.sh

# 11. Monitor closely for 24-48 hours
```

---

## Support and Resources

### Documentation
- Architecture: `docs/ARCHITECTURE.md`
- API Specification: `docs/API_SPEC.md`
- Agent System: `docs/AGENTS.md`
- Database Schema: `docs/DATABASE.md`

### Logs Location
- Application: `/var/log/droidguard/app.log`
- Audit: `/var/log/droidguard/audit.log`
- Nginx: `docker-compose logs nginx`
- All services: `docker-compose logs`

### Emergency Contacts
- System Administrator: admin@your-domain.com
- Security Team: security@your-domain.com
- On-Call: +1-XXX-XXX-XXXX

### Useful Commands Reference

```bash
# Quick status check
docker-compose -f docker-compose.prod.yml ps

# View logs
docker-compose -f docker-compose.prod.yml logs -f

# Restart specific service
docker-compose -f docker-compose.prod.yml restart backend

# Execute command in container
docker-compose -f docker-compose.prod.yml exec backend bash

# Database console
docker-compose -f docker-compose.prod.yml exec db psql -U droidguard

# Redis console
docker-compose -f docker-compose.prod.yml exec redis redis-cli -a <password>

# Clean up
docker system prune -a --volumes

# Full restart
docker-compose -f docker-compose.prod.yml down
docker-compose -f docker-compose.prod.yml up -d
```

---

**Last Updated**: 2024-01-27
**Document Version**: 1.0
**DroidGuard Version**: 2.0.0
