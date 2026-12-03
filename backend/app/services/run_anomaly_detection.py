
from backend.app.database import SessionLocal
from backend.app.services.anomaly_detection import (
    run_anomaly_detection
)


def main():

    db = SessionLocal()

    try:
        results = run_anomaly_detection(db)

        print("\n========== ANOMALY DETECTION RESULTS ==========")

        print(
            "\nTotal transactions analyzed:",
            results["total_transactions_analyzed"]
        )

        print("\n========== LARGE TRANSACTION ANOMALIES ==========")

        for item in results["large_transaction_anomalies"]:
            print(item)

        print("\n========== ISOLATION FOREST ANOMALIES ==========")

        for item in results["ml_anomalies"]:
            print(item)

        print("\n========== POSSIBLE DUPLICATES ==========")

        for item in results["duplicate_transactions"]:
            print(item)

        print("\n========== DATA WARNING ==========")
        print(results["data_warning"])

        print("\n========== SUMMARY ==========")

        print(
            "Large transaction anomalies:",
            len(results["large_transaction_anomalies"])
        )

        print(
            "ML anomalies:",
            len(results["ml_anomalies"])
        )

        print(
            "Possible duplicates:",
            len(results["duplicate_transactions"])
        )

    finally:
        db.close()


if __name__ == "__main__":
    main()
