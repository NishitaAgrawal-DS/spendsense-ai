from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.models import Transaction, Budget
from backend.app.database import Base, engine
from backend.app.database import get_db

from backend.app.schemas.budget import BudgetCreate
from backend.app.services.budget_planner import (
    set_budget,
    get_budget_overview,
    delete_budget
)

from backend.app.services.analytics import (
    get_financial_summary,
    get_category_spending,
    get_monthly_analysis,
    get_transaction_history,
    get_top_debit_transactions
)
from backend.app.services.anomaly_detection import run_anomaly_detection
from backend.app.services.savings_recommendations import (
    generate_savings_recommendations
)
from backend.app.schemas.agent import AgentRequest, AgentResponse
from backend.app.services.agent_service import run_financial_agent
from datetime import date


app = FastAPI(
    title="SpendSense AI API",
    description="Financial analytics and spending intelligence platform",
    version="1.0.0"
)

Base.metadata.create_all(bind=engine)

@app.get("/")
def home():
    return {
        "message": "Welcome to SpendSense AI API",
        "status": "running"
    }


@app.get("/health")
def health_check(db: Session = Depends(get_db)):
    try:
        summary = get_financial_summary(db)

        return {
            "status": "healthy",
            "database": "connected",
            "total_transactions": summary["total_transactions"]
        }
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable"
        ) from exc


@app.get("/summary")
def financial_summary(db: Session = Depends(get_db)):
    return get_financial_summary(db)


@app.get("/categories")
def category_analysis(db: Session = Depends(get_db)):
    return get_category_spending(db)


@app.get("/monthly-spending")
def monthly_spending(db: Session = Depends(get_db)):
    return get_monthly_analysis(db)


@app.get("/top-transactions")
def top_transactions(
    limit: int = 10,
    db: Session = Depends(get_db)
):
    if limit < 1 or limit > 100:
        raise HTTPException(
            status_code=400,
            detail="Limit must be between 1 and 100"
        )

    return get_top_debit_transactions(db, limit=limit)


@app.get("/transactions")
def transaction_history(
    search: str | None = None,
    category: str | None = None,
    transaction_type: str = "all",
    start_date: date | None = None,
    end_date: date | None = None,
    page: int = 1,
    page_size: int = 20,
    db: Session = Depends(get_db)
):
    if page < 1:
        raise HTTPException(
            status_code=400,
            detail="Page must be at least 1"
        )

    if page_size < 1 or page_size > 100:
        raise HTTPException(
            status_code=400,
            detail="Page size must be between 1 and 100"
        )

    if transaction_type not in ("all", "debit", "credit"):
        raise HTTPException(
            status_code=400,
            detail="Transaction type must be all, debit or credit"
        )

    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=400,
            detail="Start date cannot be after end date"
        )

    try:
        return get_transaction_history(
            db=db,
            search=search,
            category=category,
            transaction_type=transaction_type,
            start_date=start_date,
            end_date=end_date,
            page=page,
            page_size=page_size
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        ) from exc


@app.get("/anomalies")
def anomaly_detection(
    min_amount: float | None = None,
    db: Session = Depends(get_db)
):
    if min_amount is not None and min_amount < 0:
        raise HTTPException(
            status_code=400,
            detail="Minimum anomaly amount cannot be negative"
        )

    try:
        return run_anomaly_detection(db, min_amount=min_amount)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        ) from exc

@app.post("/budgets")
def create_or_update_budget(
    budget: BudgetCreate,
    db: Session = Depends(get_db)
):
    try:
        return set_budget(
            db,
            category=budget.category,
            monthly_limit=budget.monthly_limit,
            year=budget.year,
            month=budget.month
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        ) from exc


@app.get("/budgets/{year}/{month}")
def budget_overview(
    year: int,
    month: int,
    db: Session = Depends(get_db)
):
    try:
        return get_budget_overview(db, year, month)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        ) from exc
        
@app.get("/savings-recommendations")
def savings_recommendations(
    db: Session = Depends(get_db)
):
    try:
        return generate_savings_recommendations(db)

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        ) from exc
        
@app.post("/agent/chat", response_model=AgentResponse)
def agent_chat(
    request: AgentRequest,
    db: Session = Depends(get_db),
):
    try:
        result = run_financial_agent(
            user_query=request.query,
            db=db,
        )
        return result

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Unable to process the financial question."
        ) from exc
        
@app.delete("/budgets/{year}/{month}/{category}")
def remove_budget(
    year: int,
    month: int,
    category: str,
    db: Session = Depends(get_db)
):
    try:
        return delete_budget(
            db=db,
            category=category,
            year=year,
            month=month
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        ) from exc
                
# These endpoints reuse your existing analytics functions. This avoids duplicating calculations in the API.