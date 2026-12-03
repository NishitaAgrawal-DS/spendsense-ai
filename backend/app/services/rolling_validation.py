
import numpy as np
import pandas as pd

from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error

from backend.app.database import SessionLocal
from backend.app.services.monthly_forecasting import (
    create_monthly_features,
    get_monthly_spending
)


def rolling_validation(monthly, min_train=36):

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

    dataset = create_monthly_features(monthly)
    results = []

    for i in range(min_train, len(dataset)):

        train = dataset.iloc[:i]
        test = dataset.iloc[i:i+1]

        actual = float(test["spending"].iloc[0])

        # Seasonal naive
        seasonal_prediction = float(test["lag_12"].iloc[0])

        # Three-month moving average
        moving_prediction = float(
            test["rolling_mean_3"].iloc[0]
        )

        # Random Forest, retrained using past observations only
        model = RandomForestRegressor(
            n_estimators=200,
            max_depth=4,
            min_samples_leaf=3,
            random_state=42,
            n_jobs=-1
        )

        model.fit(
            train[feature_columns],
            train["spending"]
        )

        rf_prediction = max(
            0.0,
            float(model.predict(test[feature_columns])[0])
        )

        results.append({
            "date": str(test.index[0].date()),
            "actual": actual,
            "seasonal_naive": seasonal_prediction,
            "moving_average": moving_prediction,
            "random_forest": rf_prediction
        })

    df = pd.DataFrame(results)

    print("\n========== ROLLING VALIDATION ==========")
    print("Evaluation months:", len(df))

    for model_name in [
        "seasonal_naive",
        "moving_average",
        "random_forest"
    ]:

        actual = df["actual"]
        predicted = df[model_name]

        mae = mean_absolute_error(actual, predicted)
        rmse = np.sqrt(mean_squared_error(actual, predicted))

        print(f"\n{model_name.upper()}")
        print("MAE:", round(mae, 2))
        print("RMSE:", round(rmse, 2))

    print("\n========== RECENT PREDICTIONS ==========")
    print(df.tail(10).to_string(index=False))


def main():

    db = SessionLocal()

    try:
        monthly = get_monthly_spending(db)
        rolling_validation(monthly)

    finally:
        db.close()


if __name__ == "__main__":
    main()
