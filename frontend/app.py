
import streamlit as st
import pandas as pd
import time
from datetime import date
from api_client import (
    get_summary,
    get_categories,
    get_monthly_spending,
    get_top_transactions,
    get_transactions,
    ask_ai_assistant,
    save_budget,
    get_budget_overview,
    delete_budget
)

from components.charts import (
    show_monthly_chart,
    show_category_chart
)


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="SpendSense AI",
    page_icon="S",
    layout="wide",
    initial_sidebar_state="expanded"
)


# --------------------------------------------------
# CUSTOM STYLING
# --------------------------------------------------

st.markdown("""
<style>

.stApp {
    background-color: #F7F9F8;
}

[data-testid="stSidebar"] {
    background-color: #FFFFFF;
    border-right: 1px solid #E5EAE8;
}

h1, h2, h3 {
    color: #24332F;
}

p, label {
    color: #52615C;
}

.metric-card {
    background-color: #FFFFFF;
    border: 1px solid #E5EAE8;
    border-radius: 12px;
    padding: 20px;
}

.metric-label {
    color: #697873;
    font-size: 14px;
}

.metric-value {
    color: #24332F;
    font-size: 26px;
    font-weight: 600;
}

div[data-testid="stMetric"] {
    background-color: #FFFFFF;
    border: 1px solid #E5EAE8;
    padding: 18px;
    border-radius: 12px;
}

.stButton button {
    border-radius: 8px;
}

</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# SIDEBAR NAVIGATION
# --------------------------------------------------

st.sidebar.title("SpendSense AI")
st.sidebar.caption("Personal Finance Assistant")

st.sidebar.divider()

page = st.sidebar.radio(
    "Navigation",
    [
        "Overview",
        "Spending Analytics",
        "Transactions",
        "AI Assistant",
        "Budget & Savings"
    ]
)

st.sidebar.divider()

st.sidebar.caption(
    "Financial analytics made simple."
)


# --------------------------------------------------
# FETCH DATA
# --------------------------------------------------

@st.cache_data(ttl=60)
def load_dashboard_data():
    return {
        "summary": get_summary(),
        "categories": get_categories(),
        "monthly": get_monthly_spending(),
        "transactions": get_top_transactions()
    }


try:
    data = load_dashboard_data()

    summary = data["summary"]
    categories = data["categories"]
    monthly_data = data["monthly"]
    top_transactions = data["transactions"]

except RuntimeError as error:
    st.error(str(error))
    st.info(
        "Start FastAPI in another terminal using: "
        "uvicorn backend.app.main:app --reload"
    )
    st.stop()


# --------------------------------------------------
# PAGE: OVERVIEW
# --------------------------------------------------

if page == "Overview":

    st.title("Financial Overview")

    st.caption(
        "Understand your financial activity at a glance."
    )

    st.info(
        "Historical dataset: January 2015 – November 2022. "
        "Currency has not been verified."
    )

    st.divider()

    st.subheader("Your Financial Summary")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Transactions",
        f"{summary['total_transactions']:,}"
    )

    col2.metric(
        "Total Debits",
        f"{summary['total_debits']:,.2f}"
    )

    col3.metric(
        "Total Credits",
        f"{summary['total_credits']:,.2f}"
    )

    col4.metric(
        "Net Cash Flow",
        f"{summary['net_cash_flow']:,.2f}"
    )

    st.divider()

    st.subheader("Monthly Financial Activity")

    show_monthly_chart(monthly_data)

    st.divider()

    st.subheader("Spending by Category")

    show_category_chart(categories)


# --------------------------------------------------
# PAGE: SPENDING ANALYTICS
# --------------------------------------------------


elif page == "Spending Analytics":

    st.title("Spending Analytics")

    st.caption(
        "Explore your monthly financial activity "
        "and spending categories."
    )

    st.info(
        "Historical recorded debits include investments "
        "and account transfers. Currency is unverified."
    )

    # Monthly analysis
    if monthly_data:

        monthly_df = pd.DataFrame(monthly_data)

        available_years = sorted(
            monthly_df["year"].astype(int).unique().tolist()
        )

        selected_year = st.selectbox(
            "Select Year",
            ["All Years"] + available_years,
            key="analytics_year"
        )

        if selected_year != "All Years":
            filtered_monthly = monthly_df[
                monthly_df["year"] == selected_year
            ]
        else:
            filtered_monthly = monthly_df

        st.subheader("Monthly Financial Activity")

        show_monthly_chart(
            filtered_monthly.to_dict("records")
        )

    st.divider()

    # Category analysis
    st.subheader("Category Insights")

    if categories:

        category_df = pd.DataFrame(categories)

        category_df = category_df.sort_values(
            "total_debit",
            ascending=False
        )

        # Category selector
        selected_category = st.selectbox(
            "Choose a category",
            ["All Categories"] +
            category_df["category"].tolist(),
            key="selected_category"
        )

        # Filter selected category
        if selected_category != "All Categories":

            selected_data = category_df[
                category_df["category"] == selected_category
            ]

        else:
            selected_data = category_df

        # Summary metrics
        total_debit = selected_data["total_debit"].sum()
        transaction_count = selected_data["transaction_count"].sum()

        col1, col2 = st.columns(2)

        col1.metric(
            "Recorded Debits",
            f"{total_debit:,.2f}"
        )

        col2.metric(
            "Transaction Count",
            f"{transaction_count:,}"
        )

        st.divider()

        # Category chart
        st.subheader("Top Spending Categories")

        if selected_category == "All Categories":
            show_category_chart(categories)
        else:
            show_category_chart(
                selected_data.to_dict("records")
            )

        st.divider()

        # Category table
        st.subheader("Category Details")

        st.dataframe(
            selected_data,
            width="stretch",
            hide_index=True
        )

    else:
        st.info("No category data available.")


# --------------------------------------------------
# PAGE: TRANSACTIONS
# --------------------------------------------------


elif page == "Transactions":

    st.title("Transaction History")

    st.caption(
        "Search, filter and explore your financial transactions."
    )

    # Filters
    col1, col2 = st.columns(2)

    with col1:
        search_query = st.text_input(
            "Search transactions",
            placeholder="Merchant or transaction number"
        )

    with col2:
        category_options = ["All Categories"] + sorted(
            [item["category"] for item in categories]
        )

        selected_category = st.selectbox(
            "Category",
            category_options
        )

    col3, col4 = st.columns(2)

    with col3:
        transaction_type = st.selectbox(
            "Transaction Type",
            ["All", "Debit", "Credit"]
        )

    with col4:
        page_size = st.selectbox(
            "Records per page",
            [10, 20, 50, 100],
            index=1
        )

    # Date filters
    with st.expander("Filter by date"):
        date_col1, date_col2 = st.columns(2)

        with date_col1:
            start_date = st.date_input(
                "Start date",
                value=None
            )

        with date_col2:
            end_date = st.date_input(
                "End date",
                value=None
            )

    st.divider()

        # Reset pagination when filters change
    filter_signature = (
        search_query,
        selected_category,
        transaction_type,
        start_date,
        end_date,
        page_size
    )

    if (
        "transaction_filters" not in st.session_state
        or st.session_state.transaction_filters != filter_signature
    ):
        st.session_state.transaction_page = 1
        st.session_state.transaction_filters = filter_signature

    if "transaction_page" not in st.session_state:
        st.session_state.transaction_page = 1

    # Fetch transactions
    try:
        result = get_transactions(
            search=search_query,
            category=selected_category,
            transaction_type=transaction_type.lower(),
            start_date=start_date,
            end_date=end_date,
            page=st.session_state.transaction_page,
            page_size=page_size
        )

    except RuntimeError as error:
        st.error(str(error))
        st.stop()

    total_records = result["total_records"]
    total_pages = result["total_pages"]

    # Summary
    st.subheader("Transaction Summary")

    metric1, metric2, metric3 = st.columns(3)

    metric1.metric(
        "Matching Transactions",
        f"{total_records:,}"
    )

    metric2.metric(
        "Total Debits",
        f"{result['total_debits']:,.2f}"
    )

    metric3.metric(
        "Total Credits",
        f"{result['total_credits']:,.2f}"
    )

    st.divider()

    # Transaction table
    st.subheader("Transaction Details")

    if result["transactions"]:

        transaction_df = pd.DataFrame(
            result["transactions"]
        )

        transaction_df["date"] = pd.to_datetime(
            transaction_df["date"]
        ).dt.strftime("%d %b %Y")

        transaction_df = transaction_df.rename(
            columns={
                "transaction_number": "Transaction Number",
                "date": "Date",
                "description": "Description",
                "category": "Category",
                "transaction_type": "Type",
                "debit_amount": "Debit Amount",
                "credit_amount": "Credit Amount",
                "balance": "Balance"
            }
        )

        display_columns = [
            "Transaction Number",
            "Date",
            "Description",
            "Category",
            "Type",
            "Debit Amount",
            "Credit Amount",
            "Balance"
        ]

        st.dataframe(
            transaction_df[display_columns],
            width="stretch",
            hide_index=True
        )

    else:
        st.info("No transactions match your selected filters.")

    # Pagination
    st.divider()

    if total_pages > 0:

        st.caption(
            f"Page {st.session_state.transaction_page} "
            f"of {total_pages}"
        )

        previous_col, page_col, next_col = st.columns(
            [1, 2, 1]
        )

        with previous_col:
            if st.button(
                "Previous",
                disabled=st.session_state.transaction_page <= 1
            ):
                st.session_state.transaction_page -= 1
                st.rerun()

        with page_col:
            st.caption(
                f"{total_records:,} matching transactions"
            )

        with next_col:
            if st.button(
                "Next",
                disabled=st.session_state.transaction_page >= total_pages
            ):
                st.session_state.transaction_page += 1
                st.rerun()


# --------------------------------------------------
# PAGE: AI ASSISTANT
# --------------------------------------------------

elif page == "AI Assistant":

    st.title("SpendSense AI Assistant")

    st.caption(
        "Ask questions about your financial activity "
        "in simple, everyday language."
    )

    st.info(
        "This assistant analyses your historical transaction "
        "data. Your dataset ends in December 2022, and its "
        "currency has not been verified."
    )

    # Suggested questions
    st.subheader("Try asking")

    suggestions = [
        "Show me my financial summary.",
        "Which category has the highest recorded debits?",
        "What are my savings recommendations?",
        "Show me my spending forecast.",
        "Are there any unusual transactions?"
    ]

    suggestion_cols = st.columns(2)

    for index, question in enumerate(suggestions):

        with suggestion_cols[index % 2]:

            if st.button(
                question,
                key=f"suggestion_{index}",
                width="stretch"
            ):
                st.session_state.pending_question = question

    st.divider()

    st.subheader("Financial Chat")

    # Initialise conversation history
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    # Display previous messages
    for message in st.session_state.chat_history:

        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # Handle suggested questions
    pending_question = st.session_state.pop(
        "pending_question",
        None
    )

    # Chat input
    user_question = st.chat_input(
        "Ask something about your finances..."
    )

    question = pending_question or user_question

    if question:

        # Store user message
        st.session_state.chat_history.append({
            "role": "user",
            "content": question
        })

        with st.chat_message("user"):
            st.markdown(question)

        # Generate AI response
        with st.chat_message("assistant"):

            with st.spinner("Analysing your financial data..."):

                try:
                    
                    start_time = time.time()

                    result = ask_ai_assistant(question)

                    response_time = time.time() - start_time

                    st.caption(f"Response generated in {response_time:.2f} seconds")

                    if result.get("status") == "success":

                        answer = result.get(
                            "response",
                            "No response was generated."
                        )

                    else:

                        answer = result.get(
                            "error",
                            "Unable to process this question."
                        )

                    st.markdown(answer)

                except RuntimeError as error:

                    answer = str(error)
                    st.error(answer)

        # Store assistant response
        st.session_state.chat_history.append({
            "role": "assistant",
            "content": answer
        })

    # Clear conversation
    if st.session_state.chat_history:

        if st.button(
            "Clear conversation",
            key="clear_chat"
        ):
            st.session_state.chat_history = []
            st.rerun()


# --------------------------------------------------
# PAGE: BUDGET & SAVINGS
# --------------------------------------------------


elif page == "Budget & Savings":

    st.title("Budget & Savings")

    st.caption(
        "Plan your monthly budgets and manage your spending goals."
    )

    st.info(
        "You can create budgets for current and upcoming months. "
        "Future budgets show planned limits, not actual spending."
    )

    st.divider()

    # --------------------------------------------------
    # INITIALISE EDIT STATE
    # --------------------------------------------------

    if "editing_budget" not in st.session_state:
        st.session_state.editing_budget = None

    if "load_budget_for_edit" not in st.session_state:
        st.session_state.load_budget_for_edit = False

    # Load selected budget values before creating widgets
    if st.session_state.load_budget_for_edit:
        budget_to_edit = st.session_state.editing_budget

        st.session_state["budget_year"] = budget_to_edit["year"]
        st.session_state["budget_month"] = [
            "January", "February", "March", "April",
            "May", "June", "July", "August",
            "September", "October", "November", "December"
        ][budget_to_edit["month"] - 1]

        st.session_state["budget_category"] = budget_to_edit["category"]
        st.session_state["budget_limit"] = float(
            budget_to_edit["monthly_limit"]
        )

        st.session_state.load_budget_for_edit = False

    # --------------------------------------------------
    # CREATE OR UPDATE BUDGET
    # --------------------------------------------------

    st.subheader("Create or Update a Monthly Budget")

    current_date = date.today()

    month_names = [
        "January", "February", "March", "April",
        "May", "June", "July", "August",
        "September", "October", "November", "December"
    ]

    col1, col2 = st.columns(2)

    with col1:
        selected_year = st.selectbox(
            "Select Year",
            list(range(current_date.year, current_date.year + 4)),
            key="budget_year"
        )

    with col2:
        selected_month_name = st.selectbox(
            "Select Month",
            month_names,
            index=current_date.month - 1,
            key="budget_month"
        )

        selected_month = month_names.index(selected_month_name) + 1

    excluded_categories = {
        "Investment",
        "Account transfer",
        "Savings",
        "Supplementary Income"
    }

    budget_categories = sorted([
        item["category"]
        for item in categories
        if item["category"] not in excluded_categories
    ])

    editing_budget = st.session_state.editing_budget

    if budget_categories:

        selected_budget_category = st.selectbox(
            "Choose Spending Category",
            budget_categories,
            key="budget_category"
        )

        monthly_limit = st.number_input(
            "Monthly Budget Limit",
            min_value=0.01,
            value=500.0,
            step=50.0,
            format="%.2f",
            key="budget_limit"
        )

        if editing_budget:
            st.info(
                f"Editing {editing_budget['category']} budget "
                f"for {month_names[editing_budget['month'] - 1]} "
                f"{editing_budget['year']}."
            )

        col1, col2 = st.columns(2)

        with col1:
            if st.button(
                "Save Changes" if editing_budget else "Save Budget",
                type="primary",
                width="stretch"
            ):
                try:
                    save_budget(
                        category=selected_budget_category,
                        monthly_limit=monthly_limit,
                        year=selected_year,
                        month=selected_month
                    )

                    st.session_state.editing_budget = None

                    st.success(
                        f"Budget saved for {selected_budget_category} "
                        f"— {selected_month_name} {selected_year}."
                    )

                except RuntimeError as error:
                    st.error(str(error))

        with col2:
            if editing_budget:
                if st.button("Cancel Edit", width="stretch"):
                    st.session_state.editing_budget = None
                    st.rerun()

    else:
        st.warning("No spending categories are available.")

    st.divider()

    # --------------------------------------------------
    # MONTHLY BUDGET OVERVIEW AND MANAGEMENT
    # --------------------------------------------------

    st.subheader("Monthly Budget Overview")

    st.caption(
        "Edit an existing budget or delete it using the controls below."
    )

    try:
        budget_data = get_budget_overview(
            selected_year,
            selected_month
        )

        categories_data = budget_data.get("categories", [])

        if not categories_data:
            st.info("No budgets defined for this month.")

        else:
            st.markdown("**Manage Existing Budgets**")

            for item in categories_data:

                category = item["category"]
                budget_amount = item["monthly_limit"]

                col1, col2, col3, col4 = st.columns([3, 2, 1, 1])

                with col1:
                    st.write(f"**{category}**")

                with col2:
                    st.write(f"Budget: {budget_amount:,.2f}")

                with col3:
                    if st.button(
                        "Edit",
                        key=f"edit_{selected_year}_{selected_month}_{category}",
                        width="stretch"
                    ):
                        st.session_state.editing_budget = {
                            "category": category,
                            "monthly_limit": budget_amount,
                            "year": selected_year,
                            "month": selected_month
                        }

                        st.session_state.load_budget_for_edit = True
                        st.rerun()

                with col4:
                    if st.button(
                        "Delete",
                        key=f"delete_{selected_year}_{selected_month}_{category}",
                        width="stretch"
                    ):
                        try:
                            delete_budget(
                                category=category,
                                year=selected_year,
                                month=selected_month
                            )

                            st.session_state.editing_budget = None
                            st.success(f"{category} budget deleted.")
                            st.rerun()

                        except RuntimeError as error:
                            st.error(str(error))

        st.divider()

        # --------------------------------------------------
        # TRANSACTION DATA COVERAGE
        # --------------------------------------------------

        data_coverage_end = date(2022, 12, 7)

        selected_period = (selected_year, selected_month)

        coverage_period = (
            data_coverage_end.year,
            data_coverage_end.month
        )

        if categories_data:

            if selected_period > coverage_period:

                st.info(
                    f"This is a planned budget for {selected_month_name} "
                    f"{selected_year}. Transaction data is currently "
                    f"available only through "
                    f"{data_coverage_end.strftime('%d %B %Y')}."
                )

                total_budget = budget_data.get("total_budget", 0)

                st.metric(
                    "Total Planned Budget",
                    f"{total_budget:,.2f}"
                )

                st.subheader("Planned Category Budgets")

                for item in categories_data:
                    st.markdown(f"**{item['category']}**")

                    st.metric(
                        "Monthly Budget Limit",
                        f"{item['monthly_limit']:,.2f}"
                    )

            else:

                if selected_period == coverage_period:
                    st.warning(
                        "Transaction data for December 2022 is partial. "
                        "Actual spending and remaining budget may be incomplete."
                    )

                total_budget = budget_data.get("total_budget", 0)
                total_spending = budget_data.get("total_spending", 0)
                remaining_budget = budget_data.get("remaining_budget", 0)

                col1, col2, col3 = st.columns(3)

                col1.metric(
                    "Total Planned Budget",
                    f"{total_budget:,.2f}"
                )

                col2.metric(
                    "Recorded Spending",
                    f"{total_spending:,.2f}"
                )

                col3.metric(
                    "Remaining Budget",
                    f"{remaining_budget:,.2f}"
                )

                st.divider()

                st.subheader("Category-wise Budget")

                for item in categories_data:

                    category = item["category"]
                    limit = item["monthly_limit"]
                    actual = item["actual_spending"]
                    remaining = item["remaining_budget"]
                    utilization = item["utilization_percentage"]

                    st.markdown(f"**{category}**")

                    col1, col2, col3 = st.columns(3)

                    col1.metric("Budget", f"{limit:,.2f}")
                    col2.metric("Recorded Spending", f"{actual:,.2f}")
                    col3.metric("Remaining", f"{remaining:,.2f}")

                    progress = min(max(utilization / 100, 0), 1)

                    st.progress(progress)

                    st.caption(
                        f"Budget utilization: {utilization:.1f}%"
                    )

                    st.divider()

    except RuntimeError as error:
        st.error(str(error))

