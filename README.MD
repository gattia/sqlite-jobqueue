This library provides a simple job queue using SQLite.

## Installation

To install the package from the current source directory, run:
```bash
# activate your environment 
# cd into current directory
pip install .
```


## Overview & Basic Usage

This library facilitates managing simple job queues using an SQLite database. The core idea is to maintain lists (tables) of items representing jobs in different states, typically including 'todo', 'inprogress', 'done', and 'failed'.

A typical workflow involves:
1.  **Initialization**: Create the SQLite database and the necessary tables (e.g., `myqueue_todo`, `myqueue_inprogress`, `myqueue_done`, `myqueue_failed`) using `initialize_db`.
2.  **Population**: Add initial jobs/items to the 'todo' table using `populate_db_from_dict` or `add_item_to_table`.
3.  **Processing Loop**: 
    *   Fetch the next available job from the 'todo' table using `get_next_queue_item`. This function automatically moves the fetched item to the 'inprogress' table.
    *   Perform the task associated with the job.
    *   Mark the job's outcome using `mark_item_as_completed`. This function removes the item from the 'inprogress' table and adds it to one or more destination tables (e.g., 'done' for success, 'failed' for errors).
4.  **Monitoring**: Check the status of the queues using `get_queue_summary`.
5.  **Management**: Use functions like `rollback_failed`, `clear_table`, etc., for maintenance.

### Minimal Example

```python
import os
from sqjobqueue import (
    initialize_db, 
    populate_db_from_dict, 
    get_next_queue_item,
    mark_item_as_completed,
    get_queue_summary
)

# --- 1. Setup ---
db_file = 'my_minimal_queue.db'
table_prefix = 'minimal_jobs'
todo_table = f'{table_prefix}_todo'
inprogress_table = f'{table_prefix}_inprogress'
done_table = f'{table_prefix}_done'
failed_table = f'{table_prefix}_failed'

# Remove old db if it exists for clean example run
if os.path.exists(db_file):
    os.remove(db_file)

# --- 2. Initialize & Populate ---
initialize_db(db_file, table_prefix, sublists=['todo', 'inprogress', 'done', 'failed'])

initial_jobs = {todo_table: ['task1', 'task2', 'task3']}
populate_db_from_dict(db_file, initial_jobs)

print("--- Initial Queue State ---")
get_queue_summary(db_file)

# --- 3. Processing Loop ---
print("--- Processing Jobs ---")
while True:
    job_item = get_next_queue_item(db_file, todo_table, inprogress_table)

    if job_item == 'empty':
        print("Queue is empty. Finishing.")
        break
    elif job_item is None:
        print("An error occurred fetching the next item. Stopping.")
        break # Or handle error appropriately

    print(f"Processing job: {job_item}")
    
    # --- Simulate work ---
    try:
        # Replace this with your actual task processing
        if job_item == 'task2': # Simulate a failure for task2
            raise ValueError("Simulated processing error for task2")
        print(f"Successfully processed {job_item}")
        # Mark as done
        mark_item_as_completed(db_file, job_item, inprogress_table, done_table)
    except Exception as e:
        print(f"Failed to process {job_item}: {e}")
        # Mark as failed
        mark_item_as_completed(db_file, job_item, inprogress_table, failed_table)

# --- 4. Final State ---
print("\n--- Final Queue State ---")
get_queue_summary(db_file)

# Clean up the example db file
# os.remove(db_file)

There are functions to make a db and manage it. There are stored in `db_functions.py`.
There are functions to get the next item from the queue. There are stored in `queue_functions.py`.

Briefly, examples include: 

## Building & Managing the DB

#### Initialize db / tables

The below creates empty 

```python
from sqjobqueue import initialize_db

initialize_db(
    'my_db.db', 
    table_prefix='test_queue', 
    sublists=['todo', 'inprogress', 'done', 'failed'])
```

#### Populate db from a dictionary

```python
from sqjobqueue import populate_db_from_dict

populate_db_from_dict(
    'my_db.db', 
    {'test_queue_todo': ['item1', 'item2', 'item3']})
```

#### Populate db from a json file

```python
from sqjobqueue import populate_db_from_dict

populate_db_from_dict(
    'my_db.db', 
    'path/to/my_dict.json')
```

#### Get a summary of the db contents

```python
from sqjobqueue import get_queue_summary

get_queue_summary('my_db.db', N=5)
```

#### Move items between tables

```python
from sqjobqueue import move_items_between_tables

move_items_between_tables('my_db.db', 'test_queue_todo', 'test_queue_done')
```

You can also "roll back" tables, i.e. move items from `failed` back to `todo`, or 
from `done` back to `todo`. This is a convenience function to essentially call 
`move_items_between_tables` with the appropriate src and dest arguments.

```python
from sqjobqueue import rollback_failed, rollback_done, rollback_inprogress

# move test_queue_failed back to test_queue_todo
rollback_failed('my_db.db', 'test_queue')

# move test_queue_done back to test_queue_todo
rollback_done('my_db.db', 'test_queue')

# move test_queue_inprogress back to test_queue_todo
rollback_inprogress('my_db.db', 'test_queue')
```

#### Copy table contents

Copying leaves does not delete the source table. 

```python
from sqjobqueue import copy_table_contents

copy_table_contents('my_db.db', 'test_queue_todo', 'test_queue_done')
```

#### Get all items in a table

Returns a list of all of the items in a particualr table. 

```python
from sqjobqueue import get_all_items_in_table

get_all_items_in_table('my_db.db', 'test_queue_todo')
```

#### Clear a table

Use this with caution!

```python
from sqjobqueue import clear_table

clear_table('my_db.db', 'test_queue_todo')
```

#### Remove duplicates from a table

```python
from sqjobqueue import remove_duplicates_from_table

remove_duplicates_from_table('my_db.db', 'test_queue_todo')
```

#### Backup a table

```python
from sqjobqueue import backup_table

backup_table('my_db.db', 'test_queue_todo', 'test_queue_todo_backup')
```

#### Add a single item to a table

```python
from sqjobqueue import add_item_to_table

add_item_to_table('my_db.db', 'test_queue_todo', 'new_item_4')
```

#### Check for duplicates in a table

```python
from sqjobqueue import check_for_duplicates

duplicates = check_for_duplicates('my_db.db', 'test_queue_todo')
# Prints duplicates and returns them as a list
```

#### Purge the 'done' table

Clears all items from the specified 'done' table (e.g., 'test_queue_done').

```python
from sqjobqueue import purge_done_items

purge_done_items('my_db.db', 'test_queue')
```

#### List all tables in the database

```python
from sqjobqueue import list_all_tables

table_list = list_all_tables('my_db.db')
```

#### Get the size (number of rows) of a table

```python
from sqjobqueue import get_table_size

size = get_table_size('my_db.db', 'test_queue_todo')
```

#### Get the sizes of all tables

Returns a dictionary with table names as keys and their sizes as values.

```python
from sqjobqueue import get_all_table_sizes

all_sizes = get_all_table_sizes('my_db.db')
```


## Using the Queue

#### Get the next item from the queue

```python
from sqjobqueue import get_next_queue_item

next_item = get_next_queue_item('my_db.db', 'test_queue_todo', 'test_queue_inprogress')
if next_item == 'empty':
    print("Queue is empty.")
elif next_item:
    print(f"Processing item: {next_item}")
    # ... process the item ...
else:
    print("An error occurred.")
```

#### Mark an item as completed

Moves an item from the 'inprogress' table to one or more 'completed' tables (e.g., 'done', 'failed', or even the 'todo' table of a subsequent task).

```python
from sqjobqueue import mark_item_as_completed

# Mark 'item1' as done
mark_item_as_completed(
    'my_db.db', 
    item='item1', 
    in_progress_table='test_queue_inprogress', 
    completed_tables='test_queue_done')

# Mark 'item2' as failed
mark_item_as_completed(
    'my_db.db', 
    item='item2', 
    in_progress_table='test_queue_inprogress', 
    completed_tables='test_queue_failed')

# Mark 'item3' as done and add to another task's todo list
mark_item_as_completed(
    'my_db.db', 
    item='item3', 
    in_progress_table='test_queue_inprogress', 
    completed_tables=['test_queue_done', 'another_task_todo'])
```

