# Production Deployment Guide

This guide covers deploying 1TERA to a production environment using Docker.

## Architecture Overview

```
┌─────────────────────────────────────────────────────────┐
│                    Production Network                    │
├─────────────────────────────────────────────────────────┤
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐  │
│  │   Nginx     │────│   1TERA     │────│   MySQL     │  │
│  │  (Reverse   │    │   Flask     │    │  Database   │  │
│  │   Proxy)    │    │   App       │    │             │  │
│  └─────────────┘    └─────────────┘    └─────────────┘  │
│        │                   │                  │         │
│        │ Port 80/443       │ Port 5000        │ 3306    │
└────────│───────────────────│──────────────────│─────────┘
         │                   │                  │
    ┌────▼────┐         ┌────▼────┐        ┌────▼────┐
    │  Users  │         │ Uploads │        │  Data   │
    │ (Web)   │         │ Volume  │        │ Volume  │
    └─────────┘         └─────────┘        └─────────┘
```

---

## Prerequisites

- Linux server (Ubuntu 20.04+ recommended)
- Docker 20.10+
- Docker Compose 2.0+
- Domain name (optional, for SSL)
- MySQL 8.0+ (can be containerized or external)

---

## Step 1: Server Preparation

### Install Docker

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# Add user to docker group
sudo usermod -aG docker $USER

# Install Docker Compose
sudo apt install docker-compose-plugin -y

# Verify installation
docker --version
docker compose version
```

---

## Step 2: Clone Repository

```bash
cd /opt
sudo git clone <repository-url> onetera
sudo chown -R $USER:$USER onetera
cd onetera
```

---

## Step 3: Configure Environment

```bash
# Copy and edit environment file
cp project/.env.template project/.env
nano project/.env
```

### Production `.env` Configuration

```env
# Application Security (CHANGE THIS!)
SECRET_KEY=your-very-long-random-secret-key-at-least-32-chars

# MySQL Database
MYSQL_HOST=mysql          # Docker service name or external host
MYSQL_USER=tera
MYSQL_PASSWORD=strong_secure_password_here
MYSQL_DB=1tera_system

# Email (Gmail SMTP)
MAIL_USERNAME=your-production-email@gmail.com
MAIL_PASSWORD=your-gmail-app-password

# Server Configuration
HOST=0.0.0.0
PORT=5000
ENVIRONMENT=production
```

> **Important**: Use a cryptographically secure random string for `SECRET_KEY`

---

## Step 4: Create Docker Network

```bash
# Create the external production network
docker network create production
```

---

## Step 5: Setup MySQL (Option A: Containerized)

Create `docker-compose.mysql.yml`:

```yaml
version: '3.8'

services:
  mysql:
    image: mysql:8.0
    container_name: mysql
    restart: unless-stopped
    environment:
      MYSQL_ROOT_PASSWORD: root_password_change_this
      MYSQL_DATABASE: 1tera_system
      MYSQL_USER: tera
      MYSQL_PASSWORD: strong_secure_password_here
    volumes:
      - mysql_data:/var/lib/mysql
      - ./project/schema.sql:/docker-entrypoint-initdb.d/schema.sql
    networks:
      - production
    ports:
      - "3306:3306"

volumes:
  mysql_data:

networks:
  production:
    external: true
```

```bash
# Start MySQL
docker compose -f docker-compose.mysql.yml up -d

# Wait for MySQL to initialize (check logs)
docker logs -f mysql
```

---

## Step 6: Deploy Application

```bash
# Build and start the application
docker compose up -d --build

# Check logs
docker logs -f onetera
```

### Expected Output

```
[2024-01-27 09:00:00 +0000] [1] [INFO] Starting gunicorn 21.2.0
[2024-01-27 09:00:00 +0000] [1] [INFO] Listening at: http://0.0.0.0:5000 (1)
[2024-01-27 09:00:00 +0000] [1] [INFO] Using worker: sync
[2024-01-27 09:00:00 +0000] [8] [INFO] Booting worker with pid: 8
...
```

---

## Step 7: Setup Reverse Proxy (Nginx)

### Install Nginx

```bash
sudo apt install nginx -y
```

### Configure Nginx

Create `/etc/nginx/sites-available/onetera`:

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # WebSocket support (if needed)
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }

    # Static files and uploads
    location /static/uploads {
        alias /opt/onetera/data/uploads;
    }

    client_max_body_size 20M;
}
```

```bash
# Enable the site
sudo ln -s /etc/nginx/sites-available/onetera /etc/nginx/sites-enabled/
sudo rm /etc/nginx/sites-enabled/default

# Test and reload
sudo nginx -t
sudo systemctl reload nginx
```

---

## Step 8: SSL Certificate (Let's Encrypt)

```bash
# Install Certbot
sudo apt install certbot python3-certbot-nginx -y

# Get certificate
sudo certbot --nginx -d your-domain.com

# Auto-renewal is configured automatically
```

---

## Maintenance

### View Logs

```bash
# Application logs
docker logs -f onetera

# Nginx logs
sudo tail -f /var/log/nginx/error.log
```

### Restart Services

```bash
# Restart application
docker compose restart

# Rebuild after code changes
docker compose up -d --build
```

### Backup Database

```bash
# Backup
docker exec mysql mysqldump -u tera -p 1tera_system > backup_$(date +%Y%m%d).sql

# Restore
docker exec -i mysql mysql -u tera -p 1tera_system < backup_file.sql
```

### Update Application

```bash
cd /opt/onetera
git pull origin main
docker compose up -d --build
```

---

## Security Checklist

- [ ] Use strong `SECRET_KEY` (32+ characters)
- [ ] Use strong database passwords
- [ ] Enable HTTPS with valid SSL certificate
- [ ] Configure firewall (UFW)
- [ ] Regular security updates
- [ ] Database backups
- [ ] Monitor logs for suspicious activity

### Firewall Configuration

```bash
sudo ufw allow 22    # SSH
sudo ufw allow 80    # HTTP
sudo ufw allow 443   # HTTPS
sudo ufw enable
```

---

## Monitoring

### Health Check

```bash
# Check if application is responding
curl -I http://localhost:5000

# Check container status
docker ps
```

### Resource Usage

```bash
# Container resources
docker stats onetera

# System resources
htop
```

---

## Troubleshooting

### Container Won't Start

```bash
# Check logs
docker logs onetera

# Check if port is in use
sudo lsof -i :5000
```

### Database Connection Failed

```bash
# Test connection from container
docker exec -it onetera python -c "from app import get_db_connection; print(get_db_connection())"

# Check MySQL is running
docker ps | grep mysql
```

### 502 Bad Gateway

1. Check if the Flask app is running
2. Check Nginx configuration
3. Verify the proxy_pass port matches the Flask app port
