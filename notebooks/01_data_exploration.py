import pandas as pd
from pathlib import Path

FILE_PATH = Path("data/raw/laramee26openBankTransactionData.xlsx")
SHEET_NAME = "Anonymized Original with Catego"

def inspect_dataset():
    if not FILE_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {FILE_PATH.resolve()}"
        )

    df = pd.read_excel(
        FILE_PATH,
        sheet_name=SHEET_NAME
    )
    #creating date as date data type
    df["Transaction Date"] = pd.to_datetime(
    df["Transaction Date"],
    dayfirst=True,
    errors="coerce"
   )
    print("\n========== DATASET OVERVIEW ==========")
    print("Shape:", df.shape)  #(6567,10)
    print("Number of rows:", len(df)) 
    print("Number of columns:", len(df.columns))

    print("\n========== COLUMN NAMES ==========")
    print(df.columns.tolist())

    print("\n========== FIRST 5 RECORDS ==========")
    print(df.head())

    print("\n========== DATA TYPES ==========")
    print(df.dtypes)

    print("\n========== MISSING VALUES ==========")
    print(df.isnull().sum())

    print("\n========== DUPLICATE RECORDS ==========")
    print("Duplicate rows:", df.duplicated().sum())

    if "Transaction Number" in df.columns:
        print(
            "Duplicate transaction numbers:",
            df["Transaction Number"].duplicated().sum()
        )

    if "Transaction Date" in df.columns:
        dates = pd.to_datetime(
            df["Transaction Date"],
            errors="coerce",
            dayfirst=True
        )
        print("\n========== DATE RANGE ==========")
        print("Earliest:", dates.min())
        print("Latest:", dates.max())
        print("Invalid dates:", dates.isna().sum())

    if "Category" in df.columns:
        print("\n========== TRANSACTION CATEGORIES ==========")
        print(df["Category"].value_counts(dropna=False))

    if "Transaction Type" in df.columns:
        print("\n========== TRANSACTION TYPES ==========")
        print(df["Transaction Type"].value_counts(dropna=False))

if __name__ == "__main__":
    inspect_dataset()
