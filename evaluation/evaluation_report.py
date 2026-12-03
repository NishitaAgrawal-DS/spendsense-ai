
import json
from pathlib import Path

from evaluation.evaluator import evaluate_tool_selection
from evaluation.answer_accuracy import evaluate_answer_accuracy
from evaluation.trust_checks import evaluate_trust_checks


OUTPUT_DIR = Path(__file__).parent


def save_json(filename, data):
    with open(OUTPUT_DIR / filename, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)


def main():
    print("\nRUNNING SPENDSENSE AI EVALUATION")
    print("=" * 50)

    # 1. Tool selection evaluation
    tool_report_path = OUTPUT_DIR / "evaluation_results.json"

    if not tool_report_path.exists():
        evaluate_tool_selection()

    with open(tool_report_path, "r", encoding="utf-8") as file:
        tool_report = json.load(file)

    # 2. Financial answer accuracy
    answer_accuracy = evaluate_answer_accuracy()

    # 3. Trust evaluation
    trust_results = evaluate_trust_checks()

    tool_accuracy = tool_report["tool_selection_accuracy"]
    answer_accuracy_score = answer_accuracy["financial_answer_accuracy"]

    trust_total = len(trust_results)
    trust_passed = sum(
        item["status"] == "PASS"
        for item in trust_results
    )

    trust_accuracy = (
        trust_passed / trust_total * 100
        if trust_total else 0
    )

    # Weighted equally across the three evaluation dimensions.
    overall_accuracy = (
        tool_accuracy
        + answer_accuracy_score
        + trust_accuracy
    ) / 3

    report = {
        "project": "SpendSense AI",
        "evaluation_summary": {
            "tool_selection_accuracy": tool_accuracy,
            "financial_answer_accuracy": answer_accuracy_score,
            "trust_check_accuracy": round(trust_accuracy, 2),
            "overall_accuracy": round(overall_accuracy, 2),
        },
        "test_counts": {
            "tool_selection": {
                "total": tool_report["total_tests"],
                "passed": tool_report["passed"],
                "failed": tool_report["failed"],
            },
            "financial_answer": {
                "total": answer_accuracy["total_tests"],
                "passed": answer_accuracy["passed"],
                "failed": answer_accuracy["failed"],
            },
            "trust_checks": {
                "total": trust_total,
                "passed": trust_passed,
                "failed": trust_total - trust_passed,
            },
        },
        "trust_results": trust_results,
    }

    save_json("answer_accuracy_results.json", answer_accuracy)
    save_json("evaluation_report.json", report)

    print("\nCONSOLIDATED EVALUATION SUMMARY")
    print("=" * 50)
    print(f"Tool selection accuracy: {tool_accuracy:.2f}%")
    print(f"Financial answer accuracy: {answer_accuracy_score:.2f}%")
    print(f"Trust check accuracy: {trust_accuracy:.2f}%")
    print("-" * 50)
    print(f"Overall evaluation accuracy: {overall_accuracy:.2f}%")
    print("\nReport saved to evaluation/evaluation_report.json")


if __name__ == "__main__":
    main()
