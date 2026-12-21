"""
app.py
------
SpendWise - Personal Expense Analyzer (Streamlit UI).

Run with:  streamlit run app.py
"""

import html
import re
from datetime import date

import pandas as pd
import streamlit as st

import analytics as an
import database as db

# ------------------------------------------------------------------ setup
st.set_page_config(
    page_title="SpendWise",
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded",
)

try:
    db.init_db()  # creates the database and table on first run
except Exception as error:  # pragma: no cover
    st.error(f"Could not start the database: {error}")
    st.stop()

CUSTOM_CSS = """
<style>
html, body, [class*="css"] { font-family: 'Inter', 'Segoe UI', Arial, sans-serif; }
.block-container { padding-top: 2rem; padding-bottom: 3rem; max-width: 1200px; }

.page-title { font-size: 1.9rem; font-weight: 700; margin-bottom: 0.1rem; }
.page-subtitle { color: #64748B; margin-bottom: 1.4rem; }

.metric-card {
    background: linear-gradient(135deg, #4F46E5 0%, #7C3AED 100%);
    color: white; border-radius: 16px; padding: 1.2rem 1.3rem;
    box-shadow: 0 6px 18px rgba(79, 70, 229, 0.25);
}
.metric-card.green  { background: linear-gradient(135deg, #059669 0%, #10B981 100%); box-shadow: 0 6px 18px rgba(5,150,105,.25); }
.metric-card.orange { background: linear-gradient(135deg, #D97706 0%, #F59E0B 100%); box-shadow: 0 6px 18px rgba(217,119,6,.25); }
.metric-card.blue   { background: linear-gradient(135deg, #0284C7 0%, #38BDF8 100%); box-shadow: 0 6px 18px rgba(2,132,199,.25); }
.metric-label { font-size: 0.85rem; opacity: 0.9; letter-spacing: 0.03em; }
.metric-value { font-size: 1.7rem; font-weight: 700; margin-top: 0.2rem; }

.insight-card {
    border: 1px solid rgba(148,163,184,0.35); border-left: 5px solid #4F46E5;
    border-radius: 12px; padding: 0.9rem 1.1rem; margin-bottom: 0.8rem;
}
.insight-title { font-weight: 600; font-size: 0.95rem; margin-bottom: 0.2rem; }

.highlight-box {
    background: rgba(79, 70, 229, 0.10); border: 1px solid rgba(79, 70, 229, 0.35);
    border-radius: 12px; padding: 0.9rem 1.2rem; margin-bottom: 1rem;
}
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


# ---------------------------------------------------------------- helpers
def page_header(title, subtitle):
    st.markdown(f'<div class="page-title">{title}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="page-subtitle">{subtitle}</div>', unsafe_allow_html=True)


def metric_card(label, value, style=""):
    st.markdown(
        f'<div class="metric-card {style}">'
        f'<div class="metric-label">{label}</div>'
        f'<div class="metric-value">{value}</div></div>',
        unsafe_allow_html=True,
    )


def show_result(success, message):
    """Show a green or red message depending on the result."""
    if success:
        st.success(message)
    else:
        st.error(message)


def empty_state():
    st.info(
        "No expenses yet. Go to **Add Expense** to record your first one, "
        "or load sample data from **Settings**."
    )


def prepare_table(df):
    """Make a DataFrame display-friendly (formatted date, no id column)."""
    table = df.copy()
    table["expense_date"] = table["expense_date"].dt.strftime("%d %b %Y")
    table = table.rename(columns={
        "expense_date": "Date", "category": "Category", "amount": "Amount",
        "description": "Description", "payment_method": "Payment",
    })
    return table[["Date", "Category", "Description", "Payment", "Amount"]]


AMOUNT_COLUMN = st.column_config.NumberColumn("Amount", format="₹%.2f")


# ------------------------------------------------------------------ pages
def dashboard_page():
    page_header("Dashboard", "A quick overview of your spending.")
    df = db.get_all_expenses()
    if df.empty:
        empty_state()
        return

    m = an.calculate_metrics(df)
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        metric_card("TOTAL EXPENSES", an.format_inr(m["total"]))
    with c2:
        metric_card("THIS MONTH", an.format_inr(m["month_total"]), "green")
    with c3:
        metric_card("TRANSACTIONS", f"{m['count']:,}", "orange")
    with c4:
        metric_card("AVG DAILY SPENDING", an.format_inr(m["avg_daily"]), "blue")

    st.write("")
    st.subheader("Recent Transactions")
    recent = prepare_table(df.head(10))
    st.dataframe(
        recent, hide_index=True, width="stretch",
        column_config={"Amount": AMOUNT_COLUMN},
    )


def add_expense_page():
    page_header("Add Expense", "Record a new transaction.")

    with st.form("add_expense_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            amount = st.number_input(
                "Amount (₹)", min_value=0.0, max_value=10_000_000.0,
                value=0.0, step=10.0, format="%.2f",
            )
            category = st.selectbox("Category", db.CATEGORIES)
        with col2:
            expense_date = st.date_input("Date", value=date.today(), max_value=date.today())
            payment_method = st.selectbox("Payment method", db.PAYMENT_METHODS, index=1)

        description = st.text_input("Description (optional)", max_chars=200,
                                    placeholder="e.g. Lunch with friends")
        submitted = st.form_submit_button("Save Expense", type="primary")

    if submitted:
        success, message = db.add_expense(
            amount, category, expense_date, description, payment_method
        )
        show_result(success, message)
        if success:
            st.toast("Expense saved ✅")


def history_page():
    page_header("Expense History", "Search, filter, edit or delete your transactions.")
    df = db.get_all_expenses()
    if df.empty:
        empty_state()
        return

    # ---- filters
    min_date = df["expense_date"].min().date()
    max_date = max(df["expense_date"].max().date(), date.today())

    f1, f2 = st.columns([1, 1])
    with f1:
        chosen_categories = st.multiselect("Category", db.CATEGORIES, placeholder="All categories")
    with f2:
        date_range = st.date_input(
            "Date range", value=(min_date, max_date),
            min_value=min_date, max_value=max_date,
        )

    filtered = df.copy()
    if chosen_categories:
        filtered = filtered[filtered["category"].isin(chosen_categories)]
    # date_input returns a tuple of 2 only after both dates are picked
    if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
        start, end = date_range
        filtered = filtered[
            (filtered["expense_date"] >= pd.Timestamp(start))
            & (filtered["expense_date"] <= pd.Timestamp(end))
        ]

    st.caption(
        f"Showing **{len(filtered)}** of {len(df)} transactions · "
        f"Total: **{an.format_inr(filtered['amount'].sum())}**"
    )

    if filtered.empty:
        st.warning("No transactions match your filters.")
        return

    st.dataframe(
        prepare_table(filtered), hide_index=True, width="stretch",
        column_config={"Amount": AMOUNT_COLUMN},
    )

    st.download_button(
        "⬇️ Download as CSV",
        data=prepare_table(filtered).to_csv(index=False).encode("utf-8"),
        file_name="spendwise_expenses.csv",
        mime="text/csv",
    )

    # ---- edit / delete a single transaction
    st.divider()
    st.subheader("Edit or Delete a Transaction")

    labels = {
        int(row.id): (
            f"{row.expense_date.strftime('%d %b %Y')} · {row.category} · "
            f"{an.format_inr(row.amount)}"
            + (f" · {row.description[:30]}" if row.description else "")
        )
        for row in filtered.itertuples()
    }
    selected_id = st.selectbox(
        "Choose a transaction", options=list(labels.keys()),
        format_func=lambda i: labels[i],
    )
    row = df[df["id"] == selected_id].iloc[0]

    edit_tab, delete_tab = st.tabs(["✏️ Edit", "🗑️ Delete"])

    with edit_tab:
        # The key includes the id so the form resets when you pick another row.
        with st.form(f"edit_form_{selected_id}"):
            e1, e2 = st.columns(2)
            with e1:
                new_amount = st.number_input(
                    "Amount (₹)", min_value=0.0, max_value=10_000_000.0,
                    value=float(row["amount"]), step=10.0, format="%.2f",
                )
                new_category = st.selectbox(
                    "Category", db.CATEGORIES,
                    index=db.CATEGORIES.index(row["category"])
                    if row["category"] in db.CATEGORIES else len(db.CATEGORIES) - 1,
                )
            with e2:
                new_date = st.date_input(
                    "Date", value=row["expense_date"].date(), max_value=date.today()
                )
                new_payment = st.selectbox(
                    "Payment method", db.PAYMENT_METHODS,
                    index=db.PAYMENT_METHODS.index(row["payment_method"])
                    if row["payment_method"] in db.PAYMENT_METHODS else len(db.PAYMENT_METHODS) - 1,
                )
            new_description = st.text_input("Description", value=row["description"] or "", max_chars=200)
            save_clicked = st.form_submit_button("Save Changes", type="primary")

        if save_clicked:
            success, message = db.update_expense(
                selected_id, new_amount, new_category, new_date, new_description, new_payment
            )
            show_result(success, message)
            if success:
                st.rerun()

    with delete_tab:
        st.warning("Deleting a transaction cannot be undone.")
        confirm = st.checkbox("Yes, I want to delete this transaction", key=f"confirm_{selected_id}")
        if st.button("Delete Transaction", disabled=not confirm, key=f"delete_{selected_id}"):
            success, message = db.delete_expense(selected_id)
            show_result(success, message)
            if success:
                st.rerun()


def analytics_page():
    page_header("Analytics", "See where your money goes.")
    df = db.get_all_expenses()
    if df.empty:
        empty_state()
        return

    totals = an.category_totals(df)
    top = totals.iloc[0]
    share = top["amount"] / df["amount"].sum() * 100
    st.markdown(
        f'<div class="highlight-box">🏆 <b>Highest spending category: {top["category"]}</b> '
        f'— {an.format_inr(top["amount"])} ({share:.1f}% of all spending)</div>',
        unsafe_allow_html=True,
    )

    left, right = st.columns(2)
    with left:
        st.plotly_chart(an.category_pie_chart(df), width="stretch")
    with right:
        st.plotly_chart(an.monthly_bar_chart(df), width="stretch")

    st.plotly_chart(an.spending_trend_chart(df), width="stretch")

    with st.expander("View category totals as a table"):
        table = totals.rename(columns={"category": "Category", "amount": "Amount"})
        st.dataframe(table, hide_index=True, width="stretch",
                     column_config={"Amount": AMOUNT_COLUMN})


def insights_page():
    page_header("Smart Insights", "Simple rule-based observations about your spending.")
    df = db.get_all_expenses()
    if df.empty:
        empty_state()
        return

    for item in an.generate_insights(df):
        # Turn **bold** markdown into <b>bold</b> so it works inside the HTML card.
        text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(item["text"]))
        st.markdown(
            f'<div class="insight-card"><div class="insight-title">{item["title"]}</div>'
            f"<div>{text}</div></div>",
            unsafe_allow_html=True,
        )
    st.caption("These insights are calculated with fixed rules. No AI or machine learning is used.")


def settings_page():
    page_header("Settings", "Demo data and data management.")

    st.subheader("Demo data")
    st.write("Load about 60 random sample expenses from the last 5 months to explore the app.")
    if st.button("Load demo data"):
        show_result(*db.add_demo_data(60))

    st.divider()
    st.subheader("Delete all data")
    st.write("Permanently remove every expense from the database.")
    confirm = st.checkbox("I understand this cannot be undone")
    if st.button("Delete all expenses", disabled=not confirm):
        show_result(*db.clear_all_expenses())

    st.divider()
    st.caption(f"Database file: `{db.DB_PATH}`")


# ------------------------------------------------------------- navigation
PAGES = {
    "📊 Dashboard": dashboard_page,
    "➕ Add Expense": add_expense_page,
    "🧾 Expense History": history_page,
    "📈 Analytics": analytics_page,
    "💡 Smart Insights": insights_page,
    "⚙️ Settings": settings_page,
}

with st.sidebar:
    st.markdown("## 💰 SpendWise")
    st.caption("Personal Expense Analyzer")
    choice = st.radio("Navigation", list(PAGES.keys()), label_visibility="collapsed")
    st.divider()
    st.caption("All amounts are in Indian Rupees (₹).")

try:
    PAGES[choice]()
except Exception as error:
    st.error(f"Something went wrong: {error}")
