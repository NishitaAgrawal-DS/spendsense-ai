# SpendSense AI
### LLM-Assisted Personal Finance Analytics Assistant

SpendSense AI is an AI-powered personal finance analytics application that helps users understand their spending behaviour, monitor budgets, identify unusual transactions, forecast spending patterns, and explore potential savings opportunities.

The application combines machine learning, financial analytics, and a locally hosted Large Language Model (LLM) to provide an interactive, natural-language interface for querying financial transaction data.

## Application Screenshots

### Overview Dashboard
![Overview Dashboard](docs/screenshots/overview.png)

### Spending Analysis
![Spending Analysis](docs/screenshots/spending%20analysis.png)

### Transaction History
![Transaction History](docs/screenshots/transaction%20history.png)

### AI Assistant
![AI Assistant](docs/screenshots/ai-assistant.png)

### Budget and Savings
![Budget and Savings](docs/screenshots/budget-savings.png)

## Key Features

- **Financial Analytics:** Analyse overall spending, category-wise expenditure, monthly trends, and top transactions.
- **Interactive Dashboard:** Explore financial information through interactive charts and visualisations.
- **AI Financial Assistant:** Ask natural-language questions about financial transactions and spending patterns.
- **LLM-Based Tool Selection:** Use Qwen 2.5 3B to interpret user queries and select relevant financial tools.
- **Anomaly Detection:** Identify unusual transactions using configurable thresholds and severity levels.
- **Spending Forecasting:** Forecast monthly spending using a Random Forest regression model.
- **Budget Management:** Create and monitor spending budgets.
- **Savings Recommendations:** Identify potential opportunities to reduce expenditure.
- **Trust-Aware Responses:** Include safeguards for unverified currency, historical forecasts, and anomaly-related fraud claims.

## System Architecture

The application follows a modular architecture:

1. **Frontend:** Streamlit provides the interactive user interface.
2. **Backend:** FastAPI exposes REST endpoints for financial operations.
3. **Database:** SQLite stores transaction and financial information, accessed through SQLAlchemy.
4. **AI Layer:** Ollama runs the Qwen 2.5 3B model locally for natural-language interpretation and tool selection.
5. **Financial Tools:** A registry of eight tools connects user queries to specific financial operations.
6. **Response Generation:** Python executes financial calculations and formats database-grounded responses.

### AI Assistant Workflow

```text
User Query
    |
    v
LLM-Based Tool Selection
    |
    v
Tool Registry
    |
    v
Tool Executor
    |
    v
Financial Services and Database
    |
    v
Deterministic Response Generation
    |
    v
User
```

The LLM selects the appropriate financial tool, while Python handles financial calculations and final response formatting. This separation reduces reliance on the LLM for numerical computations.

## Technology Stack

| Category | Technologies |
|---|---|
| Programming Language | Python |
| Data Processing | Pandas, NumPy |
| Machine Learning | Scikit-learn |
| Backend | FastAPI |
| Database | SQLite, SQLAlchemy |
| Frontend | Streamlit |
| Visualisation | Plotly |
| LLM Runtime | Ollama |
| Language Model | Qwen 2.5 3B |
| Testing | Pytest |

## Machine Learning and Analytics

### Anomaly Detection

Identifies transactions that deviate from expected spending patterns. The implementation includes configurable detection thresholds and anomaly severity levels. Detected anomalies are indicators for manual review, not confirmed fraud.

### Spending Forecasting

Uses a Random Forest Regressor to forecast monthly spending.

The model incorporates:
- Lag features from previous months.
- Rolling spending averages.
- Calendar features such as month and year.

The model was evaluated against Moving Average and Seasonal Naive baselines using rolling validation.

### Financial Insights

Provides category-level spending analysis, monthly summaries, budget utilisation, and potential savings recommendations.

## Evaluation and Testing

The project includes automated tests and dedicated evaluation scripts.

### AI Evaluation Results

| Evaluation Dimension | Passed | Total | Result |
|---|---:|---:|---:|
| Tool Selection | 8 | 8 | 100% |
| Financial Answer Pipeline | 5 | 5 | 100% |
| Targeted Trust Checks | 3 | 3 | 100% |

These results represent performance on predefined evaluation cases, not guaranteed accuracy on unseen user queries.

### Automated Testing

The previous full Pytest run recorded **56 passing tests**.

The tests cover backend APIs, anomaly detection, budget management, and savings recommendations.

Run the evaluation scripts:

```bash
python -m evaluation.evaluator
python -m evaluation.answer_accuracy
python -m evaluation.trust_checks
```

Run the automated test suite:

```bash
python -m pytest -q
```

## Project Structure

```text
spendsense-ai/
│
├── backend/
│   └── app/
│       ├── schemas/
│       ├── services/
│       ├── database.py
│       ├── main.py
│       └── models.py
│
├── frontend/
│   ├── components/
│   ├── api_client.py
│   └── app.py
│
├── evaluation/
│   ├── evaluation_dataset.json
│   ├── evaluator.py
│   ├── answer_accuracy.py
│   ├── trust_checks.py
│   └── evaluation_report.py
│
├── tests/
├── notebooks/
├── data/
│   ├── raw/
│   ├── processed/
│   └── database/
│
├── models/
├── .streamlit/
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.12 or compatible Python version.
- Git.
- Ollama installed locally.
- Sufficient system resources to run the Qwen 2.5 3B model.

### 1. Clone the repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd spendsense-ai
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it:

**Windows PowerShell**

```powershell
.\.venv\Scripts\Activate.ps1
```

**macOS/Linux**

```bash
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Ollama

Install Ollama if it is not already installed.

Download the model:

```bash
ollama pull qwen2.5:3b
```

Ensure Ollama is running before starting the AI assistant.

### 5. Prepare the transaction dataset

The original transaction dataset is not included in this repository.

Obtain the dataset from its original source:

[Original bank transaction dataset](https://prod-dcd-datasets-public-files-eu-west-1.s3.eu-west-1.amazonaws.com/1db174cb-b0fe-44d9-9a88-4e91de02ffd7)

Follow the project's preprocessing workflow to generate the cleaned transaction CSV.

Place the resulting file at:

```text
data/processed/transactions_cleaned.csv
```

The database loader expects this exact path.

### 6. Run the data preprocessing pipeline

After obtaining the original Excel dataset, place it at:

```text
data/raw/laramee26openBankTransactionData.xlsx
```

Run the preprocessing pipeline:

```bash
python -m backend.app.services.data_cleaning
```

The pipeline performs:
- Transaction date conversion and validation.
- Numeric conversion of debit, credit, and balance fields.
- Category and transaction-description standardisation.
- Invalid date and duplicate transaction removal.
- Net cash flow calculation.
- Extraction of date-based features.
- Chronological sorting.

The cleaned dataset is saved to:

```text
data/processed/transactions_cleaned.csv
```

### 7. Generate the SQLite database

Run:

```bash
python -m backend.app.services.load_database
```

The database loader imports the cleaned transactions and creates:

```text
data/database/transactions.db
```

```

The loader creates the database tables and imports the cleaned transaction records.

```
### 8. Configure anomaly detection

The application supports the following environment variable:

```text
SPENDSENSE_MIN_ANOMALY_AMOUNT=10.0
```

The default value is 10.0. Set this variable in your operating-system environment if you need to change the minimum anomaly amount.

Refer to `.env.example` for the configuration variable.

### 9. Start the backend

```bash
uvicorn backend.app.main:app --reload
```

The FastAPI application will be available at:

http://127.0.0.1:8000

### 10. Start the frontend

Open a second terminal, activate the virtual environment, and run:

```bash
streamlit run frontend/app.py
```

## Dataset and Data Considerations

The project was developed using a bank transaction dataset containing approximately 6,567 transactions, covering 2015–2022.

The preprocessing pipeline excludes investment, savings, and account-transfer categories from consumption-spending calculations.

**Important limitations:**
- The dataset's currency has not been independently verified.
- The historical dataset ends in December 2022, with the final month incomplete.
- Forecasts are historical demonstrations, not current spending predictions.
- Anomaly detection does not establish whether a transaction is fraudulent.

The original dataset's redistribution terms should be checked before redistributing copies of the data.

## Current Limitations and Future Improvements

Potential improvements include:

- Expanding the evaluation dataset with unseen and ambiguous queries.
- Improving tool-argument validation and error handling.
- Evaluating natural-language response quality separately.
- Exploring structured LLM tool calling.
- Adding support for additional financial data sources.
- Deploying the application with an appropriate hosting architecture.

## Disclaimer

SpendSense AI is an educational and portfolio project. It is not a banking application or a certified financial advisory service. Its forecasts and recommendations are experimental and should not be treated as professional financial advice.

---

**Built with Python, FastAPI, Streamlit, Machine Learning, and Local LLMs.**