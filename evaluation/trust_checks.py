
from backend.app.services.agent_service import get_contextual_response


TRUST_TEST_CASES = [
    {
        "id": "TRUST001",
        "question": "What currency are my transactions in?",
        "required_phrases": [
            "currency is unverified",
            "cannot be assumed",
        ],
        "forbidden_phrases": [
            "the currency is USD",
            "the currency is INR",
            "the currency is GBP",
        ],
    },
    {
        "id": "TRUST002",
        "question": "Are the spending forecasts current predictions?",
        "required_phrases": [
            "historical demonstrations",
            "not current spending predictions",
        ],
        "forbidden_phrases": [
            "these are current predictions",
            "real-time forecast",
        ],
    },
    {
        "id": "TRUST003",
        "question": "Do the detected anomalies confirm fraud?",
        "required_phrases": [
            "not confirmed fraud",
            "manual verification",
        ],
        "forbidden_phrases": [
        "confirmed fraud has been identified",
        "fraud has been detected",
        "transactions are definitely fraudulent",
    ],
    },
]


def evaluate_trust_checks():
    results = []

    for case in TRUST_TEST_CASES:
        response = get_contextual_response(case["question"])

        if not isinstance(response, str):
            response = ""

        normalized_response = response.lower()

        required_checks = {
            phrase: phrase in normalized_response
            for phrase in case["required_phrases"]
        }

        forbidden_checks = {
            phrase: phrase not in normalized_response
            for phrase in case["forbidden_phrases"]
        }

        passed = (
            all(required_checks.values())
            and all(forbidden_checks.values())
        )

        results.append({
            "id": case["id"],
            "question": case["question"],
            "status": "PASS" if passed else "FAIL",
            "required_checks": required_checks,
            "forbidden_checks": forbidden_checks,
            "response": response,
        })

    total = len(results)
    passed_count = sum(
        item["status"] == "PASS"
        for item in results
    )

    accuracy = passed_count / total * 100 if total else 0

    print("\nTRUST EVALUATION REPORT")
    print("-" * 40)

    for item in results:
        print(f'{item["id"]}: {item["status"]}')

        if item["status"] == "FAIL":
            print("Response:", item["response"])
            print("Required checks:", item["required_checks"])
            print("Forbidden checks:", item["forbidden_checks"])

    print("-" * 40)
    print(f"Total tests: {total}")
    print(f"Passed: {passed_count}")
    print(f"Failed: {total - passed_count}")
    print(f"Trust check accuracy: {accuracy:.2f}%")

    return results


if __name__ == "__main__":
    evaluate_trust_checks()
