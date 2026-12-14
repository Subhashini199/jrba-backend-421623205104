
import sqlite3

connection = sqlite3.connect(":memory:")
connection.execute("PRAGMA foreign_keys = ON")

with open("database/schema.sql", "r") as file:
    connection.executescript(file.read())

with open("database/seed.sql", "r") as file:
    connection.executescript(file.read())

print("Database schema created successfully!")
print("Sample data inserted successfully!")

for table in ["books", "members", "loans"]:
    result = connection.execute(
        f"SELECT COUNT(*) FROM {table}"
    ).fetchone()
    print(f"{table}: {result[0]} records")

connection.close()
