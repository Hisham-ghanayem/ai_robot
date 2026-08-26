import sqlite3
import uuid
from config import DB_PATH
import threading

_write_lock = threading.Lock()
VALID_TYPES = ["identity", "location", "work", "preference", "relationship", "activity"]
REPLACE_TYPES = {"identity", "location", "work", "preference"}


# ------------------------------------
# Create table (run once at startup)
# ------------------------------------
def create_table():
    with sqlite3.connect(DB_PATH, timeout=10) as db:
        cursor = db.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS memories (
                memory_id TEXT PRIMARY KEY,
                subject TEXT DEFAULT 'Hisham',
                type TEXT NOT NULL,
                key TEXT NOT NULL,
                value TEXT NOT NULL,
                confidence REAL DEFAULT 1.0,
                status TEXT DEFAULT 'active',
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
        """)
        db.commit()


# ------------------------------------
# CREATE
# ------------------------------------
def create_memory(subject, type, key, value, confidence=1.0):
    generated_id = str(uuid.uuid4())
    with sqlite3.connect(DB_PATH, timeout=10) as db:
        cursor = db.cursor()
        cursor.execute("""
            INSERT INTO memories (memory_id, subject, type, key, value, confidence, status)
            VALUES (?, ?, ?, ?, ?, ?, 'active')
        """, (generated_id, subject, type, key, value, confidence))
        db.commit()
        return generated_id


# ------------------------------------
# READ (All active)
# ------------------------------------
def get_all_memories():
    with sqlite3.connect(DB_PATH, timeout=10) as db:
        cursor = db.cursor()
        cursor.execute("SELECT * FROM memories WHERE status = 'active'")
        return cursor.fetchall()


# ------------------------------------
# READ (All including inactive)
# ------------------------------------
def get_all_memories_with_history():
    with sqlite3.connect(DB_PATH, timeout=10) as db:
        cursor = db.cursor()
        cursor.execute("SELECT * FROM memories ORDER BY created_at DESC")
        return cursor.fetchall()


# ------------------------------------
# READ (Single)
# ------------------------------------
def get_memory(memory_id):
    with sqlite3.connect(DB_PATH, timeout=10) as db:
        cursor = db.cursor()
        cursor.execute(
            "SELECT * FROM memories WHERE memory_id = ?",
            (memory_id,)
        )
        return cursor.fetchone()


# ------------------------------------
# READ (By subject and key — active only)
# ------------------------------------
def get_memory_by_subject_and_key(subject, key):
    with sqlite3.connect(DB_PATH) as db:
        cursor = db.cursor()
        cursor.execute(
            "SELECT * FROM memories WHERE subject = ? AND key = ? AND status = 'active'",
            (subject, key)
        )
        return cursor.fetchone()

# ------------------------------------
# READ (By subject, type and key — active only)
# ------------------------------------
def get_memory_by_subject_type_and_key(subject, type, key):
    with sqlite3.connect(DB_PATH, timeout=10) as db:
        cursor = db.cursor()
        cursor.execute(
            "SELECT * FROM memories WHERE subject = ? AND type = ? AND key = ? AND status = 'active'",
            (subject, type, key)
        )
        return cursor.fetchone()
# ------------------------------------
# READ (By subject — full history)
# ------------------------------------
def get_memories_by_subject(subject):
    with sqlite3.connect(DB_PATH, timeout=10) as db:
        cursor = db.cursor()
        cursor.execute(
            "SELECT * FROM memories WHERE subject = ? AND status = 'active'",
            (subject,)
        )
        return cursor.fetchall()


# ------------------------------------
# UPDATE
# ------------------------------------
def update_memory(memory_id, subject, type, key, value, confidence):
    with sqlite3.connect(DB_PATH, timeout=10) as db:
        cursor = db.cursor()
        cursor.execute("""
            UPDATE memories
            SET subject=?, type=?, key=?, value=?, confidence=?
            WHERE memory_id=?
        """, (subject, type, key, value, confidence, memory_id))
        db.commit()


# ------------------------------------
# SET INACTIVE (soft delete)
# ------------------------------------
def set_memory_inactive(memory_id):
    with sqlite3.connect(DB_PATH, timeout=10) as db:
        cursor = db.cursor()
        cursor.execute(
            "UPDATE memories SET status = 'inactive' WHERE memory_id = ?",
            (memory_id,)
        )
        db.commit()


# ------------------------------------
# DELETE (hard delete — use carefully)
# ------------------------------------
def delete_memory(memory_id):
    with sqlite3.connect(DB_PATH, timeout=10) as db:
        cursor = db.cursor()
        cursor.execute(
            "DELETE FROM memories WHERE memory_id = ?",
            (memory_id,)
        )
        db.commit()


# ------------------------------------
# SAVE FACT (smart write — the main doorway)
# ------------------------------------
APPEND_ONLY_TYPES = ["activity"]


def save_fact(subject, type, key, value, confidence=1.0):
    with _write_lock:

        if type not in VALID_TYPES:
            print(f"[save_fact] Invalid type '{type}'. Must be one of: {VALID_TYPES}")
            return None

        # Append-only types never retire anything — history coexists
        if type in APPEND_ONLY_TYPES:
            memory_id = create_memory(subject, type, key, value, confidence)
            print(f"[save_fact] Appended: {subject} | {type} | {key} = {value}")
            return memory_id

        # Replace types: retire the old row, insert the new one
        existing = get_memory_by_subject_type_and_key(subject, type, key)

        if existing:
            set_memory_inactive(existing[0])
            memory_id = create_memory(subject, type, key, value, confidence)
            print(f"[save_fact] Updated: {subject} | {type} | {key} = {value}")
        else:
            memory_id = create_memory(subject, type, key, value, confidence)
            print(f"[save_fact] Created: {subject} | {type} | {key} = {value}")

        return memory_id
# ------------------------------------
# Example Usage
# ------------------------------------
if __name__ == "__main__":
    create_table()

    save_fact("Hisham", "activity", "flight", "flew to Berlin", 1.0)
    save_fact("Hisham", "activity", "flight", "flew to Munich", 1.0)
    print(get_all_memories())  # both Berlin and Munich should show

    save_fact("Hisham", "location", "home", "Syria", 1.0)
    save_fact("Hisham", "location", "home", "Zürich", 1.0)
    print(get_all_memories())
    save_fact("Hisham", "activity", "travel", "Amsterdam")
    save_fact("Hisham", "activity", "travel", "Berlin")
    print(get_all_memories())  # both should be active
    # only Zürich active, Syria gone from active