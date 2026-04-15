# Development Setup Guide

This guide covers setting up 1TERA for local development.

## Prerequisites

- Python 3.9 or higher
- MySQL 8.0 or higher
- Git
- Text editor or IDE

---

## Step 1: Clone and Navigate

```bash
cd /path/to/your/projects
git clone <repository-url> onetera
cd onetera
```

---

## Step 2: Create Virtual Environment

```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
# Linux/macOS:
source venv/bin/activate

# Windows:
venv\Scripts\activate
```

---

## Step 3: Install Dependencies

```bash
cd project
pip install -r requirements.txt
```

---

## Step 4: Configure Environment

```bash
# Copy template to create your .env file
cp .env.template .env

# Edit .env with your local settings
nano .env  # or use your preferred editor
```

### Development `.env` Configuration

```env
# Application Security
SECRET_KEY=dev-secret-key-change-in-production

# MySQL Database
MYSQL_HOST=localhost
MYSQL_USER=root
MYSQL_PASSWORD=your_mysql_password
MYSQL_DB=1tera_system

# Email (Gmail SMTP)
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-gmail-app-password

# Server Configuration
HOST=localhost
PORT=5000
ENVIRONMENT=development
```

> **Note**: Set `ENVIRONMENT=development` to enable debug mode with hot-reloading.

---

## Step 5: Setup Database

### Create Database

```bash
# Login to MySQL
mysql -u root -p

# Create database
CREATE DATABASE 1tera_system CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

# Create user (optional - recommended for security)
CREATE USER 'tera'@'localhost' IDENTIFIED BY 'your_password';
GRANT ALL PRIVILEGES ON 1tera_system.* TO 'tera'@'localhost';
FLUSH PRIVILEGES;

# Exit MySQL
exit
```

### Import Schema

```bash
# From project directory
mysql -u root -p 1tera_system < schema.sql
```

---

## Step 6: Run the Application

```bash
cd project
python dev.py
```

### Expected Output

```
============================================================
🚀 1TERA SYSTEM STARTUP CONFIGURATION
============================================================
📋 BASIC CONFIGURATION:
  SECRET_KEY: *************************** (hidden)
  DEBUG: True
  ENVIRONMENT: development

🗄️  MYSQL DATABASE CONFIGURATION:
  MYSQL_HOST: localhost
  MYSQL_USER: root
  MYSQL_PASSWORD: ******** (hidden)
  MYSQL_DB: 1tera_system

✅ Database connection pool initialized successfully
============================================================
✅ System ready to start!
============================================================
```

### Access the Application

| URL | Description |
|-----|-------------|
| http://localhost:5000 | User Portal |
| http://localhost:5000/admin | Admin Login |

---

## Development Tips

### Hot Reloading

With `ENVIRONMENT=development`, Flask automatically reloads when you save changes.

### Database Connection Pool

The application uses connection pooling (pool size: 10). Connections are automatically managed and recycled.

### Debugging

- Check terminal output for SQL and application errors
- Flask debug mode provides interactive error pages
- Use `print()` statements for quick debugging

### Email Testing

For local email testing without sending real emails:
1. Set `MAIL_SUPPRESS_SEND=True` in your code temporarily
2. Or use a service like [Mailtrap](https://mailtrap.io/) for testing

---

## Common Issues

### MySQL Connection Error

```
Database connection error: Access denied for user 'tera'@'localhost'
```

**Solution**: Check your MySQL credentials in `.env`

### Port Already in Use

```
OSError: [Errno 98] Address already in use
```

**Solution**: Change `PORT` in `.env` or kill the existing process

### Email Sending Failed

```
Error sending OTP email: (535, '5.7.8 Username and Password not accepted')
```

**Solution**: 
1. Enable 2FA on your Gmail account
2. Generate an App Password
3. Use the App Password in `MAIL_PASSWORD`

---

## Next Steps

- [Database Schema](./database.md) - Understand the data model
- [User Roles](./roles.md) - Learn about role permissions
- [Production Deployment](./production.md) - Deploy to production
