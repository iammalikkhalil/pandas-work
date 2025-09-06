import sqlite3

db_file = "jariya.db"
conn = sqlite3.connect(db_file)
cur = conn.cursor()

# Get schema of all tables
cur.execute("SELECT sql FROM sqlite_master WHERE type='table'")
for row in cur.fetchall():
    print(row[0])

conn.close()
