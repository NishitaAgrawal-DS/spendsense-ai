
from backend.app.services.financial_tools import (
    get_summary_tool,
    get_category_spending_tool,
    get_monthly_spending_tool,
    get_top_transactions_tool,
    get_budget_tool,
    get_savings_recommendations_tool,
    get_anomaly_detection_tool,
    get_forecast_tool,
)


TOOL_REGISTRY = {
    "get_financial_summary": {
        "description": (
            "Retrieve the overall financial summary, including "
            "total transactions, debits, credits and net cash flow."
        ),
        "parameters": {},
        "function": get_summary_tool,
    },

    "get_category_spending": {
        "description": (
            "Retrieve spending grouped by financial category."
        ),
        "parameters": {},
        "function": get_category_spending_tool,
    },

    "get_monthly_spending": {
        "description": (
            "Retrieve historical monthly spending and cash-flow analysis."
        ),
        "parameters": {},
        "function": get_monthly_spending_tool,
    },

    "get_top_transactions": {
        "description": (
            "Retrieve the largest debit transactions. "
            "The limit must be between 1 and 100."
        ),
        "parameters": {
            "limit": {
                "type": "integer",
                "description": "Number of transactions to retrieve.",
                "required": False,
                "default": 10,
            }
        },
        "function": get_top_transactions_tool,
    },

    "get_budget_overview": {
        "description": (
            "Retrieve the budget overview for a specified year and month."
        ),
        "parameters": {
            "year": {
                "type": "integer",
                "description": "Four-digit year.",
                "required": True,
            },
            "month": {
                "type": "integer",
                "description": "Month number from 1 to 12.",
                "required": True,
            },
        },
        "function": get_budget_tool,
    },

    "get_savings_recommendations": {
        "description": (
            "Retrieve spending-based savings recommendations "
            "and their data-quality information."
        ),
        "parameters": {},
        "function": get_savings_recommendations_tool,
    },

    "get_anomaly_detection": {
        "description": (
            "Retrieve unusual transaction signals, including large "
            "transactions, duplicates and recurring payments. "
            "These are review signals, not confirmed fraud."
        ),
        "parameters": {
            "min_amount": {
                "type": "number",
                "description": "Optional minimum transaction amount.",
                "required": False,
                "default": None,
            }
        },
        "function": get_anomaly_detection_tool,
    },

    "get_spending_forecast": {
        "description": (
            "Retrieve historical spending forecasts. "
            "Supported forecast horizons are 1 or 3 months."
        ),
        "parameters": {
            "horizon": {
                "type": "integer",
                "description": "Forecast horizon: 1 or 3 months.",
                "required": False,
                "default": 3,
            }
        },
        "function": get_forecast_tool,
    },
}
