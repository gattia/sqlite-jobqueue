import sqlite3

def get_next_queue_item(db_path, todo_table, in_progress_table):
    try:
        # Connect to the SQLite database
        with sqlite3.connect(db_path, timeout=10.0) as conn:
            cursor = conn.cursor()

            # Start a transaction with an exclusive lock
            # cursor.execute("BEGIN EXCLUSIVE TRANSACTION")
            cursor.execute("BEGIN IMMEDIATE TRANSACTION")
            
            # Fetch the most recent item from the todo table
            cursor.execute(f"SELECT id, participant FROM {todo_table} ORDER BY id ASC LIMIT 1")
            row = cursor.fetchone()
            
            if row is None:
                return 'empty'

            item_id, next_item = row

            # Move the item to the inprogress table
            cursor.execute(f"INSERT INTO {in_progress_table} (participant) VALUES (?)", (next_item,))
            cursor.execute(f"DELETE FROM {todo_table} WHERE id = ?", (item_id,))

            conn.commit()
            return next_item

    except sqlite3.Error as e:
        # Roll back any changes if an error occurs
        print(f"An error occurred: {e}")
        conn.rollback()
        return None
    
    finally:
        if conn:
            conn.close()

def mark_item_as_completed(db_path, item, in_progress_table, completed_tables):
    """
    Marks an item as completed in the in-progress table and moves it to one or more
    completed tables. Optionally adds the item to a todo table for a subsequent task.

    Parameters:
    - db_path: Path to the SQLite database.
    - item: The item to be marked as completed.
    - in_progress_table: The table from which the item will be removed.
    - completed_tables: A string, list, or tuple of tables where the item should be added
                        after completion. This can include both completed and new todo tables.
    """
    try:
        # Convert completed_tables to a list if it's a single string
        if isinstance(completed_tables, str):
            completed_tables = [completed_tables]
        elif isinstance(completed_tables, tuple):
            completed_tables = list(completed_tables)

        # Ensure completed_tables is now a list
        if not isinstance(completed_tables, list):
            raise ValueError("completed_tables must be a string, list, or tuple.")

        # Connect to the SQLite database
        with sqlite3.connect(db_path, timeout=10.0) as conn:
            cursor = conn.cursor()
        
            # Start a transaction with an exclusive lock
            # cursor.execute("BEGIN EXCLUSIVE TRANSACTION")
            cursor.execute("BEGIN IMMEDIATE TRANSACTION")
            # Remove the item from the in-progress table
            cursor.execute(f"DELETE FROM {in_progress_table} WHERE participant = ?", (item,))

            # Add the item to each of the specified tables (completed or todo)
            for table in completed_tables:
                cursor.execute(f"INSERT INTO {table} (participant) VALUES (?)", (item,))

            conn.commit()
            return

    except sqlite3.Error as e:
        # Roll back any changes if an error occurs
        print(f"An error occurred: {e}")
        conn.rollback()
        return None