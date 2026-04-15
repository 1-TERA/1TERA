# Investigation: Hotline Management for Super Admin

## Executive Summary
The system currently displays emergency hotlines to users via the `/hotlines` route, fetching data from the `hotlines` table. However, there is no interface for administrators to manage these numbers. Currently, they must be added directly to the database.

I propose implementing a **Hotline Management Module** accessible only to the **Super Admin** role.

## Current State
*   **Database**: `hotlines` table exists (columns: `id`, `name`, `phone_number`, `category`, `description`, `is_active`).
*   **User UI**: `hotlines.html` displays the list.
*   **Admin UI**: No management interface exists.

## Proposed Implementation

### 1. Backend (`project/admin.py`)
Add the following routes protected by `@super_admin_required`:

*   `GET /admin/hotlines`: Displays the list of all hotlines with Edit/Delete actions.
*   `POST /admin/hotlines/add`: Adds a new hotline.
*   `POST /admin/hotlines/edit/<int:id>`: Updates an existing hotline.
*   `POST /admin/hotlines/delete/<int:id>`: Soft deletes (sets `is_active` to 0) or permanently deletes a hotline.

### 2. Frontend (`project/templates/`)
*   **New Template**: `admin_hotlines.html`
    *   Extends `base.html` (or admin layout).
    *   Displays a table of hotlines.
    *   "Add New Hotline" button opening a modal.
    *   "Edit" button for each row opening a modal with pre-filled data.
    *   "Delete" button with confirmation.

### 3. Integration
*   Add a "Hotlines" link in the Admin Dashboard sidebar/navigation, visible only to Super Admins.

## Risk Analysis
*   **Low Risk**: This is a standalone module. It does not affect the core emergency reporting flow.
*   **Data Integrity**: Validation required for phone numbers to ensure they are clickable in the user UI.
