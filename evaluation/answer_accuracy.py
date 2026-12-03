
from pathlib import Path
import json

from backend.app.database import SessionLocal
from backend.app.services.agent_service import run_financial_agent


EVALUATION_CASES = [
    {
        "id": "ACC001",
        "question": "Which category has the highest spending?",
        "expected_tool": "get_category_spending",
        "expected_facts": {
            "category": "Investment",
            "total_debit": 128614.88,
            "transaction_count": 151,
        },
    },
    {
        "id": "ACC002",
        "question": "Show my monthly spending analysis.",
        "expected_tool": "get_monthly_spending",
        "expected_facts": {
            "month_label": "2022-11",
            "total_debits": 324.62,
            "transaction_count": 27,
        },
    },
    {
        "id": "ACC003",
        "question": "Show my budget for November 2022.",
        "expected_tool": "get_budget_overview",
        "expected_facts": {
            "year": 2022,
            "month": 11,
            "total_budget": 0.0,
            "categories": [],
        },
    },
    {
        "id": "ACC004",
        "question": "Forecast my spending for the next three months.",
        "expected_tool": "get_spending_forecast",
        "expected_facts": {
            "historical_data_end": "2022-11-30",
            "total_predicted_spending": 14591.42,
        },
    },
    {
        "id": "ACC005",
        "question": "How can I save more money?",
        "expected_tool": "get_savings_recommendations",
        "expected_facts": {
            "estimated_monthly_savings": 18.41,
        },
    },
]



def check_expected_facts(actual, expected):
    """Recursively compare expected facts with actual results."""

    if isinstance(expected, dict):
        if isinstance(actual, list):
            return any(
                check_expected_facts(item, expected)
                for item in actual
            )

        if not isinstance(actual, dict):
            return False

        return all(
            key in actual and check_expected_facts(actual[key], value)
            for key, value in expected.items()
        )

    if isinstance(expected, list):
        return actual == expected

    if isinstance(expected, (int, float)) and not isinstance(expected, bool):
        return (
            isinstance(actual, (int, float))
            and abs(actual - expected) < 0.01
        )

    return actual == expected


def evaluate_answer_accuracy():
    db = SessionLocal()
    results = []

    try:
        for case in EVALUATION_CASES:
            try:
                result = run_financial_agent(case["question"], db)

                actual_tool = result.get("selected_tool")
                tool_correct = actual_tool == case["expected_tool"]

                tool_result = result.get("tool_result")
                facts_correct = (
                    tool_result is not None
                    and check_expected_facts(
                        tool_result,
                        case["expected_facts"],
                    )
                )

                response = result.get("response") or ""

                response_correct = bool(response.strip())

                passed = (
                    result.get("status") == "success"
                    and tool_correct
                    and facts_correct
                    and response_correct
                )

                results.append({
                    "id": case["id"],
                    "question": case["question"],
                    "status": "PASS" if passed else "FAIL",
                    "expected_tool": case["expected_tool"],
                    "actual_tool": actual_tool,
                    "tool_correct": tool_correct,
                    "facts_correct": facts_correct,
                    "response_present": response_correct,
                    "error": result.get("error"),
                })

            except Exception as exc:
                results.append({
                    "id": case["id"],
                    "question": case["question"],
                    "status": "ERROR",
                    "error": str(exc),
                })

    finally:
        db.close()

    total = len(results)
    passed = sum(item["status"] == "PASS" for item in results)

    accuracy = (passed / total * 100) if total else 0

    report = {
        "total_tests": total,
        "passed": passed,
        "failed": total - passed,
        "financial_answer_accuracy": round(accuracy, 2),
        "results": results,
    }

    report_path = (
        Path(__file__).parent / "answer_accuracy_results.json"
    )

    with open(report_path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print("\nFINANCIAL ANSWER ACCURACY EVALUATION")
    print("-" * 45)

    for item in results:
        print(f'{item["id"]}: {item["status"]}')

        if item["status"] != "PASS":
            print(f'  Expected tool: {item.get("expected_tool")}')
            print(f'  Actual tool: {item.get("actual_tool")}')
            print(f'  Error: {item.get("error")}')

    print("-" * 45)
    print(f"Total tests: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {total - passed}")
    print(f"Financial answer accuracy: {accuracy:.2f}%")
    print(f"Report saved to: {report_path}")
    return report

if __name__ == "__main__":
    evaluate_answer_accuracy()
