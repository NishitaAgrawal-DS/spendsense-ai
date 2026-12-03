
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from datetime import datetime

from backend.app.database import Base
from backend.app.models import Transaction
from backend.app.services.savings_recommendations import (
    get_category_monthly_spending,
    get_complete_months,
    generate_savings_recommendations,
)


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )

    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()

    yield session

    session.close()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def add_transaction(db, date, amount, category):
    transaction = Transaction(
        transaction_date=date,
        debit_amount=amount,
        credit_amount=0,
        balance=10000,
        category=category,
        net_cash_flow=-amount,
        year=date.year,
        month=date.month,
        source_dataset="Test",
    )
    db.add(transaction)
    db.commit()


def test_category_monthly_spending(db):
    add_transaction(db, datetime(2022, 6, 10), 100, "Groceries")
    add_transaction(db, datetime(2022, 6, 15), 50, "Groceries")

    spending, latest_date = get_category_monthly_spending(db)

    assert spending[(2022, 6, "Groceries")] == 150
    assert latest_date == datetime(2022, 6, 15)


def test_excluded_categories_are_not_counted(db):
    add_transaction(db, datetime(2022, 6, 10), 100, "Groceries")
    add_transaction(db, datetime(2022, 6, 15), 5000, "Investment")
    add_transaction(db, datetime(2022, 6, 20), 3000, "Account Transfer")

    spending, _ = get_category_monthly_spending(db)

    assert spending[(2022, 6, "Groceries")] == 100
    assert (2022, 6, "Investment") not in spending
    assert (2022, 6, "Account Transfer") not in spending


def test_complete_months_excludes_incomplete_latest_month():
    latest_date = datetime(2022, 12, 7)

    months = get_complete_months(latest_date)

    assert months == [
        (2022, 6),
        (2022, 7),
        (2022, 8),
        (2022, 9),
        (2022, 10),
        (2022, 11),
    ]


def test_savings_recommendations_with_insufficient_data(db):
    result = generate_savings_recommendations(db)

    assert result["status"] == "insufficient_data"


def test_savings_recommendations_detect_increased_spending(db):
    monthly_data = [
        (2022, 6, 100),
        (2022, 7, 100),
        (2022, 8, 100),
        (2022, 9, 200),
        (2022, 10, 200),
        (2022, 11, 200),
    ]

    for year, month, amount in monthly_data:
        add_transaction(
            db,
            datetime(year, month, 15),
            amount,
            "Groceries",
        )

    result = generate_savings_recommendations(
    db,
    coverage_end=datetime(2022, 11, 30),
)

    print("\nAnalysis period:", result.get("analysis_period"))
    print("\nRecommendations:", result.get("recommendations"))

    assert result["status"] == "success"
    assert result["analysis_period"]["previous_three_months"] == [
        (2022, 6),
        (2022, 7),
        (2022, 8),
    ]
    assert result["analysis_period"]["recent_three_months"] == [
        (2022, 9),
        (2022, 10),
        (2022, 11),
    ]

    groceries = [
        item
        for item in result["recommendations"]
        if item["category"] == "Groceries"
    ]

    assert len(groceries) == 1
    assert groceries[0]["recommendation_type"] == "increased_spending"
    assert groceries[0]["increase_percentage"] == 100
    assert groceries[0]["potential_monthly_savings"] == 20
    assert groceries[0]["confidence"] == "normal"

def test_savings_recommendations_include_data_quality(db):
    for month in range(6, 12):
        for day in range(1, 5):
            add_transaction(
                db,
                datetime(2022, month, day),
                100,
                "Groceries",
            )

    result = generate_savings_recommendations(
    db,
    coverage_end=datetime(2022, 11, 30),
)
    assert result["status"] == "success"
    assert result["analysis_period"]["previous_three_months"] == [
        (2022, 6),
        (2022, 7),
        (2022, 8),
    ]
    assert result["analysis_period"]["recent_three_months"] == [
        (2022, 9),
        (2022, 10),
        (2022, 11),
    ]
    assert "data_quality" in result
    assert result["data_quality"]["confidence"] == "normal"
    assert result["data_quality"]["coverage_warning"] is False
