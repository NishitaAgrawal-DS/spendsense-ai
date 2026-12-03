
import os

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sqlalchemy.orm import Session

from backend.app.models import Transaction


# Configurable through the SPENDSENSE_MIN_ANOMALY_AMOUNT environment variable.
# Default: 10 dataset currency units.
def get_min_anomaly_amount() -> float:
    raw_value = os.getenv("SPENDSENSE_MIN_ANOMALY_AMOUNT", "10.0")

    try:
        value = float(raw_value)
    except ValueError as exc:
        raise ValueError(
            "SPENDSENSE_MIN_ANOMALY_AMOUNT must be a valid number."
        ) from exc

    if not np.isfinite(value) or value < 0:
        raise ValueError(
            "SPENDSENSE_MIN_ANOMALY_AMOUNT must be a finite, non-negative number."
        )

    return value


EXCLUDED_CATEGORIES = {
    "account transfer",
    "investment",
    "savings",
    "supplementary income",
    "income",
}


def normalize_merchant_name(description: str) -> str:
    """Normalize common merchant-description variations."""

    value = str(description or "Unknown").strip().upper()
    value = pd.Series([value]).str.replace(
        r"[^A-Z0-9 ]", " ", regex=True
    ).iloc[0]
    value = " ".join(value.split())

    # Specific patterns must come before generic AMAZON matching.
    merchant_rules = {
        "AMAZON PRIME": [
            "AMAZON PRIME",
            "AMAZON UK PRIME",
            "AMAZON CO UK PR1",
            "AMAZON CO UK PR1TB",
        ],
        "AUDIBLE": ["AUDIBLE"],
        "BARCLAYS MORTGAGE": [
            "BARCLAYS UK MTGES",
            "BARCLAYS MTGES",
        ],
        "CORGI HOMEPLAN": ["CORGI HOMEPLAN"],
        "VIRGIN MEDIA": ["VIRGIN MEDIA"],
        "TALKTALK": ["TALKTALK"],
        "O2": ["O2"],
        "AMAZON": ["AMAZON", "AMZN"],
    }

    for canonical_name, patterns in merchant_rules.items():
        if any(pattern in value for pattern in patterns):
            return canonical_name

    return value


def get_transaction_data(db: Session) -> pd.DataFrame:
    transactions = (
        db.query(Transaction)
        .filter(Transaction.debit_amount > 0)
        .all()
    )

    records = []

    for transaction in transactions:
        category = (transaction.category or "Uncategorized").strip()

        if category.casefold() in EXCLUDED_CATEGORIES:
            continue

        records.append({
            "id": transaction.id,
            "date": transaction.transaction_date,
            "description": transaction.description or "Unknown",
            "category": category,
            "merchant_normalized": normalize_merchant_name(
    transaction.description or "Unknown"),
            "amount": float(transaction.debit_amount),
        })

    df = pd.DataFrame(records)

    if df.empty:
        raise ValueError("No eligible debit transactions found.")

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce")
    df = df.dropna(subset=["date", "amount"])
    df = df[df["amount"] > 0].copy()

    if df.empty:
        raise ValueError("No valid positive debit transactions found.")

    return df



def get_category_thresholds(
    group: pd.DataFrame,
    zero_iqr_tolerance: float = 0.25,
) -> dict:
    """
    Calculate transaction thresholds using the IQR method.

    When IQR is zero, apply a 25% tolerance above the median
    to avoid flagging minor price variations as anomalies.
    """
    q1 = float(group["amount"].quantile(0.25))
    q3 = float(group["amount"].quantile(0.75))
    iqr = q3 - q1
    median = float(group["amount"].median())

    if iqr == 0:
        threshold = median * (1 + zero_iqr_tolerance)
    else:
        threshold = q3 + (3.0 * iqr)

    return {
        "q1": q1,
        "q3": q3,
        "iqr": iqr,
        "median": median,
        "threshold": threshold,
    }


def get_merchant_thresholds(
    group: pd.DataFrame,
    category_stats: dict,
    min_transactions: int = 10,
) -> dict:
    """
    Use merchant-specific thresholds when sufficient history exists.
    Otherwise, fall back to category-level thresholds.
    """

    if len(group) < min_transactions:
        stats = category_stats.copy()
        stats["comparison_level"] = "category"
        return stats

    stats = get_category_thresholds(group)
    stats["comparison_level"] = "merchant"

    return stats


def get_severity(amount: float, threshold: float) -> str:
    """Classify severity by how far the amount exceeds its threshold."""
    if threshold <= 0:
        return "low"

    ratio = amount / threshold

    if ratio >= 2.0:
        return "high"
    if ratio >= 1.5:
        return "medium"
    return "low"


def build_anomaly_record(row, category_stats: dict, method: str, reason: str):
    threshold = category_stats["threshold"]

    return {
        "transaction_id": int(row["id"]),
        "date": row["date"].strftime("%Y-%m-%d"),
        "description": row["description"],
        "category": row["category"],
        "amount": round(float(row["amount"]), 2),
        "category_median": round(category_stats["median"], 2),
        "threshold": round(threshold, 2),
        "severity": get_severity(float(row["amount"]), threshold),
        "reason": reason,
        "detection_method": method,
    }

def get_recurring_payment_lookup(df: pd.DataFrame) -> dict:
    recurring_transactions = detect_recurring_transactions(df)

    lookup = {}

    for payment in recurring_transactions:
        key = (
            str(payment["merchant"]).strip().upper(),
            str(payment["category"]).strip().upper(),
        )

        lookup[key] = payment

    return lookup

def is_expected_recurring_payment(
    row: pd.Series,
    recurring_lookup: dict,
    df: pd.DataFrame,
) -> bool:
    key = (
        str(row.get("merchant_normalized", "")).strip().upper(),
        str(row.get("category", "")).strip().upper(),
    )

    recurring_payment = recurring_lookup.get(key)

    if not recurring_payment:
        return False

    if recurring_payment["confidence"] not in ("medium", "high"):
        return False

    if recurring_payment["recurring_payment_type"] not in (
        "fixed_bill",
        "subscription",
    ):
        return False

    median_amount = float(recurring_payment["median_amount"])

    if median_amount <= 0:
        return False

    amount = float(row["amount"])

    # Check whether the transaction amount is consistent.
    if abs(amount - median_amount) / median_amount > 0.20:
        return False

    # Check whether another transaction exists for this merchant
    # and category in the same calendar month.
    transaction_date = pd.to_datetime(row["date"])

    same_month = (
        (pd.to_datetime(df["date"]).dt.to_period("M")
         == transaction_date.to_period("M"))
        & (df["merchant_normalized"] == row["merchant_normalized"])
        & (df["category"] == row["category"])
    )

    monthly_transactions = df.loc[same_month]

    # Multiple monthly transactions should remain eligible
    # for anomaly detection.
    if len(monthly_transactions) > 1:
        return False

    return True



def detect_large_transactions(
    df: pd.DataFrame,
    min_amount: float | None = None,
) -> list:
    if min_amount is None:
        min_amount = get_min_anomaly_amount()
    
        df = df.copy()

    if "merchant_normalized" not in df.columns:
        df["merchant_normalized"] = df["description"].apply(
            normalize_merchant_name
        )
    results = []
    recurring_lookup = get_recurring_payment_lookup(df)

    for category, category_group in df.groupby("category"):
        if len(category_group) < 10:
            continue

        category_stats = get_category_thresholds(category_group)

        for merchant, merchant_group in category_group.groupby(
            "merchant_normalized"
        ):
            stats = get_merchant_thresholds(
                merchant_group,
                category_stats,
            )

            candidates = merchant_group[
                (merchant_group["amount"] >= min_amount)
                & (merchant_group["amount"] > stats["threshold"])
            ]

            for _, row in candidates.iterrows():
                if is_expected_recurring_payment(
                    row, recurring_lookup, df
                ):
                    continue

                record = build_anomaly_record(
                    row,
                    stats,
                    "IQR",
                    (
                        "Transaction is significantly larger than "
                        f"the historical range for its {stats['comparison_level']}."
                    ),
                )

                record["merchant"] = str(merchant)
                record["comparison_level"] = stats["comparison_level"]
                record["merchant_median"] = round(
                    stats["median"], 2
                ) if stats["comparison_level"] == "merchant" else None

                results.append(record)

    return results



def detect_ml_anomalies(
    df: pd.DataFrame,
    min_amount: float | None = None,
) -> list:
    if min_amount is None:
        min_amount = get_min_anomaly_amount()

    results = []
    recurring_lookup = get_recurring_payment_lookup(df)
    
    for category, group in df.groupby("category"):
        eligible = group[group["amount"] >= min_amount].copy()

        if len(eligible) < 20:
            continue

        # Amount-only Isolation Forest is a secondary signal.
        # Keep only upper-tail anomalies; unusually small charges are
        # not treated as high-spending anomalies.
        features = np.log1p(eligible[["amount"]].values)

        model = IsolationForest(
            n_estimators=200,
            contamination=0.03,
            random_state=42,
        )

        predictions = model.fit_predict(features)
        median_amount = float(eligible["amount"].median())

        anomalies = eligible[
            (predictions == -1)
            & (eligible["amount"] > median_amount)
        ]

        stats = get_category_thresholds(group)

        for _, row in anomalies.iterrows():
            if is_expected_recurring_payment(row, recurring_lookup,df):
                continue
            results.append(
                build_anomaly_record(
                    row,
                    stats,
                    "IsolationForest",
                    "Transaction amount is unusual within its category "
                    "and is above the category median.",
                )
            )

    return results


def detect_repeated_payment_bursts(
    df: pd.DataFrame,
    window_days: int = 7,
) -> list:
    """
    Detect clustered payments from recognized recurring merchants.

    Only recurring fixed bills and subscriptions with medium or high
    confidence are considered. Each transaction cluster is reported once.

    This is a review signal, not confirmation of duplicate payments.
    """
    if df.empty or window_days < 1:
        return []

    data = df.copy()

    data["date"] = pd.to_datetime(data["date"], errors="coerce")
    data["amount"] = pd.to_numeric(data["amount"], errors="coerce")

    if "merchant_normalized" not in data.columns:
        data["merchant_normalized"] = data["description"].apply(
            normalize_merchant_name
        )

    data = data.dropna(subset=["date", "amount"])
    data = data[data["amount"] > 0].copy()

    if data.empty:
        return []

    # Identify merchants already recognized as recurring.
    recurring_records = detect_recurring_transactions(data)

    eligible_merchants = {
        (record["merchant"], record["category"])
        for record in recurring_records
        if record.get("confidence") in ("medium", "high")
        and record.get("recurring_payment_type")
        in ("fixed_bill", "subscription")
    }

    # Also allow explicitly recognized fixed-bill merchants.
    fixed_bill_keywords = (
        "MORTGAGE",
        "INSURANCE",
        "HOMEPLAN",
        "COUNCIL TAX",
    )

    for (merchant, category), group in data.groupby(
        ["merchant_normalized", "category"]
    ):
        if any(keyword in str(merchant).upper() for keyword in fixed_bill_keywords):
            if group["date"].dt.date.nunique() >= 2:
                eligible_merchants.add((merchant, category))

    if not eligible_merchants:
        return []

    results = []

    for (merchant, category), group in data.groupby(
        ["merchant_normalized", "category"]
    ):
        if (merchant, category) not in eligible_merchants:
            continue

        group = group.sort_values("date").reset_index(drop=True)

        # Build non-overlapping clusters anchored to the earliest
        # transaction in each cluster.
        position = 0

        while position < len(group):
            first_date = group.loc[position, "date"]
            window_end = first_date + pd.Timedelta(days=window_days)

            cluster = group[
                (group["date"] >= first_date)
                & (group["date"] <= window_end)
            ]

            # Only flag payments made on at least two different dates.
            if cluster["date"].dt.date.nunique() >= 2:
                cluster_total = float(cluster["amount"].sum())
                cluster_count = len(cluster)

                for _, transaction in cluster.iterrows():
                    results.append({
                        "transaction_id": int(transaction["id"]),
                        "date": transaction["date"].strftime("%Y-%m-%d"),
                        "merchant": str(merchant),
                        "description": str(transaction["description"]),
                        "category": str(category),
                        "amount": round(float(transaction["amount"]), 2),
                        "related_transaction_count": int(cluster_count),
                        "related_total_amount": round(cluster_total, 2),
                        "window_start": first_date.strftime("%Y-%m-%d"),
                        "window_end": cluster["date"].max().strftime(
                            "%Y-%m-%d"
                        ),
                        "severity": "review",
                        "reason": (
                            f"Multiple payments from this recurring "
                            f"merchant were recorded within "
                            f"{window_days} days. Review whether "
                            "the charges are expected."
                        ),
                        "detection_method": "PaymentBurstRule",
                    })

            # Move past the transactions already considered.
            position += len(cluster)

    return results

def detect_duplicate_transactions(df: pd.DataFrame) -> list:
    duplicate_groups = df.groupby(
        ["date", "description", "amount"],
        dropna=False,
    )

    results = []

    for _, group in duplicate_groups:
        if len(group) < 2:
            continue

        for _, row in group.iterrows():
            results.append({
                "transaction_id": int(row["id"]),
                "date": row["date"].strftime("%Y-%m-%d"),
                "description": row["description"],
                "category": row["category"],
                "amount": round(float(row["amount"]), 2),
                "matching_transaction_count": int(len(group)),
                "severity": "review",
                "reason": (
                    "Matching transactions were found. Review them to "
                    "determine whether they are genuine duplicates."
                ),
                "detection_method": "DuplicateRule",
            })

    return results



def detect_recurring_transactions(df):
    """Detect recurring payments using calendar-month patterns."""

    if df.empty:
        return []

    data = df.copy()

    # Ensure transaction dates and merchant names are normalised.
    data["date"] = pd.to_datetime(data["date"], errors="coerce")
    data["amount"] = pd.to_numeric(data["amount"], errors="coerce")

    if "merchant_normalized" not in data.columns:
        data["merchant_normalized"] = data["description"].apply(
            normalize_merchant_name
        )

    data = data.dropna(subset=["date", "amount"])
    data = data[data["amount"] > 0]

    recurring = []

    for (merchant, category), group in data.groupby(
        ["merchant_normalized", "category"]
    ):
        group = group.sort_values("date").copy()

        # Aggregate repeated transactions within the same calendar month.
        group["month"] = group["date"].dt.to_period("M")

        monthly = (
            group.groupby("month")
            .agg(
                monthly_amount=("amount", "median"),
                transaction_count=("amount", "count"),
                transaction_dates=("date", "min"),
            )
            .reset_index()
        )

        # Require at least 3 distinct calendar months.
        if len(monthly) < 3:
            continue
        
        if len(monthly) >= 3 and monthly["monthly_amount"].median() <= 0:
            continue
        
        month_numbers = monthly["month"].map(
            lambda period: period.year * 12 + period.month
        ).to_numpy()

        month_gaps = np.diff(month_numbers)

        
        # Monthly recurrence: median gap of one calendar month.
        monthly_recurrence = (
            len(month_gaps) >= 2
            and np.median(month_gaps) <= 2
            and np.mean(month_gaps <= 2) >= 0.60
        )

        # Quarterly recurrence: median gap around three months.
        quarterly_recurrence = (
            len(month_gaps) >= 2
            and 2.5 <= np.median(month_gaps) <= 3.5
            and np.mean(
                (month_gaps >= 2) & (month_gaps <= 4)
            ) >= 0.60
        )

        # Annual recurrence: median gap around twelve months.
        annual_recurrence = (
            len(month_gaps) >= 2
            and 10 <= np.median(month_gaps) <= 14
            and np.mean(
                (month_gaps >= 10) & (month_gaps <= 14)
            ) >= 0.60
        )

        if monthly_recurrence:
            recurrence_type = "monthly"
        elif quarterly_recurrence:
            recurrence_type = "quarterly"
        elif annual_recurrence:
            recurrence_type = "annual"
        else:
            continue

        amounts = monthly["monthly_amount"].to_numpy()
        median_amount = float(np.median(amounts))

        if median_amount <= 0:
            continue

        amount_consistency = float(
            np.mean(np.abs(amounts - median_amount) / median_amount <= 0.10)
        
        )
        if len(monthly) >= 4 and amount_consistency >= 0.80:
            confidence = "high"
        elif len(monthly) >= 3 and amount_consistency >= 0.50:
            confidence = "medium"
        else:
            confidence = "low"
        
        
        # Classify recurring payment candidates.
        merchant_upper = str(merchant).upper()
        category_lower = str(category).lower()

        fixed_bill_keywords = [
            "MORTGAGE",
            "INSURANCE",
            "ENERGY",
            "WATER",
            "COUNCIL TAX",
            "ACCOUNT FEE",
            "HOMEPLAN",
            "VIRGIN MEDIA",
            "TALKTALK",
            "O2",
            "TV LICENCE",
            "CLUB LLOYDS FEE"
        ]

        subscription_keywords = [
            "AUDIBLE",
            "NETFLIX",
            "SPOTIFY",
            "DISNEY",
            "AMAZON PRIME",
        ]

        fixed_bill_categories = [
            "mortgage",
            "insurance",
        ]

        if (
            any(keyword in merchant_upper for keyword in fixed_bill_keywords)
            or category_lower in fixed_bill_categories
        ):
            payment_type = "fixed_bill"

        elif any(
            keyword in merchant_upper
            for keyword in subscription_keywords
        ):
            payment_type = "subscription"

        elif confidence in ("high", "medium"):
            payment_type = "variable_recurring"

        else:
            payment_type = "uncertain"
            
        recurring.append({
            "merchant": merchant,
            "category": category,
            "recurrence_type": recurrence_type,
            "occurrences": int(len(monthly)),
            "median_amount": round(median_amount, 2),
            "amount_consistency": round(amount_consistency, 2),
            "first_seen": str(monthly["month"].iloc[0]),
            "last_seen": str(monthly["month"].iloc[-1]),
            "total_transactions": int(group.shape[0]),
            "confidence": confidence,
            "recurring_payment_type": payment_type
        })

    return sorted(
        recurring,
        key=lambda item: item["occurrences"],
        reverse=True
    )



def run_anomaly_detection(
    db: Session,
    min_amount: float | None = None,
) -> dict:
    if min_amount is None:
        min_amount = get_min_anomaly_amount()

    if min_amount < 0 or not np.isfinite(min_amount):
        raise ValueError("min_amount must be finite and non-negative.")

    df = get_transaction_data(db)

    large_transactions = detect_large_transactions(df, min_amount)
    ml_anomalies = detect_ml_anomalies(df, min_amount)
    duplicates = detect_duplicate_transactions(df)
    payment_bursts = detect_repeated_payment_bursts(df)
    
    return {
        "total_transactions_analyzed": int(len(df)),
        "minimum_anomaly_amount": float(min_amount),
        "large_transaction_anomalies": large_transactions,
        "ml_anomalies": ml_anomalies,
        "duplicate_transactions": duplicates,
        "recurring_transactions": detect_recurring_transactions(df),
        "repeated_payment_bursts": payment_bursts,
        "data_warning": (
            "Anomalies are unusual patterns requiring review. "
            "They are not confirmed fraud. Possible duplicates also "
            "require manual verification."
        ),
    }
