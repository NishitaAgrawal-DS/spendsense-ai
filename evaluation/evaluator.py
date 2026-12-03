
import json
from pathlib import Path

from backend.app.services.agent_service import select_tool


DATASET_PATH = Path(__file__).parent / "evaluation_dataset.json"


def load_evaluation_dataset():
    with open(DATASET_PATH, "r", encoding="utf-8") as file:
        return json.load(file)


def evaluate_tool_selection():
    dataset = load_evaluation_dataset()

    results = []

    for test_case in dataset:
        if test_case["category"] != "tool_selection":
            continue

        result = select_tool(test_case["question"])

        expected_tool = test_case.get("expected_tool")
        expected_arguments = test_case.get("expected_arguments", {})

        actual_tool = result.get("tool_name")
        actual_arguments = result.get("arguments", {})

        tool_correct = actual_tool == expected_tool

        arguments_correct = all(
            actual_arguments.get(key) == value
            for key, value in expected_arguments.items()
        )

        passed = (
            result.get("action") == "tool_call"
            and tool_correct
            and arguments_correct
        )

        results.append({
            "id": test_case["id"],
            "question": test_case["question"],
            "expected_tool": expected_tool,
            "actual_tool": actual_tool,
            "expected_arguments": expected_arguments,
            "actual_arguments": actual_arguments,
            "passed": passed,
            "error": result.get("error"),
        })

    total = len(results)
    passed_count = sum(item["passed"] for item in results)

    accuracy = (
        (passed_count / total) * 100
        if total else 0
    )

    report = {
        "total_tests": total,
        "passed": passed_count,
        "failed": total - passed_count,
        "tool_selection_accuracy": round(accuracy, 2),
        "results": results,
    }

    report_path = Path(__file__).parent / "evaluation_results.json"

    with open(report_path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print("\nTOOL SELECTION EVALUATION")
    print("-" * 35)

    for item in results:
        status = "PASS" if item["passed"] else "FAIL"
        print(f'{item["id"]}: {status}')
        if not item["passed"]:
            print(f'  Expected: {item["expected_tool"]}')
            print(f'  Actual:   {item["actual_tool"]}')

    print("-" * 35)
    print(f"Total tests: {total}")
    print(f"Passed: {passed_count}")
    print(f"Failed: {total - passed_count}")
    print(f"Accuracy: {accuracy:.2f}%")
    print(f"Report saved to: {report_path}")


if __name__ == "__main__":
    evaluate_tool_selection()
