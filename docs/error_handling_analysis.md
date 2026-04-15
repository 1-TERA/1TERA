# Error Handling Analysis

## 1. Database Error Handling

### Connection Management
*   **Strategy**: Explicit check for connection success.
*   **Implementation**:
    *   `get_db_connection()` returns `None` on failure.
    *   Callers checks: `if not conn:` -> Flash "Database connection error" -> Return/Redirect.
    *   **Fallback**: Admin dashboard and reports pages inject default empty objects (e.g., `stats`, `reports=[]`) to prevent template crashing if connection fails mid-request.

### Transaction Management
*   **Pattern**: Explicit `try...except...finally` blocks.
*   **Success Path**: `conn.commit()` is called after all operations succeed.
*   **Failure Path**:
    *   `Exception` is caught.
    *   `conn.rollback()` is explicitly called to undo partial changes.
    *   Error is logged to console (`print`).
    *   User receives a generic error message (e.g., "Error updating status").
    *   Connection is closed in `finally` block (or explicitly in except/success blocks).

### Query Execution
*   **Scope**: Wrapped in `try...except` blocks within route handlers.
*   **Handling**:
    *   `mysql.connector.Error` and general `Exception` are caught.
    *   Prevents "Internal Server Error" (500) pages for expected DB issues.
    *   Logs detailed technical errors to the server console.

---

## 2. Email Service Error Handling

### Sending Mechanism
*   **Wrapper**: All email sending is encapsulated in helper functions (`send_otp_email`, `send_password_reset_email`, `send_admin_credentials_email`).
*   **Library**: Uses `Flask-Mail` which raises exceptions for SMTP errors.

### Exception Handling
*   **Pattern**: Broad `try...except Exception` catch.
*   **Implementation**:
    ```python
    try:
        mail.send(msg)
        return True
    except Exception as e:
        print(f"Error sending email: {e}")
        return False
    ```
*   **Reliability**:
    *   Prevents application crash if SMTP server is down or credentials are invalid.
    *   Returns `Boolean` status (`True`/`False`) to the caller.

### User Feedback
*   **Success**: Application proceeds (e.g., "OTP sent").
*   **Failure**:
    *   Caller checks boolean return value.
    *   Flashes user-friendly message: "Error sending OTP. Please try again."
    *   **Limitation**: User does not know *why* it failed (e.g., invalid email vs server down), which is good for security but limits self-troubleshooting.

---

## 3. System-Wide Safety Nets

### automated Startup Checks
*   **Proactive**: System runs `init_db_pool` (now direct check) and verifies SMTP connection on startup.
*   **Reporting**: Prints `✅` or `❌` status to console to alert admins of configuration issues before traffic is accepted.

### Global Error Handlers
*   **404 (Not Found)**: Custom template.
*   **500 (Server Error)**: Custom template catches unhandled exceptions, ensuring the user sees a branded error page instead of a stack trace.
