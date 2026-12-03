
import pandas as pd

from backend.app.database import Base, engine, SessionLocal
from backend.app.models import Transaction


CSV_PATH = "data/processed/transactions_cleaned.csv"


def load_transactions():

    print("Starting database loader...")

    # Load the cleaned CSV
    try:
        df = pd.read_csv(CSV_PATH)
    except FileNotFoundError:
        raise FileNotFoundError(
            f"Cleaned CSV not found: {CSV_PATH}"
        )

    print("CSV loaded successfully:", df.shape)

    # Convert transaction dates
    df["Transaction Date"] = pd.to_datetime(
        df["Transaction Date"],
        errors="coerce"
    )

    df = df.dropna(subset=["Transaction Date"])

    # Create database tables
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    try:
        # Remove previous MoneyData imports
        db.query(Transaction).filter(
            Transaction.source_dataset == "MoneyData"
        ).delete(synchronize_session=False)

        records = []

        for _, row in df.iterrows():

            records.append(
                Transaction(
                    transaction_number=(
                        str(row["Transaction Number"])
                        if pd.notna(row["Transaction Number"])
                        else None
                    ),

                    transaction_date=row["Transaction Date"].to_pydatetime(),

                    transaction_type=(
                        str(row["Transaction Type"])
                        if pd.notna(row["Transaction Type"])
                        else None
                    ),

                    description=(
                        str(row["Transaction Description"])
                        if pd.notna(row["Transaction Description"])
                        else None
                    ),

                    debit_amount=float(row["Debit Amount"]),
                    credit_amount=float(row["Credit Amount"]),

                    balance=(
                        float(row["Balance"])
                        if pd.notna(row["Balance"])
                        else None
                    ),

                    category=(
                        str(row["Category"])
                        if pd.notna(row["Category"])
                        else None
                    ),

                    location_city=(
                        str(row["Location City"])
                        if pd.notna(row["Location City"])
                        else None
                    ),

                    location_country=(
                        str(row["Location Country"])
                        if pd.notna(row["Location Country"])
                        else None
                    ),

                    net_cash_flow=float(row["Net Cash Flow"]),
                    year=int(row["Year"]),
                    month=int(row["Month"]),
                    source_dataset="MoneyData"
                )
            )

        db.add_all(records)
        db.commit()

        print("\nDatabase import successful!")
        print("Records imported:", len(records))

        total = db.query(Transaction).count()
        print("Total database records:", total)

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    load_transactions()
