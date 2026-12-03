
import json

from backend.app.services.llm_service import generate_response
from backend.app.services.prompt_templates import SYSTEM_PROMPT
from backend.app.schemas.insights import FinancialInsightCommentary


def build_verified_observations(financial_context: dict) -> dict:
    """
    Generate factual observations directly from Python.
    These observations are authoritative and do not depend
    on LLM-generated commentary.
    """

    observations = {
        "spending_patterns": [],
        "budget_observations": [],
        "savings_explanations": [],
        "anomaly_explanations": [],
        "forecast_explanations": [],
        "data_limitations": [],
    }

    # 1. Category spending patterns
    categories = financial_context.get("category_spending") or []

    excluded_categories = {
        "account transfer",
        "investment",
        "savings",
        "income",
        "supplementary income",
    }

    consumption_categories = [
        item
        for item in categories
        if item.get("category", "").strip().lower()
        not in excluded_categories
        and float(item.get("total_debit") or 0) > 0
    ]

    if consumption_categories:
        highest = max(
            consumption_categories,
            key=lambda item: float(item.get("total_debit") or 0),
        )

        observations["spending_patterns"].append(
            f"{highest['category']} has the highest recorded "
            "all-time debit total among the included consumption "
            "categories across the available dataset."
        )

        most_frequent = max(
            consumption_categories,
            key=lambda item: int(item.get("transaction_count") or 0),
        )

        observations["spending_patterns"].append(
            f"{most_frequent['category']} has the highest "
            "all-time transaction count among the included consumption "
            "categories across the available dataset."
        )

    # 2. Budget observations
    budget = financial_context.get("budget_overview") or {}
    budget_status = budget.get("status")

    period = financial_context.get("requested_period") or {}
    year = period.get("year")
    month = period.get("month")

    if budget_status == "no_budget_defined":
        observations["budget_observations"].append(
            f"No budget has been defined for {year}-{month:02d}."
            if year and month
            else "No budget has been defined for the requested period."
        )

    elif budget_status == "outside_dataset_coverage":
        observations["budget_observations"].append(
            "Complete transaction coverage is unavailable "
            "for the requested budget period."
        )

    # 3. Savings observations
    savings = financial_context.get("savings_recommendations") or {}

    if savings.get("status") == "success":
        count = savings.get("recommendation_count", 0)

        observations["savings_explanations"].append(
            f"{count} savings recommendations were generated."
        )

        quality = savings.get("data_quality") or {}

        if quality.get("confidence") == "low":
            observations["savings_explanations"].append(
        "Savings recommendations have low confidence "
        "because recent transaction coverage has declined."
        )

        if savings.get("disclaimer"):
            observations["savings_explanations"].append(
                savings["disclaimer"]
            )

    # 4. Anomaly observations
    anomaly = financial_context.get("anomaly_analysis") or {}

    if anomaly:
        observations["anomaly_explanations"].append(
            "Detected anomalies are review signals, not confirmed fraud."
        )

        observations["anomaly_explanations"].append(
            "Possible duplicate transactions require manual verification."
        )

    # 5. Forecast observations
    forecast = financial_context.get("forecast") or {}

    if forecast:
        warning = forecast.get("data_warning")

        if warning:
            observations["forecast_explanations"].append(warning)

    # 6. Data limitations
    observations["data_limitations"].extend(
        financial_context.get("data_warnings") or []
    )

    return observations


def generate_financial_insights(financial_context: dict) -> dict:
    """
    Generate AI commentary while keeping verified financial
    observations separate and authoritative.
    """

    verified_observations = build_verified_observations(
        financial_context
    )

    anomaly_data = financial_context.get("anomaly_analysis") or {}

    anomaly_summary = {
        "total_transactions_analyzed": anomaly_data.get(
            "total_transactions_analyzed", 0
        ),
        "large_transaction_count": len(
            anomaly_data.get("large_transaction_anomalies") or []
        ),
        "ml_anomaly_count": len(
            anomaly_data.get("ml_anomalies") or []
        ),
        "duplicate_count": len(
            anomaly_data.get("duplicate_transactions") or []
        ),
        "recurring_transaction_count": len(
            anomaly_data.get("recurring_transactions") or []
        ),
        "payment_burst_count": len(
            anomaly_data.get("repeated_payment_bursts") or []
        ),
        "data_warning": anomaly_data.get("data_warning"),
    }

    llm_context = {
        "dataset_coverage": financial_context.get("dataset_coverage"),
        "consumption_spending": financial_context.get(
            "consumption_spending"
        ),
        "category_spending": financial_context.get("category_spending"),
        "savings_recommendations": financial_context.get(
            "savings_recommendations"
        ),
        "anomaly_analysis": anomaly_summary,
        "forecast": financial_context.get("forecast"),
        "budget_overview": financial_context.get("budget_overview"),
        "data_warnings": financial_context.get("data_warnings", []),
    }

    prompt = f"""
{SYSTEM_PROMPT}

Explain the supplied financial analysis.

Use only the supplied information.
Do not invent facts, figures, dates, merchants, or trends.
Do not calculate financial metrics.
Do not claim anomalies are fraud.
Do not claim historical forecasts are current predictions.
Do not invent observations when evidence is insufficient.

Return valid JSON with these exact fields:

{{
    "summary": "Brief explanation",
    "spending_patterns": [],
    "budget_observations": [],
    "savings_explanations": [],
    "anomaly_explanations": [],
    "forecast_explanations": [],
    "data_limitations": []
}}

Each list item must be a plain string.
Return JSON only, without Markdown fences.

Financial context:
{json.dumps(llm_context, indent=2, default=str)}
"""

    try:
        raw_response = generate_response(prompt)
        parsed_response = json.loads(raw_response)

        validated_response = (
            FinancialInsightCommentary.model_validate(parsed_response)
        )

        llm_commentary = validated_response.model_dump()

        # Generate the summary using verified dataset information.
        period = financial_context.get("requested_period") or {}
        coverage = financial_context.get("dataset_coverage") or {}

        year = period.get("year")
        month = period.get("month")

        period_label = (
            f"{year}-{month:02d}"
            if year and month
            else "the requested period"
        )

        llm_commentary["summary"] = (
            f"Financial analysis for {period_label}. "
            f"The dataset covers {coverage.get('start_date')} "
            f"to {coverage.get('end_date')}. "
            "Category spending, budget status, savings recommendations, "
            "anomaly signals, and historical forecasts are presented "
            "in the verified observations and financial facts."
        )

        # Python-generated observations are authoritative.
        # LLM-generated observation lists are not used because
        # they may duplicate or contradict verified financial facts.
        for section, verified_items in verified_observations.items():
            llm_commentary[section] = verified_items

        return {
            "status": "success",
            "model": "qwen2.5:3b",
            "commentary": llm_commentary,
            "verified_observations": verified_observations,
            "financial_facts": financial_context,
            "data_warnings": financial_context.get("data_warnings", []),
        }

    except (json.JSONDecodeError, ValueError) as exc:
        return {
            "status": "invalid_llm_response",
            "model": "qwen2.5:3b",
            "commentary": None,
            "verified_observations": verified_observations,
            "financial_facts": financial_context,
            "data_warnings": financial_context.get("data_warnings", []),
            "error": str(exc),
        }

    except RuntimeError as exc:
        return {
            "status": "llm_unavailable",
            "model": "qwen2.5:3b",
            "commentary": None,
            "verified_observations": verified_observations,
            "financial_facts": financial_context,
            "data_warnings": financial_context.get("data_warnings", []),
            "error": str(exc),
        }
