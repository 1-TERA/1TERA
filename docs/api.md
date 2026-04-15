# API Reference

This document covers the backend API endpoints for the 1TERA system.

---

## Authentication

### User Authentication

Most user endpoints require an authenticated session. Authentication is handled via Flask sessions with OTP verification for new devices.

### Admin Authentication

Admin endpoints require `admin_id` and `admin_role` in the session. The role determines access level.

---

## User Endpoints

### Authentication

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET/POST | `/login` | User login page and authentication |
| GET/POST | `/signup` | User registration |
| GET/POST | `/verify-otp` | OTP verification for login |
| GET/POST | `/verify-signup-otp` | OTP verification for signup |
| GET | `/resend-otp` | Resend OTP code |
| GET | `/logout` | User logout |

### Password Reset

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET/POST | `/forgot-password` | Initiate password reset |
| GET/POST | `/verify-forgot-password-otp` | Verify reset OTP |
| GET/POST | `/reset-password` | Set new password |
| GET | `/resend-forgot-password-otp` | Resend reset OTP |

### Core Features

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Dashboard/home page |
| GET/POST | `/emergency_report` | Submit emergency report |
| GET | `/heatmaps` | View emergency heatmap |
| GET | `/hotlines` | View emergency hotlines |
| GET/POST | `/feedback` | Submit feedback |
| GET | `/profile` | View user profile |
| GET | `/view_status` | View report status |
| GET | `/report_details/<id>` | View specific report |

### Notifications

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/notifications` | Get user notifications |
| POST | `/mark_notification_read/<id>` | Mark notification as read |
| POST | `/mark_all_notifications_read` | Mark all as read |
| GET | `/unread_notification_count` | Get unread count |
| DELETE | `/delete_notification/<id>` | Delete notification |

---

## Admin Endpoints

All admin endpoints are prefixed with `/admin`.

### Authentication

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET/POST | `/admin/login` | Admin login |
| GET | `/admin/logout` | Admin logout |

### Dashboard

| Method | Endpoint | Description | Role Required |
|--------|----------|-------------|---------------|
| GET | `/admin/dashboard` | Main admin dashboard | Any admin |
| GET | `/admin/radio_operator_dashboard` | Radio operator dashboard | radio_operator |
| GET | `/admin/mdrrmo_dashboard` | MDRRMO dashboard | mdrrmo |
| GET | `/admin/mayor_dashboard` | Mayor dashboard | mayor |
| GET | `/admin/engr_dashboard` | Engineer dashboard | engineer |
| GET | `/admin/brgy_dashboard` | Barangay dashboard | brgy_admin |
| GET | `/admin/mswdo_dashboard` | MSWDO dashboard | mswdo |

### Reports Management

| Method | Endpoint | Description | Role Required |
|--------|----------|-------------|---------------|
| GET | `/admin/reports` | View all reports | Any admin |
| POST | `/admin/update_report_status` | Update report status | super_admin, radio_operator, mdrrmo |
| GET | `/admin/get_report_details/<id>` | Get report details | Any admin |
| POST | `/admin/dispatch_response` | Dispatch emergency response | super_admin, radio_operator, mdrrmo |

### Admin Management

| Method | Endpoint | Description | Role Required |
|--------|----------|-------------|---------------|
| GET | `/admin/management` | Admin management page | super_admin |
| POST | `/admin/create_admin` | Create new admin | super_admin |
| GET | `/admin/toggle_admin/<id>` | Activate/deactivate admin | super_admin |

### Alerts

| Method | Endpoint | Description | Role Required |
|--------|----------|-------------|---------------|
| POST | `/admin/send_alert` | Send system alert | super_admin, radio_operator, mdrrmo |

### Notifications

| Method | Endpoint | Description | Role Required |
|--------|----------|-------------|---------------|
| GET | `/admin/get_notifications` | Get admin notifications | Any admin |
| GET | `/admin/mark_notification_read/<id>` | Mark as read | Any admin |

### Data & Charts

| Method | Endpoint | Description | Role Required |
|--------|----------|-------------|---------------|
| GET | `/admin/get_chart_data` | Chart data with filters | Any admin |
| GET | `/admin/get_brgy_data` | Barangay distribution | Any admin |

### Feedback

| Method | Endpoint | Description | Role Required |
|--------|----------|-------------|---------------|
| GET | `/admin/users_feedback` | View all feedback | Any admin |
| GET | `/admin/get_feedbacks` | Get feedbacks (API) | Any admin |

---

## Request/Response Examples

### Submit Emergency Report

**Request**
```http
POST /emergency_report
Content-Type: multipart/form-data

emergency_type=fire
description=House fire at Main Street
location=123 Main Street, Tigbauan
latitude=10.6746
longitude=122.3765
accept_terms=on
emergency_image=(file)
```

**Response**
```
Redirect to / with flash message
```

### Update Report Status (Admin)

**Request**
```http
POST /admin/update_report_status
Content-Type: application/x-www-form-urlencoded

report_id=123
status=in_progress
admin_notes=Dispatching fire truck
```

**Response**
```json
{
    "success": true,
    "message": "Report status updated successfully"
}
```

### Get Chart Data

**Request**
```http
GET /admin/get_chart_data?period=7days
```

**Response**
```json
{
    "success": true,
    "chart_data": {
        "line_chart": {
            "labels": ["2024-01-01", "2024-01-02"],
            "datasets": [...]
        },
        "bar_chart": {...},
        "brgy_chart": {...}
    },
    "period": "7days"
}
```

### Send System Alert

**Request**
```http
POST /admin/send_alert
Content-Type: application/x-www-form-urlencoded

alert_type=warning
alert_message=Typhoon Warning: Take shelter immediately
```

**Response**
```json
{
    "success": true,
    "message": "Alert sent successfully"
}
```

---

## Error Responses

All API endpoints return JSON responses for errors:

```json
{
    "success": false,
    "message": "Error description"
}
```

Common HTTP status codes:
- `200` - Success
- `400` - Bad request / Validation error
- `401` - Unauthorized (not logged in)
- `403` - Forbidden (insufficient permissions)
- `404` - Resource not found
- `500` - Internal server error

---

## Rate Limiting

Currently, no rate limiting is implemented. Consider adding rate limiting for production deployments using Flask-Limiter or similar.

---

## WebSocket / Real-time Updates

The current implementation uses polling for notifications. For real-time updates, consider implementing:

- Socket.IO for real-time notifications
- Server-Sent Events (SSE) for one-way updates
- WebSocket connections for bidirectional communication
