
import pandas as pd
from pathlib import Path


RAW_FILE = Path("data/raw/laramee26openBankTransactionData.xlsx")
PROCESSED_DIR = Path("data/processed")

SHEET_NAME = "Anonymized Original with Catego"


def load_raw_data():
    """Load the original transaction workbook."""

    if not RAW_FILE.exists():
        raise FileNotFoundError(
            f"Dataset not found: {RAW_FILE.resolve()}"
        )

    df = pd.read_excel(
        RAW_FILE,
        sheet_name=SHEET_NAME
    )

    return df


def clean_transactions(df):
    """Clean and validate transaction records."""

    df = df.copy()

    # Standardise column names
    df.columns = df.columns.str.strip()

    # Convert transaction dates
    df["Transaction Date"] = pd.to_datetime(
        df["Transaction Date"],
        dayfirst=True,
        errors="coerce"
    )

    # Convert financial columns to numeric
    amount_columns = [
        "Debit Amount",
        "Credit Amount",
        "Balance"
    ]

    for column in amount_columns:
        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

    # Standardise category text without inventing categories
    df["Category"] = (
        df["Category"]
        .astype("string")
        .str.strip()
        .str.replace(r"\s+", " ", regex=True)
    )

    df["Category"] = df["Category"].replace(
        {"": pd.NA}
    )

    # Clean descriptions
    df["Transaction Description"] = (
        df["Transaction Description"]
        .astype("string")
        .str.strip()
        .str.replace(r"\s+", " ", regex=True)
    )

    # Remove rows without a valid transaction date
    invalid_dates = df["Transaction Date"].isna().sum()
    df = df.dropna(subset=["Transaction Date"])

    # Remove duplicate transaction identifiers
    duplicate_ids = df["Transaction Number"].duplicated().sum()
    df = df.drop_duplicates(
        subset=["Transaction Number"],
        keep="first"
    )

    # Create explicit transaction amounts
    df["Debit Amount"] = df["Debit Amount"].fillna(0)
    df["Credit Amount"] = df["Credit Amount"].fillna(0)

    # Create separate financial indicators
    df["Net Cash Flow"] = (
        df["Credit Amount"] - df["Debit Amount"]
    )

    # Add date-based features
    df["Year"] = df["Transaction Date"].dt.year
    df["Month"] = df["Transaction Date"].dt.month
    df["Month Name"] = df["Transaction Date"].dt.month_name()
    df["Day of Week"] = df["Transaction Date"].dt.day_name()

    # Preserve the source dataset
    df["Source Dataset"] = "MoneyData"

    # Sort transactions chronologically
    df = df.sort_values(
        "Transaction Date"
    ).reset_index(drop=True)

    print("\nCleaning report")
    print("------------------------")
    print("Invalid dates removed:", invalid_dates)
    print("Duplicate transaction IDs removed:", duplicate_ids)
    print("Remaining transactions:", len(df))

    return df


def save_processed_data(df):
    """Save cleaned transactions as a CSV file."""

    PROCESSED_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    output_file = PROCESSED_DIR / "transactions_cleaned.csv"

    df.to_csv(
        output_file,
        index=False
    )

    print("\nCleaned dataset saved to:", output_file.resolve())


def run_pipeline():
    """Execute the complete data-cleaning pipeline."""

    raw_df = load_raw_data()

    print("Original dataset shape:", raw_df.shape)

    cleaned_df = clean_transactions(raw_df)

    print("Cleaned dataset shape:", cleaned_df.shape)

    save_processed_data(cleaned_df)

    return cleaned_df


if __name__ == "__main__":
    run_pipeline()
