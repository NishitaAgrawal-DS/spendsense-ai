
import pandas as pd
from sklearn.ensemble import RandomForestRegressor

from backend.app.services.monthly_forecasting import (
    get_monthly_spending,
    create_monthly_features
)


FEATURE_COLUMNS = [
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


def train_forecasting_model(monthly):

    dataset = create_monthly_features(monthly)

    if len(dataset) < 36:
        raise ValueError("Insufficient historical data.")

    model = RandomForestRegressor(
        n_estimators=200,
        max_depth=4,
        min_samples_leaf=3,
        random_state=42,
        n_jobs=-1
    )

    model.fit(
        dataset[FEATURE_COLUMNS],
        dataset["spending"]
    )

    return model


def generate_forecast(monthly, model, horizon=3):

    if horizon not in [1, 3]:
        raise ValueError("Horizon must be 1 or 3 months.")

    history = monthly.copy().astype(float)
    forecasts = []

    recent_3_avg = float(history.tail(3).mean())
    recent_6_avg = float(history.tail(6).mean())

    for _ in range(horizon):

        next_date = history.index[-1] + pd.offsets.MonthEnd(1)

        features = {}

        for lag in [1, 2, 3, 6, 12]:
            features[f"lag_{lag}"] = float(
                history.iloc[-lag]
            )

        features["rolling_mean_3"] = float(
            history.iloc[-3:].mean()
        )

        features["rolling_mean_6"] = float(
            history.iloc[-6:].mean()
        )

        features["month"] = next_date.month
        features["year"] = next_date.year

        X_next = pd.DataFrame(
            [features],
            columns=FEATURE_COLUMNS
        )

        rf_prediction = max(
            0.0,
            float(model.predict(X_next)[0])
        )

        # Recent-trend baseline
        trend_prediction = max(
            0.0,
            float(history.tail(3).mean())
        )

        forecasts.append({
            "date": next_date.strftime("%Y-%m"),
            "random_forest_prediction": round(rf_prediction, 2),
            "recent_3_month_average": round(
                trend_prediction, 2
            )
        })

        # Keep Random Forest predictions as the recursive
        # model inputs. Do not silently replace them with averages.
        history.loc[next_date] = rf_prediction

    return {
    "model": "RandomForestRegressor",
    "forecast_horizon_months": horizon,
    "historical_data_end": str(monthly.index[-1].date()),
    "recent_3_month_average": round(recent_3_avg, 2),
    "recent_6_month_average": round(recent_6_avg, 2),
    "forecast": forecasts,
    "total_predicted_spending": round(
        sum(item["random_forest_prediction"] for item in forecasts),
        2
    ),
    "currency": "UNVERIFIED",
    "data_warning": (
        "Historical dataset ends in November 2022. "
        "These are historical demonstration forecasts, "
        "not current spending predictions."
    )
}


def run_forecast(db, horizon=3):

    monthly = get_monthly_spending(db)

    model = train_forecasting_model(monthly)

    return generate_forecast(
        monthly,
        model,
        horizon=horizon
    )
