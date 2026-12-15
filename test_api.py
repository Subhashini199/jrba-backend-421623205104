

import os
import pytest

os.environ["LIBRARY_DB"] = "test_library.db"

import app as library_app
import loans

KEY = {"X-API-Key": "kalvi-dev-key"}


@pytest.fixture
def client():
    if os.path.exists(library_app.DB_PATH):
        os.remove(library_app.DB_PATH)

    library_app.init_db()
    return library_app.app.test_client()


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_due_date_is_14_days_later():
    assert loans.due_date("2026-12-06") == "2026-12-20"


def test_days_late():
    assert loans.days_late("2026-11-03", "2026-11-08") == 5


def test_no_late_days_when_returned_early():
    assert loans.days_late("2026-11-10", "2026-11-08") == 0


def test_fine_calculation():
    assert loans.calculate_fine("2026-11-03", "2026-11-08") == 10


def test_fine_is_zero_on_due_date():
    assert loans.calculate_fine("2026-11-03", "2026-11-03") == 0


def test_fine_maximum_is_100():
    assert loans.calculate_fine("2026-10-01", "2026-11-25") == 100


def test_can_borrow_with_two_active_loans():
    assert loans.can_borrow(2) is True


def test_cannot_borrow_with_three_active_loans():
    assert loans.can_borrow(3) is False


def test_is_overdue():
    assert loans.is_overdue("2026-11-24", None, "2026-12-06") is True


def test_not_overdue_on_due_date():
    assert loans.is_overdue("2026-12-06", None, "2026-12-06") is False


def test_member_summary():
    sample_loans = [
        {
            "due_on": "2026-11-24",
            "returned_on": None,
            "fine": 10
        }
    ]

    result = loans.member_summary(sample_loans, "2026-12-06")

    assert result == {
        "active_loans": 1,
        "overdue_loans": 1,
        "total_fine": 10
    }


# API TEST 1: Borrow a book successfully
def test_borrow_book_success(client):
    response = client.post(
        "/loans",
        json={
            "book_id": 9,
            "member_id": 5,
            "borrowed_on": "2026-12-06"
        },
        headers=KEY
    )

    assert response.status_code == 201
    assert response.get_json()["due_on"] == "2026-12-20"


# API TEST 2: Cannot borrow when no copies are available
def test_borrow_book_no_copies(client):
    conn = library_app.get_db()
    conn.execute(
        "UPDATE books SET available_copies = 0 WHERE id = 7"
    )
    conn.commit()
    conn.close()

    response = client.post(
        "/loans",
        json={
            "book_id": 7,
            "member_id": 4,
            "borrowed_on": "2026-12-06"
        },
        headers=KEY
    )

    assert response.status_code == 409
    assert response.get_json()["error"] == "No copies available"


# API TEST 3: Return a book and calculate fine
def test_return_book_success(client):
    borrow_response = client.post(
        "/loans",
        json={
            "book_id": 9,
            "member_id": 5,
            "borrowed_on": "2026-12-06"
        },
        headers=KEY
    )

    loan_id = borrow_response.get_json()["id"]

    response = client.post(
        f"/loans/{loan_id}/return",
        json={"returned_on": "2026-12-23"},
        headers=KEY
    )

    assert response.status_code == 200
    assert response.get_json()["fine"] == 6


# API TEST 4: Member cannot borrow more than three active books
def test_member_maximum_three_active_loans(client):
    for book_id in [3, 4]:
        response = client.post(
            "/loans",
            json={
                "book_id": book_id,
                "member_id": 1,
                "borrowed_on": "2026-12-06"
            },
            headers=KEY
        )
        assert response.status_code == 201

    response = client.post(
        "/loans",
        json={
            "book_id": 9,
            "member_id": 1,
            "borrowed_on": "2026-12-06"
        },
        headers=KEY
    )

    assert response.status_code == 409
    assert response.get_json()["error"] == (
        "Member already has 3 books on loan"
    )


# API TEST 5: Get member loan summary
def test_get_member_summary(client):
    response = client.get(
        "/members/2/summary?today=2026-12-06"
    )

    assert response.status_code == 200

    result = response.get_json()

    assert result["member_id"] == 2
    assert result["name"] == "Priya Devi"
    assert result["active_loans"] == 1
    assert result["overdue_loans"] == 1
