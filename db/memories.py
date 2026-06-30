import sqlite3
import uuid
from config import DB_PATH

VALID_TYPES = ["identity", "location", "work", "preference", "relationship", "activity"]


# ------------------------------------
# Create table (run once at startup)
# ------------------------------------
def create_table():
    with sqlite3.connect(DB_PATH) as db:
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
    with sqlite3.connect(DB_PATH) as db:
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
    with sqlite3.connect(DB_PATH) as db:
        cursor = db.cursor()
        cursor.execute("SELECT * FROM memories WHERE status = 'active'")
        return cursor.fetchall()


# ------------------------------------
# READ (All including inactive)
# ------------------------------------
def get_all_memories_with_history():
    with sqlite3.connect(DB_PATH) as db:
        cursor = db.cursor()
        cursor.execute("SELECT * FROM memories ORDER BY created_at DESC")
        return cursor.fetchall()


# ------------------------------------
# READ (Single)
# ------------------------------------
def get_memory(memory_id):
    with sqlite3.connect(DB_PATH) as db:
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
# READ (By subject — full history)
# ------------------------------------
def get_memories_by_subject(subject):
    with sqlite3.connect(DB_PATH) as db:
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
    with sqlite3.connect(DB_PATH) as db:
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
    with sqlite3.connect(DB_PATH) as db:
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
    with sqlite3.connect(DB_PATH) as db:
        cursor = db.cursor()
        cursor.execute(
            "DELETE FROM memories WHERE memory_id = ?",
            (memory_id,)
        )
        db.commit()


# ------------------------------------
# SAVE FACT (smart write — the main doorway)
# ------------------------------------
def save_fact(subject, type, key, value, confidence=1.0):

    # Validate type
    if type not in VALID_TYPES:
        print(f"[save_fact] Invalid type '{type}'. Must be one of: {VALID_TYPES}")
        return None

    # Check if active fact already exists for this subject + key
    existing = get_memory_by_subject_and_key(subject, key)

    if existing:
        # Mark old fact as inactive (preserve history)
        set_memory_inactive(existing[0])
        # Create new active fact
        memory_id = create_memory(subject, type, key, value, confidence)
        print(f"[save_fact] Updated: {subject} | {key} = {value}")
    else:
        # No existing fact — create fresh
        memory_id = create_memory(subject, type, key, value, confidence)
        print(f"[save_fact] Created: {subject} | {key} = {value}")

    return memory_id


# ------------------------------------
# Example Usage
# ------------------------------------
if __name__ == "__main__":
    create_table()

    # Test 1: save a new fact
    print("\n--- Test 1: Save new fact ---")
    save_fact("Hisham", "preference", "phone", "iPhone", 1.0)
    print(get_all_memories())

    # Test 2: update same fact (simulates buying Samsung)
    print("\n--- Test 2: Update existing fact ---")
    save_fact("Hisham", "preference", "phone", "Samsung", 1.0)
    print(get_all_memories())

    # Test 3: check history (should show both iPhone and Samsung)
    print("\n--- Test 3: Full history ---")
    print(get_all_memories_with_history())

    # Test 4: save a fact about someone else
    print("\n--- Test 4: Fact about Khalid ---")
    save_fact("Khalid", "work", "employer", "IMI Media Abu Dhabi", 1.0)
    print(get_memories_by_subject("Khalid"))

    # Test 5: invalid type
    print("\n--- Test 5: Invalid type ---")
    save_fact("Hisham", "hobby", "game", "Age of Empires 4", 1.0)