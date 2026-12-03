import pandas as pd

df = pd.read_csv(
    "data/processed/transactions_cleaned.csv"
)

print("Dataset shape:", df.shape)

print("\nMissing values:")
print(df.isnull().sum())

print("\nData types:")
print(df.dtypes)

print("\nSample records:")
print(df.head())

print("\nDate range:")
print(df["Transaction Date"].min())
print(df["Transaction Date"].max())

print("\nTotal debit:", df["Debit Amount"].sum())
print("Total credit:", df["Credit Amount"].sum())
print("Net cash flow:", df["Net Cash Flow"].sum())

print("\nCategory distribution:")
print(df["Category"].value_counts(dropna=False))