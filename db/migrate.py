import sqlite3
from config import DB_PATH

with sqlite3.connect(DB_PATH) as db:
    db.execute("ALTER TABLE memories ADD COLUMN status TEXT DEFAULT 'active'")
    db.commit()
    print("Done")