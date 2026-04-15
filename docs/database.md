# Database Schema Documentation

This document describes the database structure for the 1TERA system.

## Entity Relationship Diagram

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│     users       │     │admin_roles      │     │  admin_users    │
├─────────────────┤     ├─────────────────┤     ├─────────────────┤
│ id (PK)         │     │ id (PK)         │──┐  │ id (PK)         │
│ fname           │     │ role_name       │  │  │ username        │
│ lname           │     │ description     │  └─▶│ role_id (FK)    │
│ email           │     └─────────────────┘     │ email           │
│ password        │                             │ password        │
│ phone_num       │                             │ full_name       │
│ age             │                             │ is_active       │
│ birthday        │                             └─────────────────┘
└────────┬────────┘                                     │
         │                                              │
         │ 1:N                                          │
         ▼                                              ▼
┌─────────────────┐                           ┌─────────────────┐
│emergency_reports│                           │  admin_alerts   │
├─────────────────┤                           ├─────────────────┤
│ id (PK)         │                           │ id (PK)         │
│ user_id (FK)    │                           │ message         │
│ emergency_type  │                           │ alert_type      │
│ description     │                           │ created_by (FK) │
│ location        │                           └─────────────────┘
│ latitude        │
│ longitude       │
│ status          │
│ e_img           │
└────────┬────────┘
         │
         │ 1:N
         ▼
┌─────────────────┐
│user_notifications│
├─────────────────┤
│ id (PK)         │
│ user_id (FK)    │
│ report_id (FK)  │
│ title           │
│ message         │
│ is_read         │
└─────────────────┘
```

---

## Tables Overview

| Table | Description | Key Relationships |
|-------|-------------|-------------------|
| `users` | Regular application users | Parent of emergency_reports |
| `admin_roles` | Role definitions | Parent of admin_users |
| `admin_users` | Administrator accounts | References admin_roles |
| `emergency_reports` | Emergency submissions | References users |
| `admin_alerts` | System-wide broadcasts | References admin_users |
| `user_notifications` | User notifications | References users, emergency_reports |
| `hotlines` | Emergency contact directory | Standalone |
| `feedback` | User feedback submissions | References users |
| `trusted_devices` | Device fingerprints for OTP bypass | References users |
| `otp_verifications` | OTP tokens for verification | References users |

---

## Table Definitions

### users

Stores regular application users who can submit emergency reports.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | INT | PK, AUTO_INCREMENT | Unique identifier |
| `fname` | VARCHAR(100) | NOT NULL | First name |
| `lname` | VARCHAR(100) | NOT NULL | Last name |
| `email` | VARCHAR(255) | NOT NULL, UNIQUE | Email address |
| `password` | VARCHAR(255) | NOT NULL | Bcrypt hashed password |
| `phone_num` | VARCHAR(20) | | Phone number |
| `age` | INT | | Age |
| `birthday` | DATE | | Date of birth |
| `profile_image` | VARCHAR(255) | | Profile image filename |
| `created_at` | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | Account creation time |
| `updated_at` | TIMESTAMP | ON UPDATE CURRENT_TIMESTAMP | Last update time |

**Indexes**: `idx_users_email` on `email`

---

### admin_roles

Defines available administrative roles.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | INT | PK, AUTO_INCREMENT | Unique identifier |
| `role_name` | VARCHAR(50) | NOT NULL, UNIQUE | Role identifier |
| `description` | TEXT | | Role description |
| `created_at` | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | Creation time |

**Default Roles**: super_admin, radio_operator, mdrrmo, mayor, engineer, brgy_admin, mswdo

---

### admin_users

Stores administrator accounts.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | INT | PK, AUTO_INCREMENT | Unique identifier |
| `username` | VARCHAR(50) | NOT NULL, UNIQUE | Login username |
| `email` | VARCHAR(255) | NOT NULL, UNIQUE | Email address |
| `password` | VARCHAR(255) | NOT NULL | Bcrypt hashed password |
| `full_name` | VARCHAR(200) | NOT NULL | Display name |
| `phone_number` | VARCHAR(20) | | Contact number |
| `role_id` | INT | FK → admin_roles | Role assignment |
| `is_active` | BOOLEAN | DEFAULT TRUE | Account status |
| `last_login` | DATETIME | | Last login timestamp |
| `created_at` | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | Creation time |
| `updated_at` | TIMESTAMP | ON UPDATE CURRENT_TIMESTAMP | Last update time |

---

### emergency_reports

Stores emergency report submissions.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | INT | PK, AUTO_INCREMENT | Unique identifier |
| `user_id` | INT | FK → users, ON DELETE SET NULL | Reporter |
| `emergency_type` | ENUM | fire, medical, natural, accident, other | Type of emergency |
| `description` | TEXT | | Detailed description |
| `location` | VARCHAR(500) | | Address/location text |
| `latitude` | DECIMAL(10,8) | | GPS latitude |
| `longitude` | DECIMAL(11,8) | | GPS longitude |
| `status` | ENUM | pending, in_progress, resolved | Current status |
| `e_img` | VARCHAR(255) | | Attached image filename |
| `admin_notes` | TEXT | | Notes from admin |
| `dispatched_at` | DATETIME | | Dispatch timestamp |
| `resolved_at` | DATETIME | | Resolution timestamp |
| `created_at` | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | Submission time |
| `updated_at` | TIMESTAMP | ON UPDATE CURRENT_TIMESTAMP | Last update time |

**Indexes**: 
- `idx_reports_user` on `user_id`
- `idx_reports_status` on `status`
- `idx_reports_type` on `emergency_type`
- `idx_reports_created` on `created_at`
- `idx_reports_location` on (`latitude`, `longitude`)

---

### admin_alerts

System-wide alert broadcasts.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | INT | PK, AUTO_INCREMENT | Unique identifier |
| `message` | TEXT | NOT NULL | Alert message content |
| `alert_type` | ENUM | info, warning, danger | Alert severity |
| `created_by` | INT | FK → admin_users | Admin who created |
| `created_at` | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | Creation time |

---

### hotlines

Emergency contact directory.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | INT | PK, AUTO_INCREMENT | Unique identifier |
| `name` | VARCHAR(200) | NOT NULL | Organization name |
| `phone_number` | VARCHAR(50) | NOT NULL | Contact number |
| `category` | ENUM | police, fire, medical, rescue, coast_guard, disaster | Category |
| `description` | TEXT | | Additional info |
| `is_active` | BOOLEAN | DEFAULT TRUE | Active status |
| `created_at` | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | Creation time |
| `updated_at` | TIMESTAMP | ON UPDATE CURRENT_TIMESTAMP | Update time |

---

### feedback

User feedback submissions.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | INT | PK, AUTO_INCREMENT | Unique identifier |
| `user_id` | INT | FK → users | Who submitted |
| `rating` | INT | CHECK (1-5) | Star rating |
| `feedback_type` | ENUM | bug, suggestion, complaint, compliment, other | Type |
| `message` | TEXT | NOT NULL | Feedback content |
| `is_reviewed` | BOOLEAN | DEFAULT FALSE | Review status |
| `admin_response` | TEXT | | Admin reply |
| `created_at` | TIMESTAMP | DEFAULT CURRENT_TIMESTAMP | Submission time |

---

## Views

### v_emergency_reports_full

Joins emergency reports with user information for easier querying.

```sql
SELECT 
    er.*,
    u.fname, u.lname,
    u.email AS user_email,
    u.phone_num AS user_phone,
    CONCAT(u.fname, ' ', u.lname) AS reporter_name
FROM emergency_reports er
LEFT JOIN users u ON er.user_id = u.id;
```

### v_admin_users_full

Joins admin users with role information.

```sql
SELECT 
    au.*,
    ar.role_name,
    ar.description AS role_description
FROM admin_users au
JOIN admin_roles ar ON au.role_id = ar.id;
```

---

## Schema File Location

The complete schema is available at:
```
project/schema.sql
```

To initialize the database:
```bash
mysql -u root -p 1tera_system < project/schema.sql
```
