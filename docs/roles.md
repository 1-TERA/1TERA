# User Roles and Permissions

1TERA implements a role-based access control (RBAC) system with distinct roles for administrators and regular users.

---

## Role Hierarchy

```
┌─────────────────────────────────────────────────────────────┐
│                       SUPER ADMIN                           │
│                    (Full System Access)                     │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐         │
│  │   MDRRMO    │  │    Radio    │  │   Engineer  │         │
│  │ Emergency   │  │  Operator   │  │  Technical  │         │
│  │ Management  │  │  Dispatch   │  │   Support   │         │
│  └─────────────┘  └─────────────┘  └─────────────┘         │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐         │
│  │    Mayor    │  │  Barangay   │  │   MSWDO     │         │
│  │  View Only  │  │    Admin    │  │   Social    │         │
│  │             │  │   Local     │  │  Welfare    │         │
│  └─────────────┘  └─────────────┘  └─────────────┘         │
├─────────────────────────────────────────────────────────────┤
│                      REGULAR USERS                          │
│                  (Report & View Own Data)                   │
└─────────────────────────────────────────────────────────────┘
```

---

## Admin Roles

### 1. Super Admin

**Icon**: 👑 Crown  
**Access Level**: Full Access

**Description**: Complete system access with full administrative privileges including user management and system configuration.

**Permissions**:
- ✅ Create and manage all admin accounts
- ✅ View and manage all emergency reports
- ✅ Send system-wide alerts
- ✅ Access all dashboard features
- ✅ System configuration and settings
- ✅ View all statistics and analytics
- ✅ Manage hotlines directory
- ✅ View and respond to feedback

---

### 2. Radio Operator

**Icon**: 📡 Broadcast Tower  
**Access Level**: Dispatch

**Description**: Emergency response coordination and dispatch management with real-time response tracking.

**Permissions**:
- ✅ View all emergency reports
- ✅ Update report status
- ✅ Dispatch emergency responses
- ✅ Calculate estimated arrival times
- ✅ Send system-wide alerts
- ✅ Access emergency hotlines
- ✅ Coordinate with response teams
- ❌ Cannot manage admin accounts

---

### 3. MDRRMO

**Icon**: 🌊 House-Tsunami  
**Access Level**: Emergency Management

**Description**: Municipal Disaster Risk Reduction and Management Office with full emergency management capabilities.

**Permissions**:
- ✅ View and manage all emergency reports
- ✅ Dispatch emergency responses
- ✅ Send system-wide alerts
- ✅ Update report status
- ✅ Access all dashboard features
- ✅ View analytics and statistics
- ❌ Cannot manage admin accounts

---

### 4. Mayor

**Icon**: 🏛️ Landmark  
**Access Level**: View Only

**Description**: View-only access for monitoring emergency situations and system statistics without modification capabilities.

**Permissions**:
- ✅ View all emergency reports
- ✅ Access system statistics
- ✅ Monitor response activities
- ✅ Read-only dashboard access
- ❌ Cannot modify reports
- ❌ Cannot send alerts
- ❌ Cannot dispatch responses

---

### 5. Engineer

**Icon**: ⚙️ Cogs  
**Access Level**: Technical

**Description**: Technical support and system maintenance access for engineering department requirements.

**Permissions**:
- ✅ System maintenance access
- ✅ Technical support features
- ✅ Infrastructure monitoring
- ❌ Limited emergency response access

---

### 6. Barangay Admin

**Icon**: 🏢 Building  
**Access Level**: Local

**Description**: Barangay-level administration access for local emergency management and community coordination.

**Permissions**:
- ✅ View barangay-specific reports
- ✅ Local emergency management
- ✅ Community coordination
- ❌ Cannot view reports from other barangays
- ❌ Cannot manage system settings

---

### 7. MSWDO

**Icon**: 🤝 Hands-Helping  
**Access Level**: Social

**Description**: Municipal Social Welfare and Development Office access for humanitarian response and social services coordination.

**Permissions**:
- ✅ Social services coordination
- ✅ Humanitarian response
- ✅ Welfare assistance management
- ❌ Limited emergency dispatch access

---

## Regular User Role

Regular users are stored in the `users` table and have access to the public-facing features of the application.

**Capabilities**:
- ✅ Submit emergency reports with OTP verification
- ✅ View own report status and history
- ✅ Access emergency hotlines directory
- ✅ View system-wide alerts (within 24 hours)
- ✅ Receive notifications about report updates
- ✅ Submit feedback
- ✅ Manage profile information
- ❌ Cannot access admin dashboards
- ❌ Cannot view other users' reports

---

## Permission Matrix

| Permission | Super Admin | Radio Op | MDRRMO | Mayor | Engineer | Brgy | MSWDO | User |
|-----------|:-----------:|:--------:|:------:|:-----:|:--------:|:----:|:-----:|:----:|
| Manage admins | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| View all reports | ✅ | ✅ | ✅ | ✅ | ❌ | ⚠️ | ❌ | ❌ |
| Update report status | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| Dispatch response | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| Send alerts | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| View analytics | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| Submit reports | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ |
| View own reports | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ |

**Legend**: ✅ Yes | ❌ No | ⚠️ Limited (local only)

---

## Role Configuration

Roles are defined in the `admin_roles` table. The default roles are seeded when running `schema.sql`:

```sql
INSERT INTO `admin_roles` (`role_name`, `description`) VALUES
    ('super_admin', 'Complete system access'),
    ('radio_operator', 'Emergency dispatch management'),
    ('mdrrmo', 'Disaster risk reduction office'),
    ('mayor', 'View-only monitoring access'),
    ('engineer', 'Technical support access'),
    ('brgy_admin', 'Barangay administration'),
    ('mswdo', 'Social welfare office');
```

---

## Creating Admin Accounts

Only Super Admins can create new admin accounts. To create an admin:

1. Log in as Super Admin
2. Navigate to **Admin Management**
3. Fill out the "Create New Admin" form
4. Select the appropriate role
5. Click "Create Admin Account"

The new admin will receive their credentials via email.

---

## Default Super Admin

A default super admin account is created when the database is initialized:

| Field | Value |
|-------|-------|
| Username | `superadmin` |
| Email | `admin@1tera.gov.ph` |
| Password | `Admin@123` |

> **⚠️ Important**: Change the default password immediately after first login!
