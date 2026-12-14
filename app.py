
import os
import sqlite3
from flask import Flask, request, jsonify

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Database configuration
DB_PATH = os.getenv(
    "LIBRARY_DB",
    os.path.join(BASE_DIR, "reading_room.db")
)

# API key
API_KEY = os.getenv("API_KEY", "kalvi-dev-key")


# Database connection
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# Initialize database
def init_db():
    conn = get_db()

    schema_path = os.path.join(BASE_DIR, "database", "schema.sql")
    seed_path = os.path.join(BASE_DIR, "database", "seed.sql")

    with open(schema_path, "r", encoding="utf-8") as file:
        conn.executescript(file.read())

    count = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]

    if count == 0:
        with open(seed_path, "r", encoding="utf-8") as file:
            conn.executescript(file.read())

    conn.commit()
    conn.close()


# API key protection
def check_api_key():
    return request.headers.get("X-API-Key") == API_KEY


# Health endpoint
@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"}), 200


# Get all books with optional filters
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


# Get one book by ID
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


# Add a new book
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

    cursor = conn.execute(
        """INSERT INTO books
        (title, author, genre, published_year, available_copies)
        VALUES (?, ?, ?, ?, ?)""",
        (
            title.strip(),
            author.strip(),
            genre,
            published_year,
            available_copies
        )
    )

    conn.commit()
    book_id = cursor.lastrowid
    conn.close()

    return jsonify({
        "message": "Book added successfully",
        "id": book_id
    }), 201


# Update a book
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
        "available_copies",
        book["available_copies"]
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

    conn.execute(
        """UPDATE books
        SET title = ?, author = ?, genre = ?,
            published_year = ?, available_copies = ?
        WHERE id = ?""",
        (
            title.strip(),
            author.strip(),
            genre,
            published_year,
            available_copies,
            book_id
        )
    )

    conn.commit()
    conn.close()

    return jsonify({"message": "Book updated successfully"}), 200


# Delete a book
@app.route("/books/<int:book_id>", methods=["DELETE"])
def delete_book(book_id):
    if not check_api_key():
        return jsonify({"error": "Invalid or missing API key"}), 401

    conn = get_db()

    book = conn.execute(
        "SELECT * FROM books WHERE id = ?",
        (book_id,)
    ).fetchone()

    if book is None:
        conn.close()
        return jsonify({"error": "Book not found"}), 404

    try:
        conn.execute(
            "DELETE FROM books WHERE id = ?",
            (book_id,)
        )
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({
            "error": "Cannot delete a book with existing loans"
        }), 409

    conn.close()

    return jsonify({"message": "Book deleted successfully"}), 200


# Error handlers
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
