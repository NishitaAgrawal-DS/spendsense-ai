
from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    DateTime,
    Index
)

from backend.app.database import Base
from datetime import datetime

class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)

    transaction_number = Column(String, nullable=True, index=True)
    transaction_date = Column(DateTime, nullable=False, index=True)

    transaction_type = Column(String, nullable=True)
    description = Column(String, nullable=True)

    debit_amount = Column(Float, nullable=False, default=0)
    credit_amount = Column(Float, nullable=False, default=0)
    balance = Column(Float, nullable=True)

    category = Column(String, nullable=True, index=True)
    location_city = Column(String, nullable=True)
    location_country = Column(String, nullable=True)

    net_cash_flow = Column(Float, nullable=False, default=0)

    year = Column(Integer, nullable=True, index=True)
    month = Column(Integer, nullable=True)

    source_dataset = Column(String, nullable=False, default="MoneyData")


Index(
    "idx_transaction_year_month",
    Transaction.year,
    Transaction.month
)

class Budget(Base):
    __tablename__ = "budgets"

    id = Column(Integer, primary_key=True, index=True)

    category = Column(String, nullable=False, index=True)
    monthly_limit = Column(Float, nullable=False)

    year = Column(Integer, nullable=False)
    month = Column(Integer, nullable=False)

    created_at = Column(
        DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    __table_args__ = (
        Index(
            "idx_budget_year_month_category",
            "year",
            "month",
            "category",
            unique=True
        ),
    )