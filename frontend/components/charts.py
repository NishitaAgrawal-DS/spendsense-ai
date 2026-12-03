
import pandas as pd
import plotly.express as px
import streamlit as st


# Consistent dashboard colours
TEAL = "#4F8F83"
BLUE = "#8BB9D9"
TEXT = "#24332F"
GRID = "#E5EAE8"


def apply_chart_layout(fig, height=380):

    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(
            family="Arial",
            color=TEXT,
            size=12
        ),
        margin=dict(
            l=20,
            r=20,
            t=55,
            b=35
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0
        ),
        hoverlabel=dict(
            bgcolor="white",
            font_color=TEXT
        )
    )

    fig.update_xaxes(
        showgrid=False,
        linecolor=GRID
    )

    fig.update_yaxes(
        showgrid=True,
        gridcolor=GRID,
        zeroline=False
    )

    return fig


def show_monthly_chart(monthly_data):

    if not monthly_data:
        st.info("No monthly transaction data available.")
        return

    df = pd.DataFrame(monthly_data)

    required_columns = {
        "month_label",
        "total_debits",
        "total_credits"
    }

    if not required_columns.issubset(df.columns):
        st.warning("Monthly data is missing required fields.")
        return

    df = df.sort_values("month_label")

    chart_df = df.melt(
        id_vars=["month_label"],
        value_vars=["total_debits", "total_credits"],
        var_name="Transaction Type",
        value_name="Amount"
    )

    chart_df["Transaction Type"] = chart_df[
        "Transaction Type"
    ].map({
        "total_debits": "Debits",
        "total_credits": "Credits"
    })

    fig = px.line(
        chart_df,
        x="month_label",
        y="Amount",
        color="Transaction Type",
        markers=False,
        color_discrete_map={
            "Debits": TEAL,
            "Credits": BLUE
        },
        title="Monthly Debits and Credits",
        labels={
            "month_label": "Month",
            "Amount": "Amount",
            "Transaction Type": " "
        }
    )

    fig.update_traces(
        line=dict(width=2.5),
        hovertemplate=(
            "%{x}<br>"
            "%{fullData.name}: %{y:,.2f}"
            "<extra></extra>"
        )
    )

    fig = apply_chart_layout(fig)

    st.plotly_chart(
        fig,
        use_container_width=True
    )


def show_category_chart(category_data):

    if not category_data:
        st.info("No category data available.")
        return

    df = pd.DataFrame(category_data)

    required_columns = {
        "category",
        "total_debit"
    }

    if not required_columns.issubset(df.columns):
        st.warning("Category data is missing required fields.")
        return

    df = df.sort_values(
        "total_debit",
        ascending=False
    ).head(10)

    df = df.sort_values(
        "total_debit",
        ascending=True
    )

    fig = px.bar(
        df,
        x="total_debit",
        y="category",
        orientation="h",
        text="total_debit",
        color_discrete_sequence=[TEAL],
        title="Top 10 Categories by Recorded Debits",
        labels={
            "total_debit": "Recorded Debits",
            "category": "Category"
        }
    )

    fig.update_traces(
        texttemplate="%{text:,.0f}",
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "%{y}<br>"
            "Recorded debits: %{x:,.2f}"
            "<extra></extra>"
        )
    )

    fig.update_layout(
        showlegend=False
    )

    fig = apply_chart_layout(
        fig,
        height=430
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )
