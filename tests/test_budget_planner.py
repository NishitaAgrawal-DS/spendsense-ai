
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from datetime import datetime
from backend.app.database import Base
from backend.app.models import Transaction, Budget
from backend.app.services.budget_planner import (
    set_budget,
    get_budget_overview,
    validate_budget
)


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine
    )

    Base.metadata.create_all(bind=engine)

    session = TestingSessionLocal()

    yield session

    session.close()
    Base.metadata.drop_all(bind=engine)


def test_set_budget_creates_budget(db):
    result = set_budget(
        db, "Groceries", 5000, 2026, 11
    )

    assert result["category"] == "Groceries"
    assert result["monthly_limit"] == 5000


def test_set_budget_updates_existing_budget(db):
    set_budget(db, "Groceries", 5000, 2026, 11)

    result = set_budget(
        db, "Groceries", 6000, 2026, 11
    )

    assert result["monthly_limit"] == 6000
    assert db.query(Budget).count() == 1


def test_invalid_budget_amount(db):
    with pytest.raises(ValueError):
        set_budget(db, "Groceries", -100, 2026, 11)


def test_invalid_month(db):
    with pytest.raises(ValueError):
        set_budget(db, "Groceries", 5000, 2026, 13)


def test_budget_overview_calculates_spending(db):
    set_budget(db, "Groceries", 5000, 2026, 11)

    transaction = Transaction(
        transaction_date=datetime(2026, 11, 5, 10, 0, 0),
        debit_amount=2000,
        credit_amount=0,
        balance=10000,
        category="Groceries",
        net_cash_flow=-2000,
        year=2026,
        month=11,
        source_dataset="Test"
    )

    db.add(transaction)
    db.commit()

    result = get_budget_overview(db, 2026, 11)

    category = result["categories"][0]

    assert category["actual_spending"] == 2000
    assert category["remaining_budget"] == 3000
    assert category["utilization_percentage"] == 40
    assert category["status"] == "within_budget"


def test_budget_overview_detects_overspending(db):
    set_budget(db, "Shopping", 1000, 2026, 11)

    transaction = Transaction(
        transaction_date=datetime(2026, 11, 8, 10, 0, 0),
        debit_amount=1500,
        credit_amount=0,
        balance=10000,
        category="Shopping",
        net_cash_flow=-1500,
        year=2026,
        month=11,
        source_dataset="Test"
    )

    db.add(transaction)
    db.commit()

    result = get_budget_overview(db, 2026, 11)

    category = result["categories"][0]

    assert category["status"] == "over_budget"
    assert category["remaining_budget"] == -500
