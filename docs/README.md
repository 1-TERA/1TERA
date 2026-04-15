# 1TERA - Project Documentation

Welcome to the 1TERA (ONE Tigbauan Emergency Response Application) documentation.

## Table of Contents

1. [Getting Started](./getting-started.md) - Setup and installation guide
2. [Development Guide](./development.md) - Local development setup
3. [Production Deployment](./production.md) - Production deployment guide
4. [Database Schema](./database.md) - Database structure and relationships
5. [User Roles](./roles.md) - Role definitions and permissions
6. [API Reference](./api.md) - Backend API endpoints
7. [Requirements](./requirements.md) - System and environment requirements

## Quick Start

### Development
```bash
cd project
pip install -r requirements.txt
cp .env.template .env
# Edit .env with your settings
python app.py
```

### Production (Docker)
```bash
docker network create production
docker-compose up -d --build
```

## Project Overview

1TERA is a web-based emergency response system for the municipality of Tigbauan, Philippines. It provides:

- **Emergency Reporting**: OTP-verified emergency report submission
- **Real-time Tracking**: Report status tracking and dispatch management
- **Role-based Dashboards**: Specialized interfaces for different municipal roles
- **Alert Broadcasting**: System-wide emergency alerts
- **Hotline Directory**: Categorized emergency contacts
- **Feedback System**: User feedback collection and management

## Technology Stack

| Component | Technology |
|-----------|------------|
| Backend | Python 3.9+, Flask 2.3 |
| Database | MySQL 8.0+ |
| Email | Flask-Mail (Gmail SMTP) |
| Authentication | bcrypt password hashing, OTP verification |
| Deployment | Docker, Docker Compose |
| Frontend | HTML, CSS, JavaScript, Jinja2 templates |
