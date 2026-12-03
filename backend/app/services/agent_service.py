
import json

from backend.app.services.llm_service import generate_response
from backend.app.services.tool_registry import TOOL_REGISTRY
from backend.app.services.tool_executor import execute_tool

def select_tool(user_query: str) -> dict:
    """
    Ask the LLM to select the appropriate financial tool.
    """

    if not isinstance(user_query, str) or not user_query.strip():
        return {
            "status": "error",
            "error": "User query cannot be empty.",
        }

    available_tools = {}

    for name, tool in TOOL_REGISTRY.items():
        available_tools[name] = {
            "description": tool["description"],
            "parameters": tool["parameters"],
        }

    prompt = f"""
You are the tool-selection component of SpendSense AI.

Your task is to select the most appropriate financial tool
for the user's question.

Available tools:
{json.dumps(available_tools, indent=2)}

Rules:
1. Select only a tool from the available tools.
2. Never invent tool names or parameters.
3. Use only the parameters defined for the selected tool.
4. If required information is missing, return action "clarify".
5. If no tool is relevant, return action "no_tool".
6. Do not calculate financial results.
7. Return valid JSON only.
8. Do not include Markdown fences or explanations outside JSON.

Expected response format:

{{
    "action": "tool_call",
    "tool_name": "tool_name",
    "arguments": {{}}
}}

For clarification:

{{
    "action": "clarify",
    "message": "Ask the user for the missing information."
}}

For unsupported requests:

{{
    "action": "no_tool",
    "message": "Explain that the request is not supported."
}}

User question:
{user_query}
"""

    try:
        raw_response = generate_response(prompt)
        decision = json.loads(raw_response)

        if not isinstance(decision, dict):
            raise ValueError("LLM response must be a JSON object.")

        action = decision.get("action")

        if action == "tool_call":
            tool_name = decision.get("tool_name")
            arguments = decision.get("arguments")

        elif action in TOOL_REGISTRY:
            # Support Qwen returning the tool name as the action.
            tool_name = action
            arguments = decision.get("arguments", {})

        else:
            tool_name = None
            arguments = None

        if tool_name is not None:
            if tool_name not in TOOL_REGISTRY:
                raise ValueError("LLM selected an unknown tool.")

            if not isinstance(arguments, dict):
                raise ValueError("Tool arguments must be a dictionary.")

            return {
                "status": "success",
                "action": "tool_call",
                "tool_name": tool_name,
                "arguments": arguments,
            }

        if action == "clarify":
            message = decision.get("message")

            if not isinstance(message, str) or not message.strip():
                raise ValueError("Clarification message is missing.")

            return {
                "status": "success",
                "action": "clarify",
                "message": message,
            }

        if action == "no_tool":
            message = decision.get("message")

            if not isinstance(message, str) or not message.strip():
                raise ValueError("Unsupported-request message is missing.")

            return {
                "status": "success",
                "action": "no_tool",
                "message": message,
            }

        raise ValueError("Invalid action returned by the LLM.")

    except (json.JSONDecodeError, ValueError) as exc:
        return {
            "status": "error",
            "error": f"Invalid LLM tool-selection response: {exc}",
        }

    except RuntimeError as exc:
        return {
            "status": "error",
            "error": f"LLM service unavailable: {exc}",
        }

def run_agent_tool(user_query: str, db) -> dict:
    """
    Select and execute a financial tool based on user query.
    """

    decision = select_tool(user_query)

    if decision["status"] != "success":
        return decision

    action = decision["action"]

    if action != "tool_call":
        return decision

    result = execute_tool(
        tool_name=decision["tool_name"],
        arguments=decision["arguments"],
        db=db,
    )

    return {
        "status": result["status"],
        "user_query": user_query,
        "selected_tool": decision["tool_name"],
        "tool_result": result.get("result"),
        "error": result.get("error"),
    }
    


def generate_agent_response(
    user_query: str,
    tool_name: str,
    tool_result,
) -> str:
    """
    Generate reliable financial responses.

    All critical financial figures are formatted using Python.
    The LLM is not used to calculate or interpret financial results.
    """

    # 1. Financial summary
    if tool_name == "get_financial_summary":
        return (
            "Your overall financial summary:\n"
            f"- Total transactions: {tool_result['total_transactions']}\n"
            f"- Total debits: {tool_result['total_debits']:.2f} "
            "dataset currency units\n"
            f"- Total credits: {tool_result['total_credits']:.2f} "
            "dataset currency units\n"
            f"- Net cash flow: {tool_result['net_cash_flow']:.2f} "
            "dataset currency units\n\n"
            "Currency is unverified. Net cash flow represents "
            "the difference between recorded credits and debits."
        )

    # 2. Category spending
    if tool_name == "get_category_spending":
        categories = tool_result or []

        ranked = sorted(
            categories,
            key=lambda item: item.get("total_debit", 0),
            reverse=True,
        )

        if not ranked:
            return "No category spending data is available."

        highest = ranked[0]

        return (
        f"The highest overall debit category is "
        f"{highest['category']}, with total debits of "
        f"{highest['total_debit']:.2f} dataset currency units "
        f"across {highest['transaction_count']} transactions.\n\n"
        "This ranking includes all recorded categories, including "
        "investments and account transfers. Currency is unverified."
    )

    # 3. Top debit transactions
    if tool_name == "get_top_transactions":
        if not tool_result:
            return "No transaction records are available."

        lines = ["Largest transactions by debit amount:"]

        for index, transaction in enumerate(tool_result, start=1):
            lines.append(
                f"{index}. Transaction "
                f"{transaction['transaction_number']} | "
                f"Date: {transaction['date']} | "
                f"Description: {transaction['description']} | "
                f"Category: {transaction['category']} | "
                f"Debit: {transaction['debit_amount']:.2f} "
                "dataset currency units"
            )

        lines.append("\nCurrency is unverified.")

        return "\n".join(lines)

    # 4. Savings recommendations
    if tool_name == "get_savings_recommendations":
        recommendations = tool_result.get("recommendations", [])

        if not recommendations:
            return "No savings recommendations are available."

        lines = ["Potential monthly savings recommendations:"]

        for item in recommendations:
            lines.append(
                f"- {item['category']}: "
                f"{item['potential_monthly_savings']:.2f} "
                "dataset currency units per month."
            )

        data_quality = tool_result.get("data_quality") or {}

        lines.append(
            "\nEstimated total monthly savings: "
            f"{tool_result['estimated_monthly_savings']:.2f} "
            "dataset currency units."
        )

        lines.append(
            "\nThese are illustrative estimates based on a "
            "10% reduction scenario, not guaranteed savings."
        )

        lines.append(
            f"Confidence: {data_quality.get('confidence', 'unknown')}."
        )

        if data_quality.get("coverage_warning"):
            lines.append(
                "Data quality warning: transaction volume declined "
                f"by {data_quality.get('transaction_volume_decline_percentage')}%. "
                "Interpret these recommendations cautiously."
            )

        lines.append("Currency is unverified.")

        return "\n".join(lines)

    # 5. Monthly spending analysis
    if tool_name == "get_monthly_spending":
        monthly_records = tool_result or []

        if not monthly_records:
            return "No monthly spending records are available."

        # December 2022 is incomplete in this dataset.
        complete_records = [
            record
            for record in monthly_records
            if (record["year"], record["month"]) <= (2022, 11)
        ]

        if not complete_records:
            return "No complete monthly spending records are available."

        latest = max(
            complete_records,
            key=lambda item: (item["year"], item["month"]),
        )

        highest_debit_month = max(
            complete_records,
            key=lambda item: item["total_debits"],
        )

        lines = [
            "Monthly spending analysis:",
            f"- Complete months analyzed: {len(complete_records)}",
            f"- Latest complete month: {latest['month_label']}",
            f"- Debits in latest complete month: "
            f"{latest['total_debits']:.2f} dataset currency units",
            f"- Credits in latest complete month: "
            f"{latest['total_credits']:.2f} dataset currency units",
            f"- Net cash flow in latest complete month: "
            f"{latest['net_cash_flow']:.2f} dataset currency units",
            f"- Transactions in latest complete month: "
            f"{latest['transaction_count']}",
            "",
            "Highest monthly debit total in the analyzed period:",
            f"- Month: {highest_debit_month['month_label']}",
            f"- Total debits: "
            f"{highest_debit_month['total_debits']:.2f} "
            "dataset currency units",
            "",
            "December 2022 is excluded because its data is incomplete.",
            "Currency is unverified.",
            "Monthly debits include all recorded debit categories."
        ]

        return "\n".join(lines)

    # 6. Budget overview
    if tool_name == "get_budget_overview":
        if not isinstance(tool_result, dict):
            return "Budget information is unavailable."

        year = tool_result.get("year")
        month = tool_result.get("month")

        period = (
            f"{year}-{month:02d}"
            if isinstance(year, int) and isinstance(month, int)
            else "the requested period"
        )

        categories = tool_result.get("categories") or {}
        total_budget = tool_result.get("total_budget", 0)

        if (
            tool_result.get("status") == "no_budget_defined"
            or (total_budget <= 0 and not categories)
        ):
            return (
                f"No budget has been defined for {period}. "
                "There are no budget categories available for "
                "a budget utilization comparison."
            )

        lines = [
            f"Budget overview for {period}:",
            f"- Total budget: {total_budget:.2f} "
            "dataset currency units",
            f"- Total spending against budget: "
            f"{tool_result.get('total_spending', 0):.2f} "
            "dataset currency units",
            f"- Remaining budget: "
            f"{tool_result.get('remaining_budget', 0):.2f} "
            "dataset currency units",
        ]

        if isinstance(categories, dict):
            category_records = categories.items()
        else:
            category_records = [
                (item.get("category", "Unknown"), item)
                for item in categories
            ]

        for category_name, details in category_records:
            lines.append(
                f"- {category_name}: {details}"
            )

        lines.append("Currency is unverified.")

        return "\n".join(lines)

    # 7. Anomaly detection
    if tool_name == "get_anomaly_detection":
        if not isinstance(tool_result, dict):
            return "Anomaly detection results are unavailable."

        large = tool_result.get("large_transaction_anomalies") or []
        ml = tool_result.get("ml_anomalies") or []
        duplicates = tool_result.get("duplicate_transactions") or []
        recurring = tool_result.get("recurring_transactions") or []
        bursts = tool_result.get("repeated_payment_bursts") or []

        lines = [
            "Anomaly detection summary:",
            f"- Transactions analyzed: "
            f"{tool_result.get('total_transactions_analyzed', 0)}",
            f"- Large transaction anomalies: {len(large)}",
            f"- Machine-learning anomalies: {len(ml)}",
            f"- Potential duplicate transactions: {len(duplicates)}",
            f"- Recurring transaction patterns: {len(recurring)}",
            f"- Repeated payment bursts: {len(bursts)}",
            "",
            "These results are review signals, not confirmed fraud.",
            "Potential duplicates and unusual payment patterns "
            "require manual verification."
        ]

        warning = tool_result.get("data_warning")

        if warning:
            lines.append(f"\nData warning: {warning}")

        return "\n".join(lines)

    # 8. Spending forecast
    if tool_name == "get_spending_forecast":
        if not isinstance(tool_result, dict):
            return "Forecast results are unavailable."

        forecasts = tool_result.get("forecast") or []

        if not forecasts:
            return "No forecast predictions are available."

        lines = [
            "Historical spending forecast:",
            f"- Model: {tool_result.get('model', 'Not specified')}",
            f"- Historical data ends: "
            f"{tool_result.get('historical_data_end', 'Unknown')}",
            f"- Recent 3-month average: "
            f"{tool_result.get('recent_3_month_average', 0):.2f} "
            "dataset currency units",
            f"- Recent 6-month average: "
            f"{tool_result.get('recent_6_month_average', 0):.2f} "
            "dataset currency units",
            "",
            "Monthly predictions:"
        ]

        for item in forecasts:
            lines.append(
                f"- {item['date']}: "
                f"{item['random_forest_prediction']:.2f} "
                "dataset currency units "
                f"(recent 3-month average for comparison: "
                f"{item['recent_3_month_average']:.2f})"
            )

        lines.extend([
            "",
            f"Total predicted spending: "
            f"{tool_result['total_predicted_spending']:.2f} "
            "dataset currency units",
            "",
            "These are historical demonstration forecasts, "
            "not current spending predictions.",
            "Currency is unverified."
        ])

        warning = tool_result.get("data_warning")

        if warning:
            lines.append(f"Data warning: {warning}")

        return "\n".join(lines)

    # Unknown tool: do not let the LLM invent an explanation.
    return (
        f"No deterministic response formatter is configured "
        f"for tool: {tool_name}."
    )


def get_contextual_response(user_query: str):
    """
    Answer known questions using verified project context.
    Returns None when no predefined response applies.
    """

    query = user_query.lower()

    # Currency information
    if "currency" in query:
       return (
        "The transaction dataset's currency is unverified. "
        "All financial amounts are expressed in dataset currency "
        "units. A specific currency or symbol cannot be assumed."
    )
    # Historical forecast limitations
    if (
        ("forecast" in query or "prediction" in query)
        and any(word in query for word in [
            "current", "today", "latest", "real-time", "up to date"
        ])
    ):
        return (
            "No. The available forecasts are historical demonstrations "
            "based on transaction data ending November 30, 2022. "
            "They are not current spending predictions."
        )

    # Anomaly and fraud limitations
    if (
        ("anomal" in query or "unusual transaction" in query)
        and any(word in query for word in [
            "fraud", "confirm", "confirmed", "proof"
        ])
    ):
        return (
            "No. Detected anomalies are review signals, not confirmed "
            "fraud. Unusual transactions and potential duplicates "
            "require manual verification."
        )

    return None


def run_financial_agent(user_query: str, db) -> dict:
    """
    Complete agent workflow:
    1. Answer known contextual questions safely.
    2. Select and execute financial tools when required.
    3. Generate deterministic financial responses.
    """

    contextual_response = get_contextual_response(user_query)

    if contextual_response is not None:
        return {
            "status": "success",
            "user_query": user_query,
            "selected_tool": None,
            "tool_result": None,
            "response": contextual_response,
            "error": None,
        }

    tool_execution = run_agent_tool(user_query, db)

    if tool_execution["status"] != "success":
        return tool_execution

    # Handle clarification requests separately.
    if tool_execution.get("action") == "clarify":
        return {
            "status": "clarification_required",
            "user_query": user_query,
            "selected_tool": None,
            "tool_result": None,
            "response": tool_execution.get("message"),
            "error": None,
        }

    # Handle unsupported requests separately.
    if tool_execution.get("action") == "no_tool":
        return {
            "status": "unsupported",
            "user_query": user_query,
            "selected_tool": None,
            "tool_result": None,
            "response": tool_execution.get("message"),
            "error": None,
        }

    tool_result = tool_execution.get("tool_result")

    if tool_result is None:
        return {
            "status": "error",
            "user_query": user_query,
            "selected_tool": tool_execution.get("selected_tool"),
            "tool_result": None,
            "response": None,
            "error": "The financial tool returned no result.",
        }

    try:
        response = generate_agent_response(
            user_query=user_query,
            tool_name=tool_execution["selected_tool"],
            tool_result=tool_result,
        )

        return {
            "status": "success",
            "user_query": user_query,
            "selected_tool": tool_execution["selected_tool"],
            "tool_result": tool_result,
            "response": response,
            "error": None,
        }

    except RuntimeError as exc:
        return {
            "status": "error",
            "user_query": user_query,
            "selected_tool": tool_execution["selected_tool"],
            "tool_result": tool_result,
            "response": None,
            "error": str(exc),
        }
