
# Kalvi Reading Room - Backend API

## Project Description
A Flask-based REST API for managing books in Kalvi Reading Room using SQLite database.

## Technologies Used
- Python 3.14
- Flask
- SQLite
- REST API

## Installation

Install Flask:

```bash
python -m pip install flask
```

## Run the Application

```bash
python app.py
```

Server URL:
http://127.0.0.1:5000

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /health | Check API status |
| GET | /books | Get all books |
| GET | /books?genre=Fiction | Filter books by genre |
| GET | /books?author=Paulo | Filter books by author |
| GET | /books/id | Get book by ID |
| POST | /books | Add a new book |
| PUT | /books/id | Update a book |
| DELETE | /books/id | Delete a book |

## Authentication

Write operations require the X-API-Key header.

Default development key: kalvi-secret-key

## Database

SQLite database with three tables:
- books
- members
- loans
