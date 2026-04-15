# Investigation: Removing User Age Column

## Executive Summary
The current system manually collects and stores the `age` of users. This leads to **data redundancy** (since age can be derived from birthday) and **data staleness** (users age up, but the database record remains static).

I recommend **removing the `age` column** and calculating it dynamically from the `birthday` column.

## Current Architecture
*   **Database**: `users` table has an `age` (INT) column.
*   **Signup Flow**: User manually inputs both `age` and `birthday`.
*   **Profile**: Static `age` value is displayed.
*   **Issues**:
    *   If a user's birthday passes, their stored `age` becomes incorrect.
    *   Users can enter an age that contradicts their birthday.

## Proposed Changes

### 1. Database Schema
*   **Drop Column**: Remove `age` from the `users` table.

### 2. Frontend (UI/UX)
*   **Signup Form**: Remove the "Age" input field. Keep "Birthday" required.
*   **Edit Profile**: Remove "Age" input field.
*   **Profile Display**: Calculate age dynamically in the template or pass it from the backend.

### 3. Backend Logic
*   **Signup Route**: Stop collecting/validating `age`. Use `birthday` to validate minimum age (e.g., 13+).
*   **Profile Route**: creating a helper function or property to calculate age from `birthday`.
    ```python
    def calculate_age(born):
        today = date.today()
        return today.year - born.year - ((today.month, today.day) < (born.month, born.day))
    ```

## Benefits
*   **Accuracy**: Age is always correct and up-to-date.
*   **UX**: One less field for users to fill out.
*   **Integrity**: Eliminates conflicting data (e.g., Birthday says 20, Age input says 25).

## Risks
*   **Migration**: Existing older records might not have a `birthday` set if it wasn't strictly enforced in previous versions (though current schema implies it is). *Mitigation: Check for null birthdays before dropping age if legacy data exists.*
