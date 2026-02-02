"""
Database Index Creation - Optimized for Multi-Tenant Query Patterns

IMPORTANT NOTES:
1. PostgreSQL does NOT auto-index foreign keys - we must create indexes explicitly
2. Composite partial indexes are more efficient than individual indexes
3. Indexes should match actual query patterns, not just individual columns
4. Use partial indexes with WHERE clauses for filtered queries (active records only)

Index Strategy:
- Use composite partial indexes that match common query patterns
- Focus on workspace_id + common filters (deleted_at IS NULL)
- Add optional indexes only if performance monitoring shows they're needed
"""
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine


async def create_indexes(engine: AsyncEngine):
    """
    Create optimized database indexes for multi-tenant query patterns.
    
    This function creates composite partial indexes that match actual query patterns,
    rather than individual column indexes. This reduces write overhead while maximizing
    query performance.
    
    Each index is created in its own transaction to prevent one failure from aborting all.
    """
    # ============================================
    # CRITICAL INDEXES - MVP-Safe (Lean & Fast)
    # ============================================
    
    # Tasks Table - Most Common Queries
    # Query: "tasks in this folder (active only)" OR "active tasks in this workspace"
    # Note: The composite index (workspace_id, folder_id) can efficiently serve queries
    # filtering only by workspace_id due to B-tree left-most prefix rule.
    async with engine.begin() as conn:
        try:
            await conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_tasks_folder_active 
                ON tasks(workspace_id, folder_id) 
                WHERE deleted_at IS NULL
            """))
            print("✓ Created index: idx_tasks_folder_active (workspace_id, folder_id WHERE deleted_at IS NULL)")
        except Exception as e:
            print(f"⚠ Index creation warning: {e}")
    
    # Query: "subtasks for this parent task"
    async with engine.begin() as conn:
        try:
            await conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_tasks_subtasks 
                ON tasks(parent_task_id) 
                WHERE deleted_at IS NULL AND parent_task_id IS NOT NULL
            """))
            print("✓ Created index: idx_tasks_subtasks (parent_task_id WHERE deleted_at IS NULL)")
        except Exception as e:
            print(f"⚠ Index creation warning: {e}")
    
    # Contacts Table - Most Common Query
    # Query: "active contacts in this workspace"
    async with engine.begin() as conn:
        try:
            await conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_contacts_workspace_active 
                ON contacts(workspace_id) 
                WHERE deleted_at IS NULL
            """))
            print("✓ Created index: idx_contacts_workspace_active (workspace_id WHERE deleted_at IS NULL)")
        except Exception as e:
            print(f"⚠ Index creation warning: {e}")
    
    # Folders Table - Most Common Query
    # Query: "active folders in this workspace"
    async with engine.begin() as conn:
        try:
            await conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_folders_workspace_active 
                ON folders(workspace_id) 
                WHERE deleted_at IS NULL
            """))
            print("✓ Created index: idx_folders_workspace_active (workspace_id WHERE deleted_at IS NULL)")
        except Exception as e:
            print(f"⚠ Index creation warning: {e}")
    
    # Folders - Unique constraint: folder names don't duplicate per workspace
    async with engine.begin() as conn:
        try:
            await conn.execute(text("""
                CREATE UNIQUE INDEX IF NOT EXISTS idx_folders_workspace_name_unique 
                ON folders(workspace_id, name) 
                WHERE deleted_at IS NULL
            """))
            print("✓ Created unique index: idx_folders_workspace_name_unique (workspace_id, name WHERE deleted_at IS NULL)")
        except Exception as e:
            print(f"⚠ Index creation warning: {e}")
    
    # Reminders Table - Critical for Performance
    # Query: "reminders due now that are not notified"
    async with engine.begin() as conn:
        try:
            await conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_reminders_upcoming 
                ON reminders(reminder_at) 
                WHERE deleted_at IS NULL AND notified = false
            """))
            print("✓ Created index: idx_reminders_upcoming (reminder_at WHERE deleted_at IS NULL AND notified = false)")
        except Exception as e:
            print(f"⚠ Index creation warning: {e}")
    
    # Query: "reminders for this task"
    async with engine.begin() as conn:
        try:
            await conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_reminders_task 
                ON reminders(task_id) 
                WHERE deleted_at IS NULL
            """))
            print("✓ Created index: idx_reminders_task (task_id WHERE deleted_at IS NULL)")
        except Exception as e:
            print(f"⚠ Index creation warning: {e}")
    
    # Workspace Members - For Login/Workspace Lookup
    # Query: "all workspaces a user belongs to"
    async with engine.begin() as conn:
        try:
            await conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_workspace_members_user_id 
                ON workspace_members(user_id)
            """))
            print("✓ Created index: idx_workspace_members_user_id (for login/workspace lookup)")
        except Exception as e:
            print(f"⚠ Index creation warning: {e}")
    
    # ============================================
    # OPTIONAL INDEXES - Add Only If Performance Monitoring Shows Need
    # ============================================
    # Uncomment these indexes ONLY if you notice slow queries in production
    
    # Tasks - Ordering index (if ORDER BY position is slow)
    # Most todo apps order by position, due_at, or created_at.
    # If you frequently do ORDER BY position, consider this composite index:
    # async with engine.begin() as conn:
    #     await conn.execute(text("""
    #         CREATE INDEX IF NOT EXISTS idx_tasks_ordering 
    #         ON tasks(workspace_id, folder_id, position) 
    #         WHERE deleted_at IS NULL
    #     """))
    # This replaces needing separate position index and matches your exact list view query pattern.
    # MVP tip: Don't add it now - add when it hurts (when sorting becomes slow).
    
    # Tasks - "My Tasks" view (if frequently filtering by assigned user)
    # async with engine.begin() as conn:
    #     await conn.execute(text("""
    #         CREATE INDEX IF NOT EXISTS idx_tasks_my_tasks 
    #         ON tasks(workspace_id, assigned_to_user_id) 
    #         WHERE deleted_at IS NULL AND assigned_to_user_id IS NOT NULL
    #     """))
    
    # Tasks - "Today/Upcoming" view (if frequently filtering by due date)
    # async with engine.begin() as conn:
    #     await conn.execute(text("""
    #         CREATE INDEX IF NOT EXISTS idx_tasks_due_soon 
    #         ON tasks(workspace_id, due_at) 
    #         WHERE deleted_at IS NULL AND due_at IS NOT NULL
    #     """))
    
    # Tasks - Status filtering (if heavy status filtering is slow)
    # async with engine.begin() as conn:
    #     await conn.execute(text("""
    #         CREATE INDEX IF NOT EXISTS idx_tasks_status 
    #         ON tasks(workspace_id, status) 
    #         WHERE deleted_at IS NULL
    #     """))
    
    # Tasks - Snooze expiration (if snooze queries are slow)
    # async with engine.begin() as conn:
    #     await conn.execute(text("""
    #         CREATE INDEX IF NOT EXISTS idx_tasks_snooze 
    #         ON tasks(status, snooze_until) 
    #         WHERE deleted_at IS NULL AND status = 'snoozed' AND snooze_until IS NOT NULL
    #     """))
    
    # Contacts - Email lookup (if exact email search is frequent)
    # async with engine.begin() as conn:
    #     await conn.execute(text("""
    #         CREATE INDEX IF NOT EXISTS idx_contacts_email 
    #         ON contacts(workspace_id, email) 
    #         WHERE deleted_at IS NULL AND email IS NOT NULL
    #     """))
    
    print("\n✅ Database indexes created successfully!")
    print("📊 Monitor query performance and add optional indexes as needed.")
    print("💡 Remember: PostgreSQL does NOT auto-index foreign keys!")


async def drop_optional_indexes(engine: AsyncEngine):
    """
    Drop optional indexes if they're not being used.
    Call this if you notice indexes are slowing down writes without improving reads.
    """
    async with engine.begin() as conn:
        # Example: Drop optional indexes
        # await conn.execute(text("DROP INDEX IF EXISTS idx_tasks_my_tasks"))
        # await conn.execute(text("DROP INDEX IF EXISTS idx_tasks_due_soon"))
        pass
