# Password Recovery OTP Analysis

## Overview
The password recovery process uses a **Session-based OTP** mechanism. This differs from the login/signup process which uses a **Database-backed** mechanism (`otp_verifications` table).

## Workflow

1.  **Request (`/forgot-password`)**:
    *   User enters email.
    *   System validates user existence.
    *   **Generation**: Generates a 6-digit random code.
    *   **Storage**: Stores the following in the **Flask Session** (client-side signed cookie):
        *   `reset_otp`: The code itself.
        *   `reset_email`: The target email.
        *   `reset_otp_expiry`: Timestamp (Wait time: 10 mins).
        *   `reset_user_id`: ID of the user.
    *   **Delivery**: Sends email via SMTP.

2.  **Verification (`/verify-forgot-password-otp`)**:
    *   Compares user input against the values stored in the session.
    *   **Validation**: Checks if:
        *   Session email matches input email.
        *   Session OTP matches input OTP.
        *   Current time < Expiry time.
    *   **Success**: Sets `session['reset_verified'] = True`.

3.  **Reset (`/reset-password`)**:
    *   Requires `session['reset_verified']` to be True.
    *   Updates password in `users` table.
    *   Clears all reset-related session variables.

## Security Implications

### Strengths
*   **Stateless**: No database cleanup required for unused/expired OTPs.
*   **Isolation**: Reset OTPs are isolated to the specific browser session that requested them.

### Weaknesses
*   **Session Storage**: The OTP is stored in the client's cookie. While cryptographically signed (tamper-proof), it relies heavily on the `SECRET_KEY` being secure.
*   **No Audit Trail**: Unlike login OTPs (stored in `otp_verifications`), password reset attempts are not logged in the database. This makes it difficult to detect or limit brute-force spamming of the reset endpoint.
*   **Persistence**: If a user clears cookies or switches browsers, the OTP becomes invalid immediately.

## Recommendations
1.  **Uniformity**: Consider moving password reset OTPs to the `password_reset_tokens` or `otp_verifications` table to match the login/signup architecture.
2.  **Rate Limiting**: Implement rate limiting on the `/forgot-password` endpoint to prevent email spamming.
3.  **Audit Logs**: Log password reset requests to a table for security monitoring.
