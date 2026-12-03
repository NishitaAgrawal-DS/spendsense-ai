
import numpy as np
import pandas as pd

from sqlalchemy.orm import Session
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error

from backend.app.services.forecasting import get_daily_spending


import calendar

def get_monthly_spending(db: Session) -> pd.Series:
    """Aggregate monthly consumption spending and exclude
    the incomplete final calendar month."""

    daily = get_daily_spending(db)

    monthly = daily.resample("ME").sum()

    coverage_end = pd.Timestamp(
        daily.attrs["coverage_end"]
    )

    days_in_month = calendar.monthrange(
        coverage_end.year,
        coverage_end.month
    )[1]

    # Exclude the final month if the dataset ends before month-end.
    if coverage_end.day < days_in_month:
        monthly = monthly.iloc[:-1]

    return monthly.astype(float)



def create_monthly_features(monthly: pd.Series) -> pd.DataFrame:
    """Create features using only previous months."""

    df = pd.DataFrame({"spending": monthly})

    for lag in [1, 2, 3, 6, 12]:
        df[f"lag_{lag}"] = df["spending"].shift(lag)

    df["rolling_mean_3"] = (
        df["spending"].shift(1).rolling(3).mean()
    )

    df["rolling_mean_6"] = (
        df["spending"].shift(1).rolling(6).mean()
    )

    df["month"] = df.index.month
    df["year"] = df.index.year

    return df.dropna()


def evaluate_monthly_models(db: Session) -> dict:
    monthly = get_monthly_spending(db)
    dataset = create_monthly_features(monthly)

    if len(dataset) < 36:
        raise ValueError(
            "At least 36 months of usable data are required."
        )

    feature_columns = [
        "lag_1",
        "lag_2",
        "lag_3",
        "lag_6",
        "lag_12",
        "rolling_mean_3",
        "rolling_mean_6",
        "month",
        "year"
    ]

    split_index = int(len(dataset) * 0.80)

    train = dataset.iloc[:split_index]
    test = dataset.iloc[split_index:]

    X_train = train[feature_columns]
    y_train = train["spending"]

    X_test = test[feature_columns]
    y_test = test["spending"]

    # Model 1: Random Forest
    model = RandomForestRegressor(
        n_estimators=200,
        max_depth=4,
        min_samples_leaf=3,
        random_state=42,
        n_jobs=-1
    )

    model.fit(X_train, y_train)

    rf_predictions = np.maximum(
        model.predict(X_test), 0
    )

    # Model 2: Previous year's same month
    seasonal_predictions = test["lag_12"].values

    # Model 3: Previous three-month average
    moving_average_predictions = (
        test["rolling_mean_3"].values
    )

    def calculate_metrics(actual, predicted):
        return {
            "mae": round(
                float(mean_absolute_error(actual, predicted)), 2
            ),
            "rmse": round(
                float(np.sqrt(mean_squared_error(actual, predicted))),
                2
            )
        }

    results = {
        "training_months": len(train),
        "testing_months": len(test),
        "random_forest": calculate_metrics(
            y_test, rf_predictions
        ),
        "seasonal_naive": calculate_metrics(
            y_test, seasonal_predictions
        ),
        "moving_average_3": calculate_metrics(
            y_test, moving_average_predictions
        )
    }

    return results


def main():
    from backend.app.database import SessionLocal

    db = SessionLocal()

    try:
        monthly = get_monthly_spending(db)

        print("\n========== MONTHLY DATA ==========")
        print(monthly.to_string())

        print("\n========== MODEL COMPARISON ==========")

        results = evaluate_monthly_models(db)

        for name, value in results.items():
            print(f"{name}: {value}")

    finally:
        db.close()


if __name__ == "__main__":
    main()
