from backend.app.database import SessionLocal
from backend.app.services.final_forecasting import run_forecast


def main():
    db = SessionLocal()

    try:
        for horizon in [1, 3]:

            print(f"\n========== {horizon}-MONTH FORECAST ==========")

            result = run_forecast(db, horizon=horizon)

            for item in result["forecast"]:
                print(item)

            print(
                "Total predicted spending:",
                result["total_predicted_spending"]
            )

    finally:
        db.close()


if __name__ == "__main__":
    main()