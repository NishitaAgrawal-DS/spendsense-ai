
import numpy as np
import pandas as pd

from sqlalchemy.orm import Session
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error

from backend.app.models import Transaction


# Features use only information available before the prediction date.
LAGS = [1, 7, 14, 28]
EXCLUDED_SPENDING_CATEGORIES = {
    "account transfer",
    "investment",
    "savings"
}

def get_daily_spending(db: Session) -> pd.Series:
    """
    Calculate daily consumption spending.

    Excludes account transfers, investments and savings movements.
    Preserves all original transactions in the database.
    """

    rows = (
        db.query(
            Transaction.transaction_date,
            Transaction.debit_amount,
            Transaction.category
        )
        .all()
    )

    if not rows:
        raise ValueError("No transactions found.")

    df = pd.DataFrame(
        rows,
        columns=[
            "transaction_date",
            "debit_amount",
            "category"
        ]
    )

    df["transaction_date"] = pd.to_datetime(
        df["transaction_date"],
        errors="coerce"
    )

    df["debit_amount"] = pd.to_numeric(
        df["debit_amount"],
        errors="coerce"
    ).fillna(0)

    df = df.dropna(subset=["transaction_date"])

    # Preserve the actual dataset coverage endpoint.
    coverage_end = df["transaction_date"].max().normalize()

    # Normalise category names for reliable filtering.
    df["category_normalised"] = (
        df["category"]
        .astype("string")
        .str.strip()
        .str.casefold()
    )

    excluded_mask = df["category_normalised"].isin(
        EXCLUDED_SPENDING_CATEGORIES
    )

    excluded_amount = df.loc[
        excluded_mask, "debit_amount"
    ].sum()

    # Keep only positive debit transactions that are
    # not transfers, investments or savings movements.
    spending_df = df[
        (~excluded_mask) & (df["debit_amount"] > 0)
    ].copy()

    if spending_df.empty:
        raise ValueError("No consumption spending found.")

    daily = (
        spending_df.groupby(
            spending_df["transaction_date"].dt.normalize()
        )["debit_amount"]
        .sum()
        .sort_index()
    )

    # Create a continuous daily series through the dataset endpoint.
    full_dates = pd.date_range(
        start=daily.index.min(),
        end=coverage_end,
        freq="D"
    )

    daily = daily.reindex(full_dates, fill_value=0)
    daily.index.name = "transaction_date"

    daily.attrs["coverage_end"] = coverage_end
    daily.attrs["excluded_debit_amount"] = float(excluded_amount)
    daily.attrs["included_debit_amount"] = float(
        spending_df["debit_amount"].sum()
    )

    print("\n========== SPENDING DATA FILTER ==========")
    print("Excluded categories:", EXCLUDED_SPENDING_CATEGORIES)
    print("Excluded debit amount:", round(float(excluded_amount), 2))
    print(
        "Included consumption spending:",
        round(float(spending_df["debit_amount"].sum()), 2)
    )

    return daily.astype(float)

def create_features(series: pd.Series) -> pd.DataFrame:
    """Create lag and calendar features for daily spending."""

    data = pd.DataFrame({"spending": series})

    for lag in LAGS:
        data[f"lag_{lag}"] = data["spending"].shift(lag)

    data["rolling_mean_7"] = (
        data["spending"].shift(1).rolling(7).mean()
    )

    data["rolling_mean_28"] = (
        data["spending"].shift(1).rolling(28).mean()
    )

    data["day_of_week"] = data.index.dayofweek
    data["day_of_month"] = data.index.day
    data["month"] = data.index.month

    return data.dropna()


def evaluate_forecasting_model(db: Session) -> dict:
    """Compare Random Forest against a seasonal naive baseline."""

    daily = get_daily_spending(db)
    dataset = create_features(daily)

    if len(dataset) < 90:
        raise ValueError(
            "Insufficient daily history for reliable evaluation."
        )

    feature_columns = [
        "lag_1",
        "lag_7",
        "lag_14",
        "lag_28",
        "rolling_mean_7",
        "rolling_mean_28",
        "day_of_week",
        "day_of_month",
        "month"
    ]

    split_index = int(len(dataset) * 0.80)

    train = dataset.iloc[:split_index]
    test = dataset.iloc[split_index:]

    X_train = train[feature_columns]
    y_train = train["spending"]

    X_test = test[feature_columns]
    y_test = test["spending"]

    model = RandomForestRegressor(
        n_estimators=200,
        max_depth=10,
        min_samples_leaf=3,
        random_state=42,
        n_jobs=-1
    )

    model.fit(X_train, y_train)

    predictions = np.maximum(model.predict(X_test), 0)

    # Seasonal naive: predict using spending from the same weekday
    # one week earlier.
    baseline_predictions = test["lag_7"].values

    rf_mae = mean_absolute_error(y_test, predictions)
    baseline_mae = mean_absolute_error(
        y_test, baseline_predictions
    )

    rf_rmse = np.sqrt(mean_squared_error(y_test, predictions))
    baseline_rmse = np.sqrt(
        mean_squared_error(y_test, baseline_predictions)
    )

    return {
        "training_days": len(train),
        "testing_days": len(test),
        "random_forest_mae": round(float(rf_mae), 2),
        "random_forest_rmse": round(float(rf_rmse), 2),
        "baseline_mae": round(float(baseline_mae), 2),
        "baseline_rmse": round(float(baseline_rmse), 2),
        "rf_better_than_baseline": bool(rf_mae < baseline_mae)
    }


def forecast_spending(db: Session, days: int = 30) -> dict:
    """Generate recursive future daily spending forecasts."""

    if days not in [7, 30]:
        raise ValueError("Forecast days must be 7 or 30.")

    daily = get_daily_spending(db)

    dataset = create_features(daily)

    if len(dataset) < 90:
        raise ValueError("Insufficient history for forecasting.")

    feature_columns = [
        "lag_1",
        "lag_7",
        "lag_14",
        "lag_28",
        "rolling_mean_7",
        "rolling_mean_28",
        "day_of_week",
        "day_of_month",
        "month"
    ]

    model = RandomForestRegressor(
        n_estimators=200,
        max_depth=10,
        min_samples_leaf=3,
        random_state=42,
        n_jobs=-1
    )

    model.fit(
        dataset[feature_columns],
        dataset["spending"]
    )

    history = daily.copy()
    results = []

    for _ in range(days):
        next_date = history.index[-1] + pd.Timedelta(days=1)

        features = {}

        for lag in LAGS:
            features[f"lag_{lag}"] = history.iloc[-lag]

        features["rolling_mean_7"] = history.iloc[-7:].mean()
        features["rolling_mean_28"] = history.iloc[-28:].mean()
        features["day_of_week"] = next_date.dayofweek
        features["day_of_month"] = next_date.day
        features["month"] = next_date.month

        X_next = pd.DataFrame(
            [features],
            columns=feature_columns
        )

        prediction = max(
            0.0,
            float(model.predict(X_next)[0])
        )

        results.append({
            "date": next_date.strftime("%Y-%m-%d"),
            "predicted_spending": round(prediction, 2)
        })

        history.loc[next_date] = prediction

    return {
        "forecast_days": days,
        "forecast": results,
        "total_predicted_spending": round(
            sum(item["predicted_spending"] for item in results),
            2
        )
    }
