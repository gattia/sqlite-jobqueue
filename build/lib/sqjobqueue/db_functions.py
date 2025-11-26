import sqlite3
import os
import json

def initialize_db(db_path, table_prefix, sublists=('todo', 'inprogress', 'done', 'failed',)):
    """
    Initializes the SQLite database with the specified table prefix and sublists.

    Parameters:
    - db_path: Path to the SQLite database.
    - table_prefix: The prefix for the tables to be created.
    - sublists: A list of sublists to be created as tables.
    """
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
    
        for sublist in sublists:
            tablename = f'{table_prefix}_{sublist}'
            cursor.execute(f'''CREATE TABLE IF NOT EXISTS {tablename} (
                                id INTEGER PRIMARY KEY AUTOINCREMENT,
                                participant TEXT
                            )''')
        conn.commit()

def populate_db_from_dict(db_path, dictionary):
    """
    Populates the SQLite database with the specified dictionary.

    Parameters:
    - db_path: Path to the SQLite database.
    - dictionary: A dictionary where the keys are the table names and the values are lists of participants.
    """
    # if dictionary is a string, load it as a json
    if isinstance(dictionary, str):
        print('loading dictionary from file json file')
        with open(dictionary, 'r') as f:
            dictionary = json.load(f)
    else:
        print('using dictionary passed as argument')

    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
    
        for tablename, list_participants in dictionary.items():
            cursor.executemany(f"INSERT INTO {tablename} (participant) VALUES (?)",
                            [(participant,) for participant in list_participants])

        conn.commit()


def get_queue_summary(db_path, N=5):
    """
    Prints a summary of the database queues, including the count of items in each table
    and the first N items if available.
    
    Parameters:
    - db_path: Path to the SQLite database.
    - N: The number of items to display from each table. Default is 5.
    """
    with sqlite3.connect(db_path, timeout=10.0) as conn:
        cursor = conn.cursor()

        # List of all tables to summarize
        # get lits of all tables, sort them in alphabetical order
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = sorted([table[0] for table in cursor.fetchall()])
        # tables = ['nsm_todo', 'nsm_inprogress', 'nsm_done', 'nsm_failed',
        #           'comak_todo', 'comak_inprogress', 'comak_done', 'comak_failed']

        # Iterate over each table to get the summary
        for table in tables:
            # Count the number of items in the table
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            count = cursor.fetchone()[0]
            print(f"Table '{table}': {count} items")

            # If there are items in the table, fetch and display the first N items
            if count > 0:
                cursor.execute(f"SELECT * FROM {table} LIMIT ?", (N,))
                rows = cursor.fetchall()
                print(f"First {min(N, count)} items in '{table}':")
                for row in rows:
                    print(row)
            print()  # Blank line for readability between tables
    
def move_items_between_tables(db_path, source_table, target_table):
    """
    Moves all items from the source table to the target table.

    Parameters:
    - db_path: Path to the SQLite database.
    - source_table: The name of the table to move items from.
    - target_table: The name of the table to move items to.
    """
    
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()

            # Get the current length of the target table
            cursor.execute(f"SELECT COUNT(*) FROM {target_table}")
            target_count_before = cursor.fetchone()[0]

            # Fetch all items from the source table
            cursor.execute(f"SELECT participant FROM {source_table}")
            items = cursor.fetchall()

            # Check if there are items to move
            if items:
                # Insert all items back into the target table
                cursor.executemany(f"INSERT INTO {target_table} (participant) VALUES (?)", items)

                # Delete all items from the source table
                cursor.execute(f"DELETE FROM {source_table}")

                # Log the details of the operation
                print(f"Table '{target_table}' had {target_count_before} items before.")
                print(f"Number of items moved from '{source_table}' to '{target_table}': {len(items)}")
                print(f"List of items added to '{target_table}': {[item[0] for item in items]}")
                
            else:
                print(f"No items to move from '{source_table}' to '{target_table}'.")
            
            conn.commit()

    except Exception as e:
        print(f'Error in move_items_between_tables: {str(e)}')

def rollback_inprogress(db_path, task):
    """
    Rolls back the inprogress table to the todo table for a specific task.

    Parameters:
    - db_path: Path to the SQLite database.
    - task: The name of the task to rollback.
    """
    move_items_between_tables(db_path, f'{task}_inprogress', f'{task}_todo')
    
def rollback_failed(db_path, task):
    """
    Rolls back the failed table to the todo table for a specific task.

    Parameters:
    - db_path: Path to the SQLite database.
    - task: The name of the task to rollback.
    - fail_type: The type of failure to rollback.
    """
    move_items_between_tables(db_path, f'{task}_failed', f'{task}_todo')

def rollback_done(db_path, task):
    """
    Rolls back the done table to the todo table for a specific task.

    Parameters:
    - db_path: Path to the SQLite database.
    - task: The name of the task to rollback.
    """
    move_items_between_tables(db_path, f'{task}_done', f'{task}_todo')
    

def add_item_to_table(db_path, table, item):
    """
    Adds an item to a specified table in the SQLite database.

    Parameters:
    - db_path: Path to the SQLite database.
    - table: The name of the table to add the item to.
    - item: The item to add to the table.
    """
    try:
        with sqlite3.connect(db_path, timeout=10.0) as conn:
            cursor = conn.cursor()
            cursor.execute("BEGIN IMMEDIATE TRANSACTION")
            cursor.execute(f"INSERT INTO {table} (participant) VALUES (?)", (item,))
            conn.commit()
            print(f"Item '{item}' added to table '{table}'.")

    except Exception as e:
        print(f'Error in add_to_table: {str(e)}')


def copy_table_contents(db_path, source_table, target_table):
    """
    Copies the contents of one table to another.

    Parameters:
    - db_path: Path to the SQLite database.
    - source_table: The name of the table to copy data from.
    - target_table: The name of the table to copy data to.
    """
    try:
        with sqlite3.connect(db_path) as conn:
        # Connect to the SQLite database
            cursor = conn.cursor()

            # Check if both source and target tables exist
            cursor.execute(f"SELECT name FROM sqlite_master WHERE type='table' AND name='{source_table}'")
            if not cursor.fetchone():
                raise ValueError(f"Source table '{source_table}' does not exist.")

            cursor.execute(f"SELECT name FROM sqlite_master WHERE type='table' AND name='{target_table}'")
            if not cursor.fetchone():
                raise ValueError(f"Target table '{target_table}' does not exist.")

            # Copy the contents from the source table to the target table
            cursor.execute(f"INSERT INTO {target_table} (participant) SELECT participant FROM {source_table}")
            
            # Log the details of the copy operation
            cursor.execute(f"SELECT COUNT(*) FROM {source_table}")
            source_count = cursor.fetchone()[0]
            cursor.execute(f"SELECT COUNT(*) FROM {target_table}")
            target_count_after = cursor.fetchone()[0]
            print(f"Copied {source_count} items from '{source_table}' to '{target_table}'.")
            print(f"Table '{target_table}' now has {target_count_after} items.")

            conn.commit()

    except Exception as e:
        print(f'Error in copy_table_contents: {str(e)}')

def get_all_items_in_table(db_path, table):
    """
    Retrieves all items from a specified table in the SQLite database.

    Parameters:
    - db_path: Path to the SQLite database.
    - table: The name of the table to retrieve items from.

    Returns:
    - A list of tuples containing the items from the table.
    """
    try:
        # Connect to the SQLite database
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()

            # Fetch all items from the specified table
            cursor.execute(f"SELECT id, participant FROM {table}")
            items = cursor.fetchall()

        return items

    except Exception as e:
        print(f'Error in get_all_items_in_table: {str(e)}')
        return None

def clear_table(db_path, table):
    """
    Clears all items from a specified table in the SQLite database.

    Parameters:
    - db_path: Path to the SQLite database.
    - table: The name of the table to clear.
    """
    try:
        # Connect to the SQLite database
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()

            # Get the current length of the table
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            count_before = cursor.fetchone()[0]

            # Delete all items from the table
            cursor.execute(f"DELETE FROM {table}")

            # Log the details of the operation
            print(f"Table '{table}' had {count_before} items before.")
            print(f"Deleted {count_before} items from '{table}'.")

            conn.commit()

    except Exception as e:
        print(f'Error in clear_table: {str(e)}')
        return None

def remove_duplicates_from_table(db_path, table):
    """
    Removes duplicate rows from a specified table in the SQLite database.

    Parameters:
    - db_path: Path to the SQLite database.
    - table: The name of the table to remove duplicates from.
    """
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()

            # First, ensure there are duplicates by counting how many duplicate 'participant' values exist
            cursor.execute(f'''
                DELETE FROM {table}
                WHERE id NOT IN (
                    SELECT MIN(id)
                    FROM {table}
                    GROUP BY participant
                )
            ''')

            # Log the operation details
            cursor.execute(f"SELECT COUNT(DISTINCT participant) FROM {table}")
            unique_count = cursor.fetchone()[0]
            print(f"Removed duplicates from table '{table}'. Now there are {unique_count} unique items.")

            conn.commit()

    except Exception as e:
        print(f'Error in remove_duplicates: {str(e)}')

def backup_table(db_path, table_name, backup_table_name):
    """
    Backs up a table by copying all of its contents to a new table.

    Parameters:
    - db_path: Path to the SQLite database.
    - table_name: The name of the table to back up.
    - backup_table_name: The name of the backup table.
    """
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            # Create the backup table if it doesn't exist
            cursor.execute(f"CREATE TABLE IF NOT EXISTS {backup_table_name} AS SELECT * FROM {table_name} WHERE 0")
            
            # Copy data from the original table to the backup table
            cursor.execute(f"INSERT INTO {backup_table_name} SELECT * FROM {table_name}")
            conn.commit()
            print(f"Backup of table '{table_name}' created as '{backup_table_name}'.")

    except Exception as e:
        print(f'Error in backup_table: {str(e)}')

def check_for_duplicates(db_path, table_name):
    """
    Checks for duplicates in a given table and prints the duplicated participants.

    Parameters:
    - db_path: Path to the SQLite database.
    - table_name: The name of the table to check for duplicates.
    
    Returns:
    - A list of tuples containing the duplicate participant entries.
    """
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            
            # Select participants that appear more than once
            cursor.execute(f'''
                SELECT participant, COUNT(*)
                FROM {table_name}
                GROUP BY participant
                HAVING COUNT(*) > 1
            ''')
            duplicates = cursor.fetchall()

            if duplicates:
                print(f"Duplicates found in table '{table_name}':")
                for row in duplicates:
                    print(f"Participant: {row[0]}, Count: {row[1]}")
            else:
                print(f"No duplicates found in table '{table_name}'.")

            return duplicates

    except Exception as e:
        print(f'Error in check_for_duplicates: {str(e)}')
        return None

def purge_done_items(db_path, table_prefix):
    """
    Deletes all entries from the 'done' table to clean up completed items.

    Parameters:
    - db_path: Path to the SQLite database.
    - table_prefix: The prefix of the task-related tables.
    """
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            table_name = f"{table_prefix}_done"
            cursor.execute(f"DELETE FROM {table_name}")
            conn.commit()
            print(f"All items have been purged from the '{table_name}' table.")

    except Exception as e:
        print(f'Error in purge_done_items: {str(e)}')

def list_all_tables(db_path):
    """
    Lists all the tables present in the SQLite database.

    Parameters:
    - db_path: Path to the SQLite database.
    
    Returns:
    - A list of all table names in the database.
    """
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [row[0] for row in cursor.fetchall()]
            print(f"Tables in the database: {tables}")
            return tables

    except Exception as e:
        print(f'Error in list_all_tables: {str(e)}')
        return None

def get_table_size(db_path, table_name):
    """
    Gets the number of rows in the specified table.

    Parameters:
    - db_path: Path to the SQLite database.
    - table_name: The name of the table to get the size of.
    
    Returns:
    - The number of rows in the table.
    """
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
            count = cursor.fetchone()[0]
            print(f"Table '{table_name}' contains {count} rows.")
            return count

    except Exception as e:
        print(f'Error in get_table_size: {str(e)}')
        return None

def get_all_table_sizes(db_path):
    """
    Gets the number of rows in all tables in the SQLite database.

    Parameters:
    - db_path: Path to the SQLite database.
    
    Returns:
        A dictionary with the table names as keys and the number of rows as values.
    """
    
    tables = list_all_tables(db_path)
    table_sizes = {}
    for table in tables:
        table_sizes[table] = get_table_size(db_path, table)
    return table_sizes

