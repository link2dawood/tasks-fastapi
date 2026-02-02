# CRM Backend API Documentation

Complete API documentation for all modules: Auth, Users, Workspaces, Folders, Tasks, Sub-Tasks, Reminders, Planner, and Contacts.

**Base URL:** `http://localhost:8006` (or your deployment URL)

**Authentication:** All protected endpoints require a Bearer token in the Authorization header.

---

## Table of Contents

1. [Authentication Module](#1-authentication-module)
2. [Users Module](#2-users-module)
3. [Workspaces Module](#3-workspaces-module)
4. [Folders Module](#4-folders-module)
5. [Tasks Module](#5-tasks-module)
6. [Sub-Tasks Module](#6-sub-tasks-module)
7. [Reminders Module](#7-reminders-module)
8. [Planner Module](#8-planner-module)
9. [Contacts Module](#9-contacts-module)
10. [Database Indexes](#database-indexes)
11. [Key Design Principles](#key-design-principles)
12. [Swagger UI](#swagger-ui)

---

## 1. Authentication Module

The Authentication module handles user signup, login, and workspace switching. All authentication endpoints are prefixed with `/auth`.

### Overview

The authentication system uses JWT (JSON Web Tokens) for secure authentication. Each token contains `user_id` and `workspace_id` to enable automatic multi-tenant filtering. Passwords are hashed using Argon2, a modern and secure password hashing algorithm.

### Endpoints

#### 1.1. User Signup

**Endpoint:** `POST /auth/signup`

**Purpose:** Creates a new user account with automatic workspace setup in a single atomic transaction.

**What It Does:**
- Validates that the email is not already registered
- Hashes the password securely using Argon2
- Creates the user account
- Automatically creates a workspace (named "{Name}'s Team" or "My First Workspace" if no name provided)
- Creates a workspace member record with the user as the owner
- Returns a JWT token containing `user_id` and `workspace_id`

**Key Features:**
- **Atomic Transaction**: All operations (user, workspace, member) happen in one transaction. If any step fails, everything rolls back, preventing orphaned users.
- **Automatic Workspace Creation**: Users don't need to manually create a workspace after signup.
- **Immediate Access**: Returns a JWT token so the user can immediately start using the API.

**Response:** Returns a JWT token with user and workspace information.

**Error Cases:**
- Email already registered
- Invalid email format
- Database errors

---

#### 1.2. User Login

**Endpoint:** `POST /auth/login`

**Purpose:** Authenticates an existing user and returns a JWT token.

**What It Does:**
- Verifies the email and password
- Checks if the user account is active
- Retrieves the user's primary workspace
- Generates and returns a JWT token with `user_id` and `workspace_id`

**Key Features:**
- Secure password verification
- Returns workspace context immediately
- Standard JWT token format

**Response:** Returns a JWT token with user and workspace information.

**Error Cases:**
- Incorrect email or password
- User account is inactive
- No workspace found for user

---

#### 1.3. Switch Workspace (Currently Disabled)

**Endpoint:** `POST /auth/switch-workspace/{workspace_id}`

**Status:** This endpoint is currently disabled. Workspace switching functionality is not available at this time.

**Note:** Currently, the system creates one workspace automatically when a user signs up for the first time. Multi-workspace support and workspace switching will be enabled in a future release.

---

## 2. Users Module

The Users module provides endpoints for managing user profiles and information. All endpoints are prefixed with `/users`.

### Overview

The Users module allows users to view and update their own profile information. It provides read access to user data and allows users to update their profile details.

### Endpoints

#### 2.1. Get Current User

**Endpoint:** `GET /users/me`

**Purpose:** Retrieves the current authenticated user's profile information.

**What It Returns:**
- User ID
- Email address
- Full name
- Account status (active/inactive)
- Account creation and update timestamps

**Key Features:**
- Uses JWT token to identify the current user
- Returns only the user's own information
- No additional parameters required

---

#### 2.2. Get User by ID

**Endpoint:** `GET /users/{user_id}`

**Purpose:** Retrieves a specific user's public profile information by their ID.

**What It Returns:**
- User ID
- Email address
- Full name
- Account status

**Use Case:** Useful for displaying user information in tasks, workspace members, or other contexts where user details are needed.

---

#### 2.3. List All Users

**Endpoint:** `GET /users/`

**Purpose:** Retrieves a paginated list of all users in the system.

**Query Parameters:**
- `skip`: Number of records to skip (for pagination)
- `limit`: Maximum number of records to return (default: 100, max: 100)

**What It Returns:**
- List of user profiles with pagination support

**Use Case:** Useful for admin interfaces or when selecting users to assign tasks or add to workspaces.

---

#### 2.4. Update Current User

**Endpoint:** `PATCH /users/me`

**Purpose:** Updates the current user's profile information.

**What Can Be Updated:**
- Full name
- Account status (active/inactive)

**Key Features:**
- **PATCH Semantics**: Only provided fields are updated. Fields not included in the request remain unchanged.
- **Self-Service**: Users can update their own information without admin intervention.
- **Validation**: Ensures data integrity and proper formatting.

**Note:** Email cannot be changed through this endpoint (would require separate email verification flow).

---

## 3. Workspaces Module

The Workspaces module handles workspace member management. All endpoints are prefixed with `/workspaces`.

### Overview

Workspaces are the foundation of multi-tenancy in the system. Each workspace is completely isolated from others, ensuring that users from different workspaces cannot see each other's data. Workspaces have members with different roles (owner, admin, member) that determine their permissions.

**Current Implementation:** The system automatically creates one workspace when a user signs up for the first time. Workspace CRUD operations (list, get, create, update) are currently disabled. Only workspace member management is available.

### Key Concepts

- **Multi-Tenancy**: Complete data isolation between workspaces
- **Automatic Creation**: One workspace is automatically created per user during signup
- **Roles**: Owner, Admin, Member - each with different permissions
- **Membership Status**: Active, Invited, Suspended
- **Automatic Access Control**: All workspace operations validate user membership

### Disabled Endpoints

The following workspace management endpoints are currently disabled and will be enabled in a future release:

- **List Workspaces** (`GET /workspaces/`) - Currently disabled
- **Get Workspace** (`GET /workspaces/{id}`) - Currently disabled
- **Create Workspace** (`POST /workspaces/`) - Currently disabled
- **Update Workspace** (`PATCH /workspaces/{id}`) - Currently disabled

**Note:** Workspaces are automatically created during user signup (one workspace per user). Multi-workspace support will be added in a future release.

### Active Endpoints

#### 3.1. Get Workspace Members

**Endpoint:** `GET /workspaces/{workspace_id}/members`

**Purpose:** Retrieves all members of a workspace with their roles and status.

**What It Returns:**
- List of all workspace members
- Each member's role (owner, admin, member)
- Each member's status (active, invited, suspended)
- Join date for each member

**Key Features:**
- **Access Validation**: Ensures user is a member before returning member list
- **Complete Member Information**: Shows all members regardless of status
- **Role Visibility**: Displays roles for permission management UI

**Use Case:** Display member list in workspace settings, manage team members.

---

#### 3.2. Add Workspace Member

**Endpoint:** `POST /workspaces/{workspace_id}/members`

**Purpose:** Adds a new user to a workspace as a member.

**What It Does:**
- Validates that the requester has permission (owner or admin only)
- Checks if the user is already a member
- Creates a new workspace member record
- Sets the role and status for the new member

**Key Features:**
- **Permission Control**: Only owners and admins can add members
- **Role Assignment**: Can set the member's role during addition
- **Status Management**: Can set initial status (typically "invited" for new members)
- **Duplicate Prevention**: Prevents adding the same user twice

**Permission Requirements:**
- User must be an owner or admin of the workspace
- Regular members cannot add other members

**Error Cases:**
- User doesn't have permission (not owner/admin)
- User is already a member
- Target user doesn't exist
- Workspace not found

**Use Case:** Invite team members to a workspace, add collaborators to a project.

---

## 4. Tasks Module

The Tasks module provides comprehensive task management with workspace isolation, soft deletes, position ordering, and contact linking. All endpoints are prefixed with `/tasks`.

### Overview

The Tasks module is the core task management system, designed with "Any.do" style features for a responsive and intuitive experience. It includes advanced features like timezone-aware "My Day" filtering, drag-and-drop ordering, soft deletes, and contact linking for CRM functionality.

### Key Concepts

- **Workspace Isolation**: All tasks are automatically filtered by workspace from JWT token
- **Folder Organization**: Tasks can be organized into folders (Personal, Work, Leads, etc.)
- **Sub-Tasks/Checklist**: Tasks can have sub-tasks for checklist functionality
- **Priority Levels**: Tasks have priority levels (low, medium, high, urgent)
- **Snooze Functionality**: Tasks can be snoozed with automatic status change back to TODO
- **Soft Deletes**: Tasks are never permanently deleted, allowing recovery
- **Position Ordering**: Float-based positions enable drag-and-drop UI
- **Contact Linking**: Tasks can be linked to contacts for activity tracking
- **Status Management**: Tasks have statuses (todo, in_progress, done, cancelled, needs_review, archived, snoozed)
- **Timezone Support**: "My Day" feature respects user's timezone
- **Automatic Snooze Expiration**: Background scheduler automatically changes SNOOZED tasks back to TODO when snooze_until expires

### Endpoints

#### 4.1. List Tasks

**Endpoint:** `GET /tasks/`

**Purpose:** Retrieves all tasks in the current workspace with optional filtering.

**Query Parameters:**
- `status`: Filter by task status (todo, in_progress, done, cancelled, needs_review, archived, snoozed)
- `folder_id`: Filter by folder ID
- `priority`: Filter by priority (low, medium, high, urgent)
- `due_today`: Filter tasks due today (My Day logic)
- `include_deleted`: Include soft-deleted tasks (default: false)

**Headers:**
- `X-Timezone`: User's timezone (e.g., "America/New_York") for "My Day" calculation

**What It Returns:**
- List of tasks sorted by position (for drag-and-drop UI)
- Each task includes all details: title, description, status, due date, assigned user, linked contact, position, etc.

**Key Features:**
- **Automatic Workspace Filtering**: Always filters by workspace from JWT token (never relies on just user_id)
- **Status Filtering**: Can hide completed tasks to reduce clutter
- **My Day Logic**: Filter tasks due today with timezone support
- **Position Sorting**: Tasks automatically sorted by position for drag-and-drop UI
- **Soft Delete Exclusion**: Deleted tasks excluded by default

**Timezone Handling:**
- If timezone header provided, "My Day" calculates "today" based on user's local timezone
- Prevents "My Day" from resetting at wrong time for global users
- Falls back to UTC if timezone invalid or not provided

**Use Cases:**
- Display task list in main UI
- Show "My Day" view with tasks due today
- Filter by status to hide completed tasks
- Display tasks in drag-and-drop order

---

#### 4.2. Create Task

**Endpoint:** `POST /tasks/`

**Purpose:** Creates a new task in the current workspace.

**What Can Be Set:**
- Task title (required)
- Description
- Status (default: todo)
- Priority (default: medium)
- Folder ID (optional)
- Due date/time
- Snooze until (required when status is snoozed)
- Assigned user (must be workspace member)
- Linked contact (must belong to workspace)
- Position (auto-assigned if not provided)

**What It Does:**
- Validates workspace access
- Validates assigned user belongs to workspace
- Validates linked contact belongs to workspace
- Auto-assigns position if not provided (max position + 1.0)
- Creates the task and returns complete task information

**Key Features:**
- **Automatic Workspace Assignment**: Uses workspace from JWT token
- **Validation**: Ensures all relationships are valid
- **Position Management**: Auto-assigns position for proper ordering
- **Contact Linking**: Can link task to contact for CRM activity tracking

**Error Cases:**
- Assigned user doesn't belong to workspace
- Linked contact doesn't belong to workspace
- User doesn't have workspace access

**Use Cases:**
- Create new tasks from UI
- Create tasks linked to contacts for activity tracking
- Assign tasks to team members

---

#### 4.3. Get Task

**Endpoint:** `GET /tasks/{task_id}`

**Purpose:** Retrieves detailed information about a specific task.

**What It Returns:**
- Complete task information including all fields
- Task status, due date, assigned user, linked contact, position, etc.

**Key Features:**
- **Access Validation**: Ensures user has access to task's workspace
- **Complete Information**: Returns all task details
- **Workspace Isolation**: Only returns tasks user has access to

**Error Cases:**
- Task not found
- User doesn't have access to task's workspace

**Use Cases:**
- Display task details in modal or detail view
- Edit task form pre-population

---

#### 4.4. Update Task

**Endpoint:** `PATCH /tasks/{task_id}`

**Purpose:** Updates a task. Supports "Any.do" style quick updates where only changed fields are sent.

**What Can Be Updated:**
- Title
- Description
- Status (if set to snoozed, snooze_until is required)
- Priority
- Folder ID
- Due date/time
- Snooze until (required when status is snoozed)
- Assigned user
- Linked contact
- Position (for drag-and-drop reordering)

**What It Does:**
- Validates workspace access
- Updates only provided fields (PATCH semantics)
- **CRITICAL**: Validates folder and contact belong to workspace (data integrity enforcement)
- Automatically sets `completed_at` when status changes to "done"
- Clears `completed_at` when status changes away from "done"
- Validates assigned user belongs to workspace

**Data Integrity:**
- Prevents tasks from pointing to folders/contacts from another workspace
- For MVP: Enforced in service layer (validates `folder_id`/`contact_id` belong to same `workspace_id`)
- Later: Can be hardened with composite keys/FKs for database-level enforcement

**Key Features:**
- **Quick Updates**: Can send just one field (e.g., just status change)
- **Automatic Completion Tracking**: Sets completion timestamp automatically
- **Position Updates**: Supports drag-and-drop reordering
- **Validation**: Ensures all relationships remain valid

**Use Cases:**
- Quick status updates (mark as done)
- Drag-and-drop reordering (update position)
- Update due date
- Reassign task to different user
- Link/unlink contact

---

#### 4.5. Delete Task (Soft Delete)

**Endpoint:** `DELETE /tasks/{task_id}`

**Purpose:** Soft deletes a task by setting the `deleted_at` timestamp.

**What It Does:**
- Sets `deleted_at` timestamp instead of permanently deleting
- Task remains in database but is excluded from normal queries
- Can be restored later if needed

**Key Features:**
- **Data Safety**: Prevents accidental data loss
- **Recovery**: Tasks can be restored
- **CRM Protection**: Important for CRM where tasks contain lead information

**Why Soft Delete:**
- SMEs may panic if they delete tasks containing lead information
- Allows recovery of accidentally deleted tasks
- Maintains data integrity and audit trail

**Use Cases:**
- User deletes task from UI
- Bulk task cleanup
- Archive completed tasks

---

#### 4.6. Restore Task

**Endpoint:** `POST /tasks/{task_id}/restore`

**Purpose:** Restores a soft-deleted task by clearing the `deleted_at` timestamp.

**What It Does:**
- Clears the `deleted_at` timestamp
- Task becomes visible in normal queries again
- All task data remains intact

**Key Features:**
- **Recovery**: Allows undoing accidental deletions
- **Data Preservation**: All task information is preserved
- **Access Validation**: Ensures user has workspace access

**Use Cases:**
- User accidentally deleted a task
- Restore archived tasks
- Undo bulk deletions

---

#### 4.7. Normalize Task Positions

**Endpoint:** `POST /tasks/normalize-positions`

**Purpose:** Normalizes task positions to whole numbers (1.0, 2.0, 3.0, etc.) to prevent float precision issues.

**What It Does:**
- Reorders all tasks by their current position
- Assigns new whole number positions (1.0, 2.0, 3.0, etc.)
- Prevents float precision issues from repeated drag-and-drop operations

**Key Features:**
- **Precision Management**: Prevents float precision issues
- **Clean Math**: Keeps position calculations simple
- **Periodic Maintenance**: Should be called periodically or via background task

**Why It's Needed:**
- After 100+ drag-and-drop operations between same two tasks, float precision can become an issue
- Normalization keeps positions clean and predictable
- Improves performance and prevents ordering bugs

**Use Cases:**
- Periodic background task to maintain data quality
- Manual cleanup after heavy drag-and-drop usage
- Data maintenance operations

---

## 6. Sub-Tasks Module

The Sub-Tasks module provides checklist functionality for tasks. All endpoints are prefixed with `/tasks`.

### Overview

Sub-tasks allow breaking down a task into smaller checklist items. Each sub-task is a task with a `parent_task_id` reference. Sub-tasks inherit the folder from their parent task and are automatically filtered by workspace.

### Key Concepts

- **Parent-Child Relationship**: Sub-tasks reference a parent task via `parent_task_id`
- **Inheritance**: Sub-tasks inherit folder from parent task
- **Status Toggle**: Sub-tasks can be toggled between TODO and DONE
- **Workspace Isolation**: All sub-tasks are scoped to workspace

### Endpoints

#### 6.1. List Sub-Tasks

**Endpoint:** `GET /tasks/{task_id}/subtasks`

**Purpose:** Retrieves all sub-tasks (checklist items) for a parent task.

**What It Returns:**
- List of sub-tasks sorted by position and creation date

**Use Cases:**
- Display checklist in task detail view
- Show progress on task completion

---

#### 6.2. Create Sub-Task

**Endpoint:** `POST /tasks/{task_id}/subtasks`

**Purpose:** Adds a checklist item to a parent task.

**What Can Be Set:**
- Sub-task title (required)
- Description (optional)

**What It Does:**
- Validates workspace access
- Creates sub-task linked to parent task
- Inherits folder from parent task
- Returns complete sub-task information

**Use Cases:**
- Add checklist item to task
- Break down task into smaller steps

---

#### 6.3. Toggle Sub-Task

**Endpoint:** `PATCH /tasks/subtasks/{subtask_id}`

**Purpose:** Toggles completion status of a sub-task.

**What It Does:**
- If sub-task is TODO, changes to DONE and sets completed_at
- If sub-task is DONE, changes to TODO and clears completed_at
- Returns updated sub-task

**Use Cases:**
- Check/uncheck checklist items
- Track progress on task completion

---

#### 6.4. Delete Sub-Task

**Endpoint:** `DELETE /tasks/subtasks/{subtask_id}`

**Purpose:** Removes a checklist item (soft delete).

**What It Does:**
- Soft deletes the sub-task
- Allows recovery if needed

**Use Cases:**
- Remove checklist item
- Clean up completed checklist items

---

## 7. Reminders Module

The Reminders module provides task notification scheduling. All endpoints are prefixed with `/reminders`.

### Overview

Reminders allow users to schedule notifications for tasks at specific timestamps. The system supports querying upcoming reminders and automatically tracks notification status.

### Key Concepts

- **Task-Linked**: Each reminder is linked to a specific task
- **Timestamp-Based**: Reminders use specific datetime for scheduling
- **Notification Tracking**: Tracks whether reminder has been sent/notified
- **Upcoming Queries**: Can query reminders for next N hours

### Endpoints

#### 7.1. Create Reminder

**Endpoint:** `POST /reminders/`

**Purpose:** Sets a specific timestamp for a task notification.

**What Can Be Set:**
- Task ID (required)
- Reminder timestamp (required)

**What It Does:**
- Validates workspace access
- Creates reminder linked to task
- Returns complete reminder information

**Use Cases:**
- Set reminder for task
- Schedule notification for specific time

---

#### 7.2. Get Upcoming Reminders

**Endpoint:** `GET /reminders/upcoming`

**Purpose:** Retrieves all reminders triggered in the next N hours.

**Query Parameters:**
- `hours_ahead`: Hours ahead to look for reminders (default: 24, max: 168)

**What It Returns:**
- List of reminders for tasks in user's workspaces
- Sorted by reminder timestamp (ascending)

**Use Cases:**
- Display upcoming reminders in notification center
- Send push notifications for upcoming reminders

---

#### 7.3. Delete Reminder

**Endpoint:** `DELETE /reminders/{reminder_id}`

**Purpose:** Cancels a reminder (soft delete).

**What It Does:**
- Soft deletes the reminder
- Prevents reminder from being triggered

**Use Cases:**
- Cancel scheduled reminder
- Remove reminder from task

---

## 8. Planner Module

The Planner module provides "My Day" / "Focus" view functionality. All endpoints are prefixed with `/planner`.

### Overview

The Planner module implements the "Any.do" style "Focus" view, allowing users to see tasks assigned to the current date and manage their daily planner.

### Key Concepts

- **Today's View**: Shows tasks due today based on user's timezone
- **Timezone Awareness**: Respects user's timezone for accurate "today" calculation
- **Add to Today**: Can add existing tasks to "Today" view by setting due_at
- **Remove from Today**: Can remove tasks from "Today" without deleting them

### Endpoints

#### 8.1. Get Today's Planner

**Endpoint:** `GET /planner/today`

**Purpose:** Returns tasks assigned to the current date (Any.do "Focus" view).

**Headers:**
- `X-Timezone`: User's timezone (e.g., "America/New_York") for accurate date calculation

**What It Returns:**
- List of tasks due today
- Sorted by priority (descending), then position, then creation date
- Total count of tasks

**Key Features:**
- **Timezone-Aware**: Calculates "today" based on user's timezone
- **Priority Sorting**: High priority tasks appear first
- **Automatic Filtering**: Only returns tasks due today

**Use Cases:**
- Display "My Day" view
- Show daily focus tasks
- Daily planner interface

---

#### 8.2. Add Task to Today

**Endpoint:** `POST /planner/add`

**Purpose:** Adds an existing task to the "Today" view by setting due_at to today.

**Headers:**
- `X-Timezone`: User's timezone (optional, defaults to UTC)

**What It Does:**
- Sets task's due_at to end of today (in user's timezone)
- Task appears in "Today" view
- Returns updated task

**Use Cases:**
- Add task to daily planner
- Schedule task for today

---

#### 8.3. Remove Task from Today

**Endpoint:** `DELETE /planner/{task_id}`

**Purpose:** Removes a task from "Today" view without deleting the task itself.

**What It Does:**
- Clears task's due_at field
- Task no longer appears in "Today" view
- Task remains in workspace and can be accessed normally

**Use Cases:**
- Remove task from daily planner
- Unschedule task from today

---

## 9. Contacts Module

The Contacts module provides contact/lead management with activity tracking. All endpoints are prefixed with `/contacts`.

### Overview

The Contacts module enables CRM functionality by managing contacts/leads and linking them to tasks for activity tracking. Each contact belongs to a workspace and supports soft deletes.

### Key Concepts

- **Workspace Isolation**: All contacts are scoped to a workspace
- **Activity Tracking**: Tasks can be linked to contacts via `contact_id`
- **Soft Deletes**: Contacts use soft delete for data recovery
- **Activity Feed**: Can retrieve all tasks associated with a contact

### Endpoints

#### 9.1. List Contacts

**Endpoint:** `GET /contacts/`

**Purpose:** Retrieves all contacts in the current workspace.

**Query Parameters:**
- `include_deleted`: Include soft-deleted contacts (default: false)

**What It Returns:**
- List of contacts with name, email, phone, company, etc.

**Use Cases:**
- Display contact list
- Show contact picker when creating tasks

---

#### 9.2. Create Contact

**Endpoint:** `POST /contacts/`

**Purpose:** Creates a new contact in the current workspace.

**What Can Be Set:**
- Contact name (required)
- Email
- Phone
- Company

**Use Cases:**
- Add new lead/contact
- Import contacts

---

#### 9.3. Get Contact

**Endpoint:** `GET /contacts/{contact_id}`

**Purpose:** Retrieves detailed information about a specific contact.

**Use Cases:**
- Display contact details
- Edit contact form pre-population

---

#### 9.4. Update Contact

**Endpoint:** `PATCH /contacts/{contact_id}`

**Purpose:** Updates contact information.

**What Can Be Updated:**
- Name
- Email
- Phone
- Company

**Use Cases:**
- Update contact information
- Correct contact details

---

#### 9.5. Delete Contact

**Endpoint:** `DELETE /contacts/{contact_id}`

**Purpose:** Soft deletes a contact.

**Use Cases:**
- Remove contact from workspace
- Archive contact

---

#### 9.6. Get Contact Activities

**Endpoint:** `GET /contacts/{contact_id}/activities`

**Purpose:** Retrieves all tasks (activities) associated with a contact.

**What It Returns:**
- List of tasks linked to the contact
- Includes both completed and pending tasks
- Sorted by creation date (descending)

**Use Cases:**
- Display contact activity feed
- Show interaction history
- Track relationship with contact

---

## Error Responses

All endpoints may return standard HTTP error responses:

### 400 Bad Request
Returned when request validation fails, such as invalid data format or missing required fields.

### 401 Unauthorized
Returned when authentication fails, token is missing, invalid, or expired.

### 403 Forbidden
Returned when user doesn't have permission to access a resource, such as accessing another workspace's data.

### 404 Not Found
Returned when a requested resource doesn't exist, such as a task or workspace that can't be found.

### 500 Internal Server Error
Returned when an unexpected server error occurs.

---

## Authentication Flow

1. **Signup/Login**: User signs up or logs in, receives JWT token with `user_id` and `workspace_id`
2. **Automatic Workspace Creation**: During signup, one workspace is automatically created for the user
3. **Token Storage**: Frontend stores JWT token securely (local storage, secure cookie, etc.)
4. **API Calls**: Include token in `Authorization: Bearer <token>` header for all protected endpoints
5. **Token Expiration**: Token expires after configured time (default: 24 hours). User must login again.

**Note:** Workspace switching is currently disabled. Each user has one workspace that is automatically created during signup.

---

## Multi-Tenancy

**CRITICAL**: All data is isolated by `workspace_id`. The backend:

- **Always filters by workspace**: Every query includes `workspace_id` from JWT token
- **Never relies on just user_id**: Prevents cross-workspace data leakage
- **Validates workspace access**: All operations check user membership
- **Complete isolation**: Users can only access data from workspaces they belong to

This ensures that:
- User A in Workspace 1 cannot see User B's tasks in Workspace 2
- Each user has their own isolated workspace (one workspace per user)
- All data is automatically filtered by the workspace from the JWT token

---

## Key Design Principles

### Atomic Operations
Critical operations like signup are atomic - either everything succeeds or everything fails. This prevents partial data states and ensures data consistency.

### Soft Deletes
Tasks and contacts use soft deletes (timestamp-based) instead of hard deletes. This allows data recovery and maintains audit trails, which is critical for CRM systems.

### Position Ordering
Tasks use float-based positions for drag-and-drop UI. Positions are normalized periodically to prevent precision issues.

### Timezone Awareness
"My Day" feature respects user timezones to ensure tasks due "today" are calculated correctly for global users.

### Permission Control
Workspace operations validate user permissions. Only owners and admins can add members, ensuring proper access control.

### PATCH Semantics
Update endpoints use PATCH semantics - only provided fields are updated. This enables quick updates and reduces bandwidth.

### Automatic Snooze Expiration
Tasks with status "snoozed" automatically change back to "todo" when the `snooze_until` timestamp expires. A background scheduler runs every minute to check for expired snoozes and update task statuses automatically. This ensures users don't forget about snoozed tasks.

### Database Indexes
Critical indexes are automatically created for optimal query performance. The system uses:
- **Composite partial indexes** that match actual query patterns (e.g., `(workspace_id) WHERE deleted_at IS NULL`)
- **Strategic indexing** - only critical indexes are created by default, optional indexes can be added based on performance monitoring
- **Important**: PostgreSQL does NOT auto-index foreign keys - all foreign keys used in queries are explicitly indexed

This ensures fast queries without over-indexing (which would slow down writes). See the [Database Indexes](#database-indexes) section for details.

---

## Database Indexes

The database uses indexes to optimize query performance. Indexes are automatically created when the database is initialized via the `init_db()` function.

### Implementation

Indexes are implemented in two ways:

1. **Model-Level Indexes**: Simple indexes are defined directly in SQLModel models using `index=True` on field definitions
2. **SQL-Based Indexes**: Partial indexes (with WHERE clauses) are created via SQL in `app/core/indexes.py` for better efficiency

### Critical Indexes (Automatically Created)

These indexes are essential for performance and are created automatically when the application starts:

**Tasks Table:**
- `idx_tasks_folder_active` - `(workspace_id, folder_id) WHERE deleted_at IS NULL`
  - Query: "tasks in this folder (active only)" OR "active tasks in this workspace"
  - Impact: Makes folder-based task filtering fast, AND efficiently serves workspace-only queries
  - Note: B-tree left-most prefix rule allows `(workspace_id, folder_id)` to efficiently serve queries filtering only by `workspace_id`, making a separate `workspace_id` index redundant
  
- `idx_tasks_subtasks` - `(parent_task_id) WHERE deleted_at IS NULL AND parent_task_id IS NOT NULL`
  - Query: "subtasks for this parent task"
  - Impact: Makes sub-task/checklist retrieval fast

**Folders Table:**
- `workspace_id` - Indexed via `index=True` in model. Used in every folder query (multi-tenant filtering)

**Reminders Table:**
- `task_id` - Indexed via `index=True` in model. For finding reminders for a specific task

**Contacts Table:**
- `workspace_id` - Indexed via `index=True` in model. Used in every contact query (multi-tenant filtering)
- `idx_contacts_deleted_at` - Partial index created via SQL. Only indexes non-deleted rows (`WHERE deleted_at IS NULL`)

**Workspace Members Table:**
- `user_id` - Indexed via `index=True` in model. For finding all workspaces a user belongs to (used during login)
- `workspace_id` - Part of composite primary key (automatically indexed). For finding all members of a workspace
- `idx_workspace_members_user_id` - Additional index created via SQL for faster user-to-workspace lookups

**Users Table:**
- `email` - Unique index automatically created by unique constraint. Used for login lookups

### Why Partial Indexes?

Partial indexes (with WHERE clauses) are used for soft delete filtering because:
- **Smaller Size**: Only indexes non-deleted rows, reducing index size
- **Faster Queries**: Smaller index means faster scans
- **Better Performance**: More efficient than full indexes for filtered queries

Example: `CREATE INDEX idx_tasks_deleted_at ON tasks(deleted_at) WHERE deleted_at IS NULL`

### Optional Indexes (Add Based on Performance)

These indexes are available in `app/core/indexes.py` but commented out. Enable them only if performance monitoring shows they're needed:

**Tasks Table:**
- `idx_tasks_ordering` - `(workspace_id, folder_id, position) WHERE deleted_at IS NULL`
  - Add if `ORDER BY position` becomes slow with many tasks
  - Matches exact list view query pattern: `WHERE workspace_id = ? [AND folder_id = ?] ORDER BY position`
  - Replaces needing separate position index
  - **MVP tip**: Don't add it now - add when sorting becomes slow
  
- `idx_tasks_my_tasks` - `(workspace_id, assigned_to_user_id) WHERE deleted_at IS NULL`
  - Add if "My Tasks" view is slow
  
- `idx_tasks_due_soon` - `(workspace_id, due_at) WHERE deleted_at IS NULL`
  - Add if "Today/Upcoming" queries are slow
  
- `idx_tasks_status` - `(workspace_id, status) WHERE deleted_at IS NULL`
  - Add if heavy status filtering is slow
  
- `idx_tasks_snooze` - `(status, snooze_until) WHERE deleted_at IS NULL AND status = 'snoozed'`
  - Add if snooze expiration queries are slow

**Contacts Table:**
- `idx_contacts_email` - `(workspace_id, email) WHERE deleted_at IS NULL`
  - Add if exact email lookup is frequent

### Index Management

**Automatic Creation:**
- Indexes are created automatically when `init_db()` is called (on application startup)
- The `create_indexes()` function in `app/core/indexes.py` handles index creation
- Uses `CREATE INDEX IF NOT EXISTS` to prevent errors if indexes already exist

**Adding Optional Indexes:**
1. Open `app/core/indexes.py`
2. Find the optional index you want to add
3. Uncomment the corresponding SQL statement
4. Restart the application

**Monitoring Index Usage:**
Use PostgreSQL's statistics to monitor which indexes are being used:
```sql
SELECT * FROM pg_stat_user_indexes WHERE schemaname = 'public';
```

If an index shows `idx_scan = 0` (never used), consider removing it to improve write performance.

**Index Costs:**
- **Storage**: Each index uses 10-30% additional disk space
- **Write Performance**: INSERT/UPDATE/DELETE operations are slightly slower (must update both table and index)
- **Benefits**: Queries can be 10x to 1000x faster with proper indexes

The current implementation balances query performance with write performance by only creating critical indexes by default.

---

## Swagger UI

Interactive API documentation is available at:
- **Swagger UI**: `http://localhost:8006/docs`
- **ReDoc**: `http://localhost:8006/redoc`

You can test all endpoints directly from the Swagger UI interface, which provides:
- Interactive endpoint testing
- Request/response schema visualization
- Authentication token input
- Example request/response data
