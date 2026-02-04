# Modules and Features List

This document provides a plain-language overview of all modules and their features in the CRM Backend system.

---

## 1. Authentication Module

**Purpose:** Handles user account creation, login, and security features.

**Features:**
- **User Registration:** Create new user accounts with email and password
- **User Login:** Sign in with email and password to get access token
- **Password Management:** 
  - Change password when logged in
  - Request password reset via email if forgotten
  - Reset password using secure token from email
- **Email Verification:** 
  - Send verification code to email address
  - Verify email using one-time code
  - Resend verification code if needed
- **Automatic Workspace Setup:** When a user signs up, a workspace is automatically created for them
- **Secure Access:** All operations use secure password hashing and token-based authentication

---

## 2. Profile Module

**Purpose:** Manage user's own profile information.

**Features:**
- **View Profile:** See your own account details including name, email, and workspace information
- **Update Profile:** Change your name and account settings
- **Workspace Information:** View details about your automatically created workspace

---

## 3. Tasks Module

**Purpose:** Core task management functionality - create, organize, and track tasks.

**Features:**
- **Create Tasks:** Add new tasks with title, description, due date, and priority
- **List Tasks:** View all your tasks with filtering options:
  - Filter by status (to-do, in progress, done, etc.)
  - Filter by folder
  - Filter by priority level
  - Filter tasks due today
- **Update Tasks:** Modify task details like title, description, status, due date, or priority
- **Assign Tasks:** Assign tasks to yourself or other team members
- **Link to Contacts:** Connect tasks to contacts for activity tracking
- **Add Tags:** Label tasks with multiple tags for better organization
- **Task Status:** Track task progress through different statuses (to-do, in progress, done, cancelled, needs review, archived, snoozed)
- **Snooze Tasks:** Temporarily hide tasks until a specific date/time, then automatically bring them back
- **Task Ordering:** Drag and drop tasks to reorder them
- **Normalize Positions:** Clean up task ordering numbers to prevent issues
- **Delete Tasks:** Permanently remove tasks

---

## 4. Folders Module

**Purpose:** Organize tasks into groups or lists (like Personal, Work, Leads).

**Features:**
- **Create Folders:** Add new folders to group related tasks
- **List Folders:** View all folders in your workspace
- **View Folder Details:** See information about a specific folder
- **Update Folders:** Change folder name, color, or icon
- **Delete Folders:** Remove folders (with option to also delete all tasks inside)

---

## 5. Sub-Tasks Module

**Purpose:** Break down tasks into smaller checklist items.

**Features:**
- **View Sub-Tasks:** See all checklist items for a parent task
- **Add Sub-Tasks:** Create new checklist items under a task
- **Complete Sub-Tasks:** Mark checklist items as done or not done
- **Delete Sub-Tasks:** Remove checklist items

---

## 6. Reminders Module

**Purpose:** Set notifications for tasks at specific times.

**Features:**
- **Create Reminders:** Set a reminder for a task at a specific date and time
- **View Upcoming Reminders:** See all reminders scheduled for the next 24 hours
- **Cancel Reminders:** Remove reminders you no longer need

---

## 7. Planner Module (My Day)

**Purpose:** Daily planning view showing tasks scheduled for today.

**Features:**
- **View Today's Tasks:** See all tasks due today in one place
- **Add to Today:** Schedule an existing task for today by setting its due date
- **Remove from Today:** Clear a task's due date to remove it from today's view
- **Timezone Support:** Correctly shows "today" based on your timezone

---

## 8. Contacts Module

**Purpose:** Manage contacts and leads, and track their activities.

**Features:**
- **Create Contacts:** Add new contacts with name, email, phone, and company information
- **List Contacts:** View all contacts in your workspace
- **View Contact Details:** See full information about a specific contact
- **Update Contacts:** Modify contact information
- **Delete Contacts:** Remove contacts
- **Activity Feed:** See all tasks and activities linked to a contact in one place

---

## 9. Tags Module

**Purpose:** Create and manage labels that can be applied to tasks.

**Features:**
- **Create Tags:** Add new tags with name and optional color
- **List Tags:** View all tags in your workspace
- **View Tag Details:** See information about a specific tag
- **Update Tags:** Change tag name or color
- **Delete Tags:** Remove tags
- **Apply to Tasks:** Tags can be assigned to multiple tasks for better organization

---

## 10. Workspaces Module

**Purpose:** Manage workspaces (teams or organizations) and their members.

**Features:**
- **View Workspace:** See details about your workspace
- **Update Workspace:** Change workspace name
- **List Members:** See all members in your workspace
- **Add Members:** Invite users to join your workspace
- **Update Member Roles:** Change member permissions (owner, admin, member)
- **Remove Members:** Remove users from workspace
- **Member Status:** Manage member status (active, invited, suspended)

**Note:** For version 1, workspace creation is automatic during signup and workspace management features are limited.

---

## 11. Users Module

**Purpose:** User account management (kept for backward compatibility).

**Features:**
- **View User Details:** See user account information
- **Update User:** Modify user account details

**Note:** Most user management is handled through the Profile module.

---

## 12. Operations Module

**Purpose:** Administrative operations for managing users and system.

**Features:**
- **List All Users:** View all users in the system (admin only)
- **View User Details:** See information about any user (admin only)
- **Update User:** Modify any user's account (admin only)
- **Activate/Deactivate Users:** Enable or disable user accounts (admin only)

---

## 13. Logs Module

**Purpose:** Access application log files for troubleshooting.

**Features:**
- **View Logs:** Retrieve log files for a specific date to help diagnose issues

---

## Key System Features

### Automatic Features
- **Workspace Auto-Creation:** Every new user automatically gets their own workspace
- **Snooze Expiration:** Tasks that are snoozed automatically return to "to-do" status when the snooze time expires
- **Data Isolation:** Users can only see and manage data in their own workspace

### Security Features
- **Password Protection:** All passwords are securely hashed
- **Token-Based Access:** Secure access tokens required for all operations
- **Workspace Isolation:** Complete data separation between different workspaces
- **Permission Control:** Role-based access control for workspace members

### Organization Features
- **Task Filtering:** Multiple ways to filter and find tasks
- **Task Sorting:** Drag-and-drop ordering with automatic position management
- **Contact Linking:** Connect tasks to contacts for relationship tracking
- **Tag System:** Flexible labeling system for task organization
- **Folder Organization:** Group tasks into logical categories

---

## Module Relationships

- **Tasks** can belong to **Folders**, be linked to **Contacts**, have **Sub-Tasks**, have **Reminders**, and have **Tags**
- **Contacts** show all linked **Tasks** in their activity feed
- **Workspaces** contain all **Tasks**, **Contacts**, **Folders**, and **Tags**
- **Users** belong to **Workspaces** as members with specific roles
- **Planner** shows **Tasks** that are due today
- **Reminders** are linked to **Tasks** and notify at specific times

