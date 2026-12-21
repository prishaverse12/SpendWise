"""
analytics.py
------------
Pure data logic: metrics, Plotly charts and rule-based insights.
Nothing here touches the database or Streamlit, so it is easy to test.

NOTE: The insights are simple, rule-based calculations.
They do not use AI or machine learning.
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

# One consistent colour palette for the whole app.
PRIMARY = "#4F46E5"
CATEGORY_COLORS = {
    "Food": "#F59E0B",
    "Travel": "#3B82F6",
    "Shopping": "#EC4899",
    "Education": "#8B5CF6",
    "Entertainment": "#14B8A6",
    "Bills": "#EF4444",
    "Healthcare": "#22C55E",
    "Other": "#94A3B8",
}
FONT = "Inter, Segoe UI, Arial, sans-serif"


def format_inr(amount):
    """Format a number as Indian Rupees with Indian digit grouping, e.g. ₹1,23,456.00"""
    try:
        amount = float(amount)
    except (TypeError, ValueError):
        return "₹0.00"
    sign = "-" if amount < 0 else ""
    amount = abs(amount)
    whole, decimals = f"{amount:.2f}".split(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        whole = ",".join(groups + [tail])
    return f"{sign}₹{whole}.{decimals}"


# ---------------------------------------------------------------- metrics
def month_start(ts):
    """First day of the month for a given date."""
    return pd.Timestamp(ts.year, ts.month, 1)


def calculate_metrics(df, today=None):
    """Return the numbers shown on the dashboard cards."""
    today = pd.Timestamp(today or pd.Timestamp.today()).normalize()
    if df.empty:
        return {"total": 0.0, "month_total": 0.0, "count": 0, "avg_daily": 0.0}

    this_month = df[df["expense_date"] >= month_start(today)]
    first_day = df["expense_date"].min().normalize()
    days_tracked = max((today - first_day).days + 1, 1)

    return {
        "total": float(df["amount"].sum()),
        "month_total": float(this_month["amount"].sum()),
        "count": int(len(df)),
        "avg_daily": float(df["amount"].sum()) / days_tracked,
    }


def category_totals(df):
    """Total spending per category, biggest first."""
    if df.empty:
        return pd.DataFrame(columns=["category", "amount"])
    return (
        df.groupby("category", as_index=False)["amount"]
        .sum()
        .sort_values("amount", ascending=False)
        .reset_index(drop=True)
    )


def monthly_totals(df):
    """Total spending per calendar month (oldest first)."""
    if df.empty:
        return pd.DataFrame(columns=["month", "label", "amount"])
    out = df.copy()
    out["month"] = out["expense_date"].dt.to_period("M").dt.to_timestamp()
    out = out.groupby("month", as_index=False)["amount"].sum().sort_values("month")
    out["label"] = out["month"].dt.strftime("%b %Y")
    return out


def daily_totals(df):
    """Total spending per day, with days that had no spending filled as 0."""
    if df.empty:
        return pd.DataFrame(columns=["expense_date", "amount"])
    daily = df.groupby(df["expense_date"].dt.normalize())["amount"].sum()
    full_range = pd.date_range(daily.index.min(), daily.index.max(), freq="D")
    daily = daily.reindex(full_range, fill_value=0.0)
    out = daily.reset_index()
    out.columns = ["expense_date", "amount"]
    return out


# ---------------------------------------------------------------- charts
def _style(fig, height=380):
    """Apply the shared look to every chart."""
    fig.update_layout(
        height=height,
        font=dict(family=FONT, size=13),
        margin=dict(l=10, r=10, t=50, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        title=dict(font=dict(size=16)),
        legend=dict(orientation="h", yanchor="bottom", y=-0.25, xanchor="center", x=0.5),
        hoverlabel=dict(font_size=13),
    )
    return fig


def category_pie_chart(df):
    """Donut chart of spending per category."""
    totals = category_totals(df)
    fig = px.pie(
        totals,
        names="category",
        values="amount",
        hole=0.5,
        color="category",
        color_discrete_map=CATEGORY_COLORS,
        title="Spending by Category",
    )
    fig.update_traces(
        textposition="inside",
        textinfo="percent",
        hovertemplate="<b>%{label}</b><br>₹%{value:,.2f}<br>%{percent}<extra></extra>",
    )
    return _style(fig)


def monthly_bar_chart(df):
    """Bar chart of total spending per month."""
    monthly = monthly_totals(df)
    fig = px.bar(
        monthly,
        x="label",
        y="amount",
        title="Monthly Spending",
        labels={"label": "Month", "amount": "Amount (₹)"},
        text_auto=".2s",
    )
    fig.update_traces(
        marker_color=PRIMARY,
        hovertemplate="<b>%{x}</b><br>₹%{y:,.2f}<extra></extra>",
    )
    fig.update_xaxes(type="category")
    fig.update_yaxes(tickprefix="₹", gridcolor="rgba(148,163,184,0.25)")
    return _style(fig)


def spending_trend_chart(df):
    """Line chart of daily spending plus a 7-day moving average."""
    daily = daily_totals(df)
    daily["avg7"] = daily["amount"].rolling(window=7, min_periods=1).mean()

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=daily["expense_date"], y=daily["amount"], mode="lines",
            name="Daily spending", line=dict(color="#A5B4FC", width=1.5),
            hovertemplate="%{x|%d %b %Y}<br>₹%{y:,.2f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=daily["expense_date"], y=daily["avg7"], mode="lines",
            name="7-day average", line=dict(color=PRIMARY, width=3),
            hovertemplate="%{x|%d %b %Y}<br>Avg ₹%{y:,.2f}<extra></extra>",
        )
    )
    fig.update_layout(title="Spending Trend")
    fig.update_yaxes(tickprefix="₹", gridcolor="rgba(148,163,184,0.25)")
    return _style(fig)


# -------------------------------------------------------------- insights
def generate_insights(df, today=None):
    """
    Build a list of simple rule-based insights.
    Each insight is a dict: {"title": ..., "text": ...}
    """
    if df.empty:
        return []

    today = pd.Timestamp(today or pd.Timestamp.today()).normalize()
    insights = []

    totals = category_totals(df)
    grand_total = df["amount"].sum()

    # 1. Highest spending category
    top = totals.iloc[0]
    insights.append({
        "title": "Highest spending category",
        "text": f"You spent the most on **{top['category']}**: {format_inr(top['amount'])}.",
    })

    # 2. Category with the largest share
    share = top["amount"] / grand_total * 100 if grand_total else 0
    insights.append({
        "title": "Largest share of spending",
        "text": f"**{top['category']}** makes up **{share:.1f}%** of all your spending.",
    })

    # 3. Average expense amount
    insights.append({
        "title": "Average expense",
        "text": f"Your average transaction is {format_inr(df['amount'].mean())} "
                f"across {len(df)} transactions.",
    })

    # 4. Most expensive transaction
    big = df.loc[df["amount"].idxmax()]
    desc = f" ({big['description']})" if str(big["description"]).strip() else ""
    insights.append({
        "title": "Most expensive transaction",
        "text": f"{format_inr(big['amount'])} on **{big['category']}**{desc}, "
                f"on {big['expense_date'].strftime('%d %b %Y')}.",
    })

    # 5. This month vs previous month
    this_start = month_start(today)
    prev_start = (this_start - pd.Timedelta(days=1)).replace(day=1)
    this_total = df[df["expense_date"] >= this_start]["amount"].sum()
    prev_total = df[(df["expense_date"] >= prev_start) & (df["expense_date"] < this_start)]["amount"].sum()

    if prev_total > 0:
        change = (this_total - prev_total) / prev_total * 100
        if change > 0:
            text = (f"This month you have spent {format_inr(this_total)}, which is "
                    f"**{change:.1f}% more** than last month ({format_inr(prev_total)}).")
        elif change < 0:
            text = (f"This month you have spent {format_inr(this_total)}, which is "
                    f"**{abs(change):.1f}% less** than last month ({format_inr(prev_total)}).")
        else:
            text = f"Your spending this month matches last month ({format_inr(prev_total)})."
        title = "This month vs last month"
    else:
        title = "This month vs last month"
        text = "There is no data for last month yet, so a comparison is not possible."
    insights.append({"title": title, "text": text})

    return insights
