# System Integration Analysis

## 1. Database Integration

### Overview
The system uses **MySQL** as its primary data store, interacting via the `mysql-connector-python` library.

### Architecture
- **Connection Strategy**: **Direct Connections**.
  - Connection pooling was implemented but removed due to stability issues (pool exhaustion).
  - Every database request establishes a fresh connection using `mysql.connector.connect()`.
  - Connections are explicitly closed in `finally` blocks or at the end of function execution.
- **Failover**: The system includes basic error handling that catches connection errors and returns `None` or error messages, but does not have automated failover to secondary databases.

### Configuration
Managed via environment variables in `.env`:
- `MYSQL_HOST`, `MYSQL_DB`, `MYSQL_USER`, `MYSQL_PASSWORD`
- **Timezone**: Explicitly handles timezones (`Asia/Manila` via `pytz`) for timestamps.

### Usage Patterns
- **User Management**: Authentication, profile data.
- **Role-Based Access Control (RBAC)**: `admin_roles` and `admin_users` tables manage permissions.
- **Operational Data**: Emergency reports, feedback, and logs.
- **Startup Checks**: `app.py` runs initialization checks to verify connectivity and schema presence on application start.

---

## 2. Email Services

### Overview
The system uses **Flask-Mail** (a wrapper around Python's `smtplib`) for transactional emails.

### Architecture
- **Protocol**: SMTP (Simple Mail Transfer Protocol).
- **Security**: TLS (Transport Layer Security) is enabled (`MAIL_USE_TLS=True`).
- **Provider**: Default configuration is set for **Gmail** (`smtp.gmail.com`), but is configurable for any SMTP server.

### Configuration
Managed via environment variables:
- `MAIL_SERVER`, `MAIL_PORT` (default 587)
- `MAIL_USERNAME`, `MAIL_PASSWORD`

### Functionality
The system currently sends emails for these specific triggers:
1.  **OTP Verification (`send_otp_email`)**: Sends one-time passwords for user account verification.
2.  **Password Reset (`send_password_reset_email`)**: Sends link/token for password recovery.
3.  **Admin Onboarding (`send_admin_credentials_email`)**: Sends initial credentials to newly created admin accounts.

### Reliability
- The system includes a startup check to verify SMTP connectivity and authentication credentials.
- Error handling catches SMTP exceptions to prevent application crashes, logging errors to the console.

---

## 3. Phone & SMS Services

### Overview
**Current Status**: **Passive Storage Only**. The system **does not** currently integrity with any external SMS gateway or telephony service.

### Findings
- **Data Storage**: The database stores phone numbers (`phone_num` column) in `users` and `admin_users` tables.
- **Usage**:
  - Phone numbers are collected during registration and profile updates.
  - Displayed in admin dashboards for contact purposes (e.g., contacting a user who submitted an emergency report).
- **Missing Integration**:
  - No code exists for generic SMS gateways (e.g., Twilio, Nexmo, Infobip).
  - No functionality exists to send SMS OTPs or notifications.
  - "Phone" references in code are strictly for data handling (input/output/storage).

### Recommendation
If SMS notifications (e.g., for urgent emergency alerts) are required, an integration with a provider like Twilio or extensive use of an SMS API would need to be implemented.
