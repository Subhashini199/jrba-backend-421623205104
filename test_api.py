
import os
import pytest

os.environ["LIBRARY_DB"] = "test_library.db"

import app as library_app
import loans

KEY = {"X-API-Key": "kalvi-dev-key"}


@pytest.fixture
def client():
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

