# Getting Started

Quick start guide for setting up and running the 1TERA Emergency Response Application.

## Prerequisites

Before you begin, ensure you have:

- [ ] Python 3.9 or higher installed
- [ ] MySQL 8.0 or higher installed and running
- [ ] Git installed
- [ ] A Gmail account for email functionality (optional for testing)

---

## Quick Setup (Development)

### 1. Clone the Repository

```bash
git clone <repository-url> onetera
cd onetera
```

### 2. Set Up Python Environment

```bash
cd project
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# or: venv\Scripts\activate  # Windows

pip install -r requirements.txt
```

### 3. Configure Environment

```bash
cp .env.template .env
```

Edit `.env` with your settings:
```env
SECRET_KEY=dev-secret-key
MYSQL_HOST=localhost
MYSQL_USER=root
MYSQL_PASSWORD=your_password
MYSQL_DB=1tera_system
ENVIRONMENT=development
```

### 4. Initialize Database

```bash
# Create database and import schema
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS 1tera_system"
mysql -u root -p 1tera_system < schema.sql
```

### 5. Run the Application

```bash
python project/dev.py
```

Access the application at:
- **User Portal**: http://localhost:5000
- **Admin Panel**: http://localhost:5000/admin

---

## Default Login

### Admin Account
- **Username**: `superadmin`
- **Password**: `Admin@123`

> ⚠️ Change this password immediately after first login!

---

## What's Next?

| Guide | Description |
|-------|-------------|
| [Development Guide](./development.md) | Detailed development setup |
| [Production Deployment](./production.md) | Deploy to production |
| [Database Schema](./database.md) | Understand the data model |
| [User Roles](./roles.md) | Role permissions |
| [Requirements](./requirements.md) | System requirements |

---

## Need Help?

### Common Issues

**MySQL Connection Error**
```
Check that MySQL is running and credentials in .env are correct
```

**Port 5000 Already in Use**
```
Change PORT in .env or kill the existing process
```

**Email Not Sending**
```
Enable 2FA on Gmail and use an App Password
```

### Support

For additional help, refer to the detailed documentation in the `docs/` directory.
