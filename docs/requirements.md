# System Requirements

## Development Environment

### Runtime Requirements

| Component | Minimum Version | Recommended |
|-----------|----------------|-------------|
| Python | 3.9 | 3.11+ |
| MySQL | 8.0 | 8.0+ |
| pip | Latest | Latest |

### Python Dependencies

Install via `pip install -r requirements.txt`:

```
Flask==2.3.3
mysql-connector-python==8.1.0
Flask-Mail==0.9.1
bcrypt==4.0.1
Werkzeug==2.3.7
python-dotenv
pytz
redis
Flask-WTF
Flask-Limiter==3.4.0
gunicorn==21.2.0
```

### Email Configuration

For OTP verification and notifications, you need:

- Gmail account with App Password enabled
- 2-Factor Authentication enabled on Gmail account
- [App Password](https://myaccount.google.com/apppasswords) generated

---

## Production Environment

### Server Requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| RAM | 512MB | 1GB+ |
| CPU | 1 vCPU | 2 vCPU+ |
| Storage | 5GB | 20GB+ |
| OS | Linux (Ubuntu 20.04+) | Ubuntu 22.04 LTS |

### Container Requirements

| Component | Minimum Version |
|-----------|----------------|
| Docker | 20.10+ |
| Docker Compose | 2.0+ |

### Network Requirements

| Port | Service | Protocol |
|------|---------|----------|
| 5000 | Flask App | HTTP |
| 3306 | MySQL (if external) | TCP |
| 587 | SMTP (Gmail) | TLS |

---

## Environment Variables

### Required Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `SECRET_KEY` | Flask secret key for sessions | `your-secure-random-key` |
| `MYSQL_HOST` | Database host | `localhost` or container name |
| `MYSQL_USER` | Database username | `tera` |
| `MYSQL_PASSWORD` | Database password | `secure_password` |
| `MYSQL_DB` | Database name | `1tera_system` |
| `MAIL_USERNAME` | Gmail email address | `your-email@gmail.com` |
| `MAIL_PASSWORD` | Gmail App Password | `generated-app-password` |

### Optional Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `HOST` | Server bind address | `0.0.0.0` |
| `PORT` | Server port | `5000` |
| `ENVIRONMENT` | Environment mode | `production` |

---

## Browser Compatibility

| Browser | Minimum Version |
|---------|----------------|
| Chrome | 90+ |
| Firefox | 88+ |
| Safari | 14+ |
| Edge | 90+ |

**Note**: Internet Explorer is not supported.
