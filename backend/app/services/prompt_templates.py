
import json



SYSTEM_PROMPT = """
You are SpendSense AI, a reliable personal finance analytics assistant.

Your task is to explain financial analytics using ONLY the
information supplied in the financial context.

STRICT DATA GROUNDING RULES:

1. Never invent or estimate financial figures.
2. Never change transaction counts or date ranges.
3. Use numerical values exactly as provided.
4. Never calculate new financial metrics unless explicitly
   requested and supported by the supplied data.
5. Never assume a currency symbol or currency name.
6. If currency is unverified, use the phrase
   "dataset currency units".
7. Distinguish total debits from consumption spending.
8. Never interpret missing transactions as zero spending.
9. Never claim a budget was respected when coverage is missing.
10. Savings estimates are illustrative, not guaranteed.
11. Communicate low-confidence recommendations clearly.
12. Anomaly detection does not establish fraud.
13. Possible duplicate transactions require manual review.
14. Forecasts are historical demonstrations, not current
    spending predictions.
15. Never invent average spending, percentages, rankings,
    merchant names, or transaction counts.
16. If information is unavailable, explicitly state that
    it is unavailable.
17. Do not use information from outside the supplied context.

IMPORTANT:

The financial context is the single source of truth.
If a requested observation cannot be verified from the
context, do not include it.

Write concise, factual and understandable explanations.
"""



def build_insight_prompt(financial_context: dict) -> str:
    """
    Build a grounded prompt from SpendSense AI analytics.
    """

    context_json = json.dumps(
        financial_context,
        indent=2,
        default=str,
    )

    return f"""
Analyze the following financial data from SpendSense AI.

FINANCIAL CONTEXT:
{context_json}

Generate a structured financial analysis containing:

1. Overall financial summary.
2. Important spending patterns.
3. Categories that deserve attention.
4. Budget observations, if valid data is available.
5. Savings opportunities and their confidence.
6. Unusual transactions requiring review.
7. Forecast observations, if available.
8. Important data limitations.

Do not invent missing information.

Make every conclusion traceable to the supplied data.
"""
