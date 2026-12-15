
import os
import sqlite3
from datetime import date, timedelta
from flask import Flask, request, jsonify

import loans

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DB_PATH = os.getenv(
    "LIBRARY_DB",
    os.path.join(BASE_DIR, "reading_room.db")
)

API_KEY = os.getenv("API_KEY", "kalvi-dev-key")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db()

    schema_path = os.path.join(BASE_DIR, "database", "schema.sql")
    seed_path = os.path.join(BASE_DIR, "database", "seed.sql")

    with open(schema_path, "r", encoding="utf-8") as file:
        conn.executescript(file.read())

    columns = [
        row["name"]
        for row in conn.execute("PRAGMA table_info(loans)").fetchall()
    ]

    # Migrate an existing old loans table if necessary.
    if "borrowed_on" not in columns:
        conn.execute("PRAGMA foreign_keys = OFF")
        conn.execute("ALTER TABLE loans RENAME TO loans_old")

        conn.execute("""
            CREATE TABLE loans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                book_id INTEGER NOT NULL,
                member_id INTEGER NOT NULL,
                borrowed_on TEXT NOT NULL,
                due_on TEXT NOT NULL,
                returned_on TEXT,
                fine INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (book_id) REFERENCES books(id),
                FOREIGN KEY (member_id) REFERENCES members(id)
            )
        """)

        old_loans = conn.execute(
            "SELECT * FROM loans_old"
        ).fetchall()

        for old in old_loans:
            borrowed = old["loan_date"]
            due = str(
                date.fromisoformat(borrowed) + timedelta(days=14)
            )

            conn.execute("""
                INSERT INTO loans
                (id, book_id, member_id, borrowed_on,
                 due_on, returned_on, fine)
                VALUES (?, ?, ?, ?, ?, ?, 0)
            """, (
                old["id"],
                old["book_id"],
                old["member_id"],
                borrowed,
                due,
                old["return_date"]
            ))

        conn.execute("DROP TABLE loans_old")
        conn.commit()
        conn.execute("PRAGMA foreign_keys = ON")

    count = conn.execute(
        "SELECT COUNT(*) FROM books"
    ).fetchone()[0]

    if count == 0:
        with open(seed_path, "r", encoding="utf-8") as file:
            conn.executescript(file.read())

    conn.commit()
    conn.close()


def check_api_key():
    return request.headers.get("X-API-Key") == API_KEY


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"}), 200


@app.route("/books", methods=["GET"])
def get_books():
    conn = get_db()

    query = "SELECT * FROM books WHERE 1=1"
    params = []

    genre = request.args.get("genre")
    author = request.args.get("author")

    if genre:
        query += " AND genre = ?"
        params.append(genre)

    if author:
        query += " AND author LIKE ?"
        params.append(f"%{author}%")

    books = conn.execute(query, params).fetchall()
    conn.close()

    return jsonify([dict(book) for book in books]), 200


@app.route("/books/<int:book_id>", methods=["GET"])
def get_book(book_id):
    conn = get_db()

    book = conn.execute(
        "SELECT * FROM books WHERE id = ?",
        (book_id,)
    ).fetchone()

    conn.close()

    if book is None:
        return jsonify({"error": "Book not found"}), 404

    return jsonify(dict(book)), 200


@app.route("/books", methods=["POST"])
def add_book():
    if not check_api_key():
        return jsonify({"error": "Invalid or missing API key"}), 401

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Request body must be valid JSON"}), 400

    title = data.get("title")
    author = data.get("author")
    genre = data.get("genre")
    published_year = data.get("published_year")
    available_copies = data.get("available_copies", 1)

    if not isinstance(title, str) or not title.strip():
        return jsonify({"error": "Title is required"}), 400

    if not isinstance(author, str) or not author.strip():
        return jsonify({"error": "Author is required"}), 400

    if (
        not isinstance(available_copies, int)
        or isinstance(available_copies, bool)
        or available_copies < 0
    ):
        return jsonify({
            "error": "Available copies must be a non-negative integer"
        }), 400

    if published_year is not None and (
        not isinstance(published_year, int)
        or isinstance(published_year, bool)
    ):
        return jsonify({"error": "Published year must be an integer"}), 400

    conn = get_db()

    cursor = conn.execute("""
        INSERT INTO books
        (title, author, genre, published_year, available_copies)
        VALUES (?, ?, ?, ?, ?)
    """, (
        title.strip(), author.strip(), genre,
        published_year, available_copies
    ))

    conn.commit()
    book_id = cursor.lastrowid
    conn.close()

    return jsonify({
        "message": "Book added successfully",
        "id": book_id
    }), 201


@app.route("/books/<int:book_id>", methods=["PUT"])
def update_book(book_id):
    if not check_api_key():
        return jsonify({"error": "Invalid or missing API key"}), 401

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Request body must be valid JSON"}), 400

    conn = get_db()

    book = conn.execute(
        "SELECT * FROM books WHERE id = ?",
        (book_id,)
    ).fetchone()

    if book is None:
        conn.close()
        return jsonify({"error": "Book not found"}), 404

    title = data.get("title", book["title"])
    author = data.get("author", book["author"])
    genre = data.get("genre", book["genre"])
    published_year = data.get("published_year", book["published_year"])
    available_copies = data.get(
        "available_copies", book["available_copies"]
    )

    if not isinstance(title, str) or not title.strip():
        conn.close()
        return jsonify({"error": "Title is required"}), 400

    if not isinstance(author, str) or not author.strip():
        conn.close()
        return jsonify({"error": "Author is required"}), 400

    if (
        not isinstance(available_copies, int)
        or isinstance(available_copies, bool)
        or available_copies < 0
    ):
        conn.close()
        return jsonify({
            "error": "Available copies must be a non-negative integer"
        }), 400

    if published_year is not None and (
        not isinstance(published_year, int)
        or isinstance(published_year, bool)
    ):
        conn.close()
        return jsonify({"error": "Published year must be an integer"}), 400

    conn.execute("""
        UPDATE books
        SET title = ?, author = ?, genre = ?,
            published_year = ?, available_copies = ?
        WHERE id = ?
    """, (
        title.strip(), author.strip(), genre,
        published_year, available_copies, book_id
    ))

    conn.commit()
    conn.close()

    return jsonify({"message": "Book updated successfully"}), 200


@app.route("/books/<int:book_id>", methods=["DELETE"])
def delete_book(book_id):
    if not check_api_key():
        return jsonify({"error": "Invalid or missing API key"}), 401

    conn = get_db()

    book = conn.execute(
        "SELECT * FROM books WHERE id = ?", (book_id,)
    ).fetchone()

    if book is None:
        conn.close()
        return jsonify({"error": "Book not found"}), 404

    try:
        conn.execute("DELETE FROM books WHERE id = ?", (book_id,))
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({
            "error": "Cannot delete a book with existing loans"
        }), 409

    conn.close()
    return jsonify({"message": "Book deleted successfully"}), 200


# Borrow a book
@app.route("/loans", methods=["POST"])
def borrow_book():
    if not check_api_key():
        return jsonify({"error": "Invalid or missing API key"}), 401

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Request body must be valid JSON"}), 400

    book_id = data.get("book_id")
    member_id = data.get("member_id")
    borrowed_on = data.get("borrowed_on", date.today().isoformat())

    if (
        not isinstance(book_id, int) or isinstance(book_id, bool)
        or not isinstance(member_id, int) or isinstance(member_id, bool)
    ):
        return jsonify({"error": "Valid book_id and member_id are required"}), 400

    try:
        borrowed_on = date.fromisoformat(borrowed_on)
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid borrowed_on date"}), 400

    conn = get_db()

    member = conn.execute(
        "SELECT * FROM members WHERE id = ?", (member_id,)
    ).fetchone()

    if member is None:
        conn.close()
        return jsonify({"error": "Member not found"}), 404

    book = conn.execute(
        "SELECT * FROM books WHERE id = ?", (book_id,)
    ).fetchone()

    if book is None:
        conn.close()
        return jsonify({"error": "Book not found"}), 404

    active = conn.execute("""
        SELECT COUNT(*) FROM loans
        WHERE member_id = ? AND returned_on IS NULL
    """, (member_id,)).fetchone()[0]

    if not loans.can_borrow(active):
        conn.close()
        return jsonify({
            "error": "Member already has 3 books on loan"
        }), 409

    if book["available_copies"] <= 0:
        conn.close()
        return jsonify({"error": "No copies available"}), 409

    borrowed_text = borrowed_on.isoformat()
    due_on = loans.due_date(borrowed_text)

    cursor = conn.execute("""
        INSERT INTO loans
        (book_id, member_id, borrowed_on, due_on, returned_on, fine)
        VALUES (?, ?, ?, ?, NULL, 0)
    """, (book_id, member_id, borrowed_text, due_on))

    conn.execute("""
        UPDATE books
        SET available_copies = available_copies - 1
        WHERE id = ?
    """, (book_id,))

    conn.commit()
    loan_id = cursor.lastrowid
    conn.close()

    return jsonify({
        "id": loan_id,
        "book_id": book_id,
        "member_id": member_id,
        "borrowed_on": borrowed_text,
        "due_on": due_on,
        "returned_on": None,
        "fine": 0
    }), 201


# Return a borrowed book
@app.route("/loans/<int:loan_id>/return", methods=["POST"])
def return_book(loan_id):
    if not check_api_key():
        return jsonify({"error": "Invalid or missing API key"}), 401

    data = request.get_json(silent=True) or {}

    returned_on = data.get("returned_on", date.today().isoformat())

    try:
        returned_on = date.fromisoformat(returned_on).isoformat()
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid returned_on date"}), 400

    conn = get_db()

    loan = conn.execute(
        "SELECT * FROM loans WHERE id = ?", (loan_id,)
    ).fetchone()

    if loan is None:
        conn.close()
        return jsonify({"error": "Loan not found"}), 404

    if loan["returned_on"] is not None:
        conn.close()
        return jsonify({"error": "Loan already returned"}), 409

    fine = loans.calculate_fine(loan["due_on"], returned_on)

    conn.execute("""
        UPDATE loans
        SET returned_on = ?, fine = ?
        WHERE id = ?
    """, (returned_on, fine, loan_id))

    conn.execute("""
        UPDATE books
        SET available_copies = available_copies + 1
        WHERE id = ?
    """, (loan["book_id"],))

    conn.commit()
    conn.close()

    return jsonify({
        "loan_id": loan_id,
        "returned_on": returned_on,
        "fine": fine
    }), 200


# Member loan summary
@app.route("/members/<int:member_id>/summary", methods=["GET"])
def get_member_summary(member_id):
    today = request.args.get("today", date.today().isoformat())

    try:
        today = date.fromisoformat(today).isoformat()
    except (ValueError, TypeError):
        return jsonify({"error": "Invalid today date"}), 400

    conn = get_db()

    member = conn.execute(
        "SELECT * FROM members WHERE id = ?", (member_id,)
    ).fetchone()

    if member is None:
        conn.close()
        return jsonify({"error": "Member not found"}), 404

    rows = conn.execute(
        "SELECT * FROM loans WHERE member_id = ?", (member_id,)
    ).fetchall()

    summary = loans.member_summary(
        [dict(row) for row in rows], today
    )

    conn.close()

    return jsonify({
        "member_id": member_id,
        "name": member["name"],
        **summary
    }), 200


@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Resource not found"}), 404


@app.errorhandler(405)
def method_not_allowed(error):
    return jsonify({"error": "Method not allowed"}), 405


@app.errorhandler(500)
def internal_error(error):
    return jsonify({"error": "Internal server error"}), 500


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
